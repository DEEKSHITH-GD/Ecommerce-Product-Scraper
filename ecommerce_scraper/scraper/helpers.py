import re
import json
from html import unescape
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


def clean_text(value):
    if value is None:
        return None

    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def get_first_existing_text(page, selectors, timeout=1500):
    """Try multiple selectors and return the first visible text."""
    for selector in selectors:
        try:
            locator = page.locator(selector).first

            if locator.count() == 0:
                continue

            text = clean_text(locator.inner_text(timeout=timeout))
            if text:
                return text
        except Exception:
            continue

    return None


def get_meta_content(page, selectors):
    for selector in selectors:
        try:
            locator = page.locator(selector).first

            if locator.count() == 0:
                continue

            content = clean_text(locator.get_attribute("content"))
            if content:
                return content
        except Exception:
            continue

    return None


def get_html_meta_content(html, names):
    for name in names:
        patterns = [
            rf'<meta[^>]+(?:name|property)=["\']{re.escape(name)}["\'][^>]+content=["\']([^"\']+)["\']',
            rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:name|property)=["\']{re.escape(name)}["\']',
        ]
        for pattern in patterns:
            match = re.search(pattern, html, flags=re.IGNORECASE)
            if match:
                return clean_text(match.group(1))

    return None


def strip_html_tags(value):
    if value is None:
        return None

    text = re.sub(r"<[^>]+>", " ", value)
    return clean_text(unescape(text))


def get_html_element_text(html, patterns):
    for pattern in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE | re.DOTALL)
        if match:
            text = strip_html_tags(match.group(1))
            if text:
                return text

    return None


def get_html_link_texts_inside(html, container_pattern):
    match = re.search(container_pattern, html, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return []

    container_html = match.group(1)
    parts = []
    for link_match in re.finditer(
        r"<a\b[^>]*>(.*?)</a>",
        container_html,
        flags=re.IGNORECASE | re.DOTALL,
    ):
        text = strip_html_tags(link_match.group(1))
        if text:
            parts.append(text)

    return parts


def get_json_ld_objects(html):
    objects = []
    pattern = r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>'

    for match in re.finditer(pattern, html, flags=re.IGNORECASE | re.DOTALL):
        raw_json = match.group(1).strip()
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError:
            continue

        if isinstance(parsed, list):
            objects.extend(parsed)
        else:
            objects.append(parsed)

    expanded = []
    for item in objects:
        expanded.append(item)
        if isinstance(item, dict) and isinstance(item.get("@graph"), list):
            expanded.extend(item["@graph"])

    return expanded


def normalize_breadcrumb(text):
    text = clean_text(text)
    if not text:
        return None

    parts = [
        clean_text(part)
        for part in re.split(r"\n|/|>|›|»", text)
        if clean_text(part)
    ]

    deduped = []
    for part in parts:
        if not deduped or deduped[-1].lower() != part.lower():
            deduped.append(part)

    return " > ".join(deduped) if deduped else None


def parse_breadcrumb_fields(breadcrumb):
    parts = []
    if breadcrumb:
        parts = [
            clean_text(part)
            for part in breadcrumb.split(">")
            if clean_text(part)
        ]

    fields = {
        "category": None,
        "gender": None,
        "product_type": None,
        "brand": None,
    }

    useful = [part for part in parts if part.lower() != "home"]
    if useful:
        fields["category"] = useful[0]
    if len(useful) > 1:
        fields["gender"] = useful[1]
    if len(useful) > 2:
        fields["product_type"] = useful[2]
    if len(useful) > 3:
        fields["brand"] = useful[3]

    return fields


def extract_breadcrumb(page, selectors):
    breadcrumb = get_first_existing_text(page, selectors)
    return normalize_breadcrumb(breadcrumb)


def extract_link_breadcrumb(page, container_selectors, link_selector="a"):
    for container_selector in container_selectors:
        try:
            links = page.locator(f"{container_selector} {link_selector}")

            if links.count() == 0:
                continue

            parts = []
            for index in range(links.count()):
                text = clean_text(links.nth(index).inner_text(timeout=1500))
                if text:
                    parts.append(text)

            if parts:
                return " > ".join(parts)
        except Exception:
            continue

    return None


def get_first_matching_text(page, selectors, pattern, limit=250, timeout=1000):
    compiled = re.compile(pattern)

    for selector in selectors:
        try:
            locators = page.locator(selector)
            count = min(locators.count(), limit)

            for index in range(count):
                text = clean_text(locators.nth(index).inner_text(timeout=timeout))
                if text and compiled.search(text):
                    return compiled.search(text).group(0)
        except Exception:
            continue

    return None


def replace_query_param(url, key, value):
    parsed = urlparse(str(url))
    query = parse_qs(parsed.query, keep_blank_values=True)
    query[key] = [str(value)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def success_result(platform, product_id, url, data):
    result = {
        "platform": platform,
        "product_id": product_id,
        "status": "SUCCESS",
        "resolved_url": url,
        "reason": None,
    }
    result.update(data)
    result.update(parse_breadcrumb_fields(result.get("breadcrumb")))
    return result


def failed_result(platform, product_id, url, reason):
    return {
        "platform": platform,
        "product_id": product_id,
        "status": "FAILED",
        "title": None,
        "price": None,
        "category": None,
        "gender": None,
        "product_type": None,
        "brand": None,
        "breadcrumb": None,
        "resolved_url": url,
        "reason": reason,
    }
