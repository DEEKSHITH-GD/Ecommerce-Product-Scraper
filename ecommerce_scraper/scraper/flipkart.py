import re
import time

import requests

from scraper.helpers import (
    extract_breadcrumb,
    extract_link_breadcrumb,
    failed_result,
    get_html_element_text,
    get_html_meta_content,
    get_first_existing_text,
    get_first_matching_text,
    get_json_ld_objects,
    get_meta_content,
    success_result,
)

TITLE_SELECTORS = [
    "h1",
    "span.VU-ZEz",
    "span.B_NuCI",
    "meta[property='og:title']",
]

PRICE_SELECTORS = [
    "div.OmE16y div.v1zwn21l.v1zwn20",
    "div.Nx9bqj",
    "div._30jeq3",
    "div._1_WHN1",
    "span.a-price-whole",
]

PRICE_SCAN_SELECTORS = [
    "div.OmE16y div",
    "body div",
]

BREADCRUMB_SELECTORS = [
    "div.faikzn",
    "nav",
    "div.r2CdBx",
    "div._1MR4o5",
    "div._3GIHBu",
]

LINK_BREADCRUMB_SELECTORS = [
    "div.faikzn",
    "nav",
]

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
    "Referer": "https://www.flipkart.com/",
}


def is_generic_flipkart_title(title):
    if not title:
        return True

    normalized = title.strip().lower()
    generic_titles = [
        "item store online",
        "buy item online",
        "online shopping site for mobiles",
    ]
    return any(marker in normalized for marker in generic_titles)


def fetch_flipkart_html(url, attempts=2):
    last_response = None

    for attempt in range(attempts):
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
        last_response = response
        html = response.text

        if response.status_code == 200 and (
            "og:title" in html
            or "VU-ZEz" in html
            or "B_NuCI" in html
            or "schema.org/Product" in html
        ):
            return response

        time.sleep(1 + attempt)

    return last_response


def extract_flipkart_json_ld(html):
    data = {}

    for item in get_json_ld_objects(html):
        if not isinstance(item, dict):
            continue

        item_type = item.get("@type")
        if isinstance(item_type, list):
            is_product = "Product" in item_type
            is_breadcrumb = "BreadcrumbList" in item_type
        else:
            is_product = item_type == "Product"
            is_breadcrumb = item_type == "BreadcrumbList"

        if is_product:
            data["title"] = data.get("title") or item.get("name")
            offers = item.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if isinstance(offers, dict):
                data["price"] = data.get("price") or offers.get("price")
            brand = item.get("brand") or {}
            if isinstance(brand, dict):
                data["brand"] = data.get("brand") or brand.get("name")
            elif isinstance(brand, str):
                data["brand"] = data.get("brand") or brand

        if is_breadcrumb:
            parts = []
            for entry in item.get("itemListElement", []):
                entry_item = entry.get("item") if isinstance(entry, dict) else {}
                if isinstance(entry_item, dict):
                    name = entry_item.get("name")
                else:
                    name = entry.get("name") if isinstance(entry, dict) else None
                if name:
                    parts.append(name)
            if parts:
                data["breadcrumb"] = data.get("breadcrumb") or " > ".join(parts)

    return data


def scrape_flipkart_html(product_id, url, reason=None):
    try:
        response = fetch_flipkart_html(url)
        html = response.text if response else ""

        if not response:
            return failed_result("flipkart", product_id, url, "No response from Flipkart.")

        if response.status_code != 200:
            message = f"Flipkart returned HTTP {response.status_code}."
            if html:
                message = f"{message} Response was: {html[:120]}"
            if reason:
                message = f"{message} Browser error was: {reason}"
            return failed_result("flipkart", product_id, response.url, message)

        json_data = extract_flipkart_json_ld(html)

        title = (
            json_data.get("title")
            or get_html_meta_content(html, ["og:title", "twitter:title"])
            or get_html_element_text(
                html,
                [
                    r'<span[^>]+class=["\'][^"\']*(?:VU-ZEz|B_NuCI)[^"\']*["\'][^>]*>(.*?)</span>',
                    r"<title>(.*?)</title>",
                ],
            )
        )
        if title:
            title = re.sub(r"\s*-\s*Buy .*? at best prices on Flipkart\.com$", "", title)

        price = json_data.get("price")
        if not price:
            price_text = get_html_meta_content(
                html,
                ["product:price:amount", "og:description", "description"],
            )
            match = re.search(r"(?:₹|Rs\.?)\s?[\d,]+(?:\.\d+)?", price_text or html)
            if match:
                price = match.group(0)
        if price and not str(price).startswith("₹"):
            price = f"₹{price}"

        breadcrumb = json_data.get("breadcrumb")

        if is_generic_flipkart_title(title):
            message = "Could not find product title in Flipkart HTML."
            if reason:
                message = f"{message} Browser error was: {reason}"
            return failed_result("flipkart", product_id, response.url, message)

        result = success_result(
            "flipkart",
            product_id,
            response.url,
            {
                "title": title,
                "price": price,
                "breadcrumb": breadcrumb,
            },
        )
        if json_data.get("brand"):
            result["brand"] = json_data["brand"]
        return result

    except Exception as exc:
        return failed_result("flipkart", product_id, url, str(exc))


def scrape_flipkart(page, product_id, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_load_state("networkidle", timeout=15000)

        title = get_first_existing_text(page, TITLE_SELECTORS)
        if not title:
            title = get_meta_content(page, ["meta[property='og:title']"])

        price = get_first_existing_text(page, PRICE_SELECTORS)
        if not price or "₹" not in price:
            price = get_first_matching_text(
                page,
                PRICE_SCAN_SELECTORS,
                r"₹\s?[\d,]+",
            )
        breadcrumb = extract_link_breadcrumb(page, LINK_BREADCRUMB_SELECTORS)
        if not breadcrumb:
            breadcrumb = extract_breadcrumb(page, BREADCRUMB_SELECTORS)

        if is_generic_flipkart_title(title):
            return failed_result(
                "flipkart",
                product_id,
                page.url,
                "Could not find product title. Flipkart returned a generic or blocked page.",
            )

        return success_result(
            "flipkart",
            product_id,
            page.url,
            {
                "title": title,
                "price": price,
                "breadcrumb": breadcrumb,
            },
        )

    except Exception as exc:
        return scrape_flipkart_html(product_id, url, str(exc))
