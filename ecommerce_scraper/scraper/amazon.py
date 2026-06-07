import re
import time

import requests

from scraper.helpers import (
    extract_breadcrumb,
    failed_result,
    get_html_element_text,
    get_html_link_texts_inside,
    get_html_meta_content,
    get_first_existing_text,
    get_meta_content,
    success_result,
)


TITLE_SELECTORS = [
    "#productTitle",
    "h1",
    "meta[property='og:title']",
]

PRICE_SELECTORS = [
    ".a-price .a-offscreen",
    "#priceblock_ourprice",
    "#priceblock_dealprice",
    "#corePriceDisplay_desktop_feature_div .a-offscreen",
]

BREADCRUMB_SELECTORS = [
    "#wayfinding-breadcrumbs_feature_div",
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
    "Referer": "https://www.amazon.in/",
}


def normalize_amazon_brand(brand):
    if not brand:
        return None

    brand = re.sub(r"^Visit\s+the\s+", "", brand, flags=re.IGNORECASE)
    brand = re.sub(r"\s+Store$", "", brand, flags=re.IGNORECASE)
    return brand.strip() or None


def extract_amazon_price_from_html(html):
    price = get_html_element_text(
        html,
        [
            r'id=["\']corePriceDisplay_desktop_feature_div["\'][^>]*>(.*?)id=["\']taxInclusiveMessage',
            r'class=["\'][^"\']*priceToPay[^"\']*["\'][^>]*>(.*?)</span>\s*</span>',
        ],
    )

    if price:
        match = re.search(r"₹\s?[\d,]+(?:\.\d+)?", price)
        if match:
            return match.group(0).replace(" ", "")

    match = re.search(
        r'<span class=["\']a-price-symbol["\']>₹</span>\s*'
        r'<span class=["\']a-price-whole["\']>([\d,]+)</span>',
        html,
        flags=re.IGNORECASE,
    )
    if match:
        return f"₹{match.group(1)}"

    match = re.search(r"priceAmount\\?&quot;:([\d.]+)", html)
    if match:
        return f"₹{match.group(1).split('.')[0]}"

    return None


def extract_amazon_breadcrumb_from_html(html):
    parts = get_html_link_texts_inside(
        html,
        r'id=["\']wayfinding-breadcrumbs_feature_div["\'][^>]*>(.*?)</ul>',
    )

    if parts:
        return " > ".join(parts)

    description = get_html_meta_content(html, ["description"])
    if description and " from " in description and " at Amazon" in description:
        match = re.search(r" from (.*?) at Amazon", description)
        if match:
            return match.group(1)

    return None


def apply_amazon_breadcrumb_fields(result):
    breadcrumb = result.get("breadcrumb")
    if not breadcrumb:
        return result

    parts = [part.strip() for part in breadcrumb.split(">") if part.strip()]

    if len(parts) >= 4 and "shoe" in parts[1].lower():
        result["category"] = parts[1]
        result["gender"] = parts[2]
        result["product_type"] = parts[3]
    elif len(parts) >= 3:
        result["category"] = parts[0]
        result["gender"] = parts[1]
        result["product_type"] = parts[2]

    return result


def fetch_amazon_html(url, attempts=3):
    last_response = None

    for attempt in range(attempts):
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
        last_response = response
        html = response.text

        if response.status_code == 200 and (
            "productTitle" in html
            or "a-price-whole" in html
            or "wayfinding-breadcrumbs_feature_div" in html
        ):
            return response

        time.sleep(1 + attempt)

    return last_response


def scrape_amazon_html(product_id, url, reason=None):
    try:
        response = fetch_amazon_html(url)
        html = response.text if response else ""

        title = get_html_element_text(
            html,
            [
                r'id=["\']productTitle["\'][^>]*>(.*?)</span>',
                r"<title>(.*?)</title>",
            ],
        )

        if title and title.lower().startswith("buy "):
            title = re.sub(r"^Buy\s+", "", title, flags=re.IGNORECASE)
            title = re.sub(r"\s+at Amazon\.in$", "", title, flags=re.IGNORECASE)

        if not title:
            title = get_html_meta_content(html, ["og:title", "title"])

        price = extract_amazon_price_from_html(html)
        breadcrumb = extract_amazon_breadcrumb_from_html(html)

        brand = get_html_element_text(
            html,
            [
                r'id=["\']bylineInfo["\'][^>]*>(.*?)</a>',
                r'brand\\?&quot;:\\?&quot;([^"&]+)',
            ],
        )
        brand = normalize_amazon_brand(brand)

        if not title:
            message = (
                "Could not find product title. Amazon may have returned a "
                "captcha or verification page."
            )
            if reason:
                message = f"{message} Browser error was: {reason}"
            return failed_result("amazon", product_id, url, message)

        result = success_result(
            "amazon",
            product_id,
            response.url if response else url,
            {
                "title": title,
                "price": price,
                "breadcrumb": breadcrumb,
            },
        )
        if brand:
            result["brand"] = brand

        return apply_amazon_breadcrumb_fields(result)

    except Exception as exc:
        return failed_result("amazon", product_id, url, str(exc))


def build_amazon_success(product_id, url, title, price, breadcrumb, brand=None):
    result = success_result(
        "amazon",
        product_id,
        url,
        {
            "title": title,
            "price": price,
            "breadcrumb": breadcrumb,
        },
    )
    if brand:
        result["brand"] = brand

    return apply_amazon_breadcrumb_fields(result)


def scrape_amazon(page, product_id, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_load_state("networkidle", timeout=15000)

        title = get_first_existing_text(page, TITLE_SELECTORS)
        if not title:
            title = get_meta_content(page, ["meta[property='og:title']"])

        price = get_first_existing_text(page, PRICE_SELECTORS)
        breadcrumb = extract_breadcrumb(page, BREADCRUMB_SELECTORS)

        if not title:
            return scrape_amazon_html(
                product_id,
                url,
                "Browser page did not expose product title.",
            )

        return build_amazon_success(
            product_id,
            page.url,
            title,
            price,
            breadcrumb,
        )

    except Exception as exc:
        return scrape_amazon_html(product_id, url, str(exc))
