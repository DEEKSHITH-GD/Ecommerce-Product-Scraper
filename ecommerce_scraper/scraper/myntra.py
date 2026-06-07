import requests

from scraper.helpers import (
    extract_breadcrumb,
    failed_result,
    get_html_meta_content,
    get_first_existing_text,
    get_json_ld_objects,
    get_meta_content,
    parse_breadcrumb_fields,
    success_result,
)


TITLE_SELECTORS = [
    "h1.pdp-title",
    "h1",
    "meta[property='og:title']",
]

NAME_SELECTORS = [
    "h1.pdp-name",
    ".pdp-name",
]

PRICE_SELECTORS = [
    ".pdp-price strong",
    ".pdp-price",
    ".pdp-discount-container",
]

BREADCRUMB_SELECTORS = [
    ".breadcrumbs-container",
    "nav",
]

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def scrape_myntra_html(product_id, url, reason=None):
    try:
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
        response.raise_for_status()
        html = response.text

        title = None
        price = None
        brand = None
        breadcrumb = None

        for item in get_json_ld_objects(html):
            item_type = item.get("@type")

            if item_type == "Product":
                title = title or item.get("name") or item.get("description")
                offers = item.get("offers") or {}
                price = price or offers.get("price")
                product_brand = item.get("brand") or {}
                if isinstance(product_brand, dict):
                    brand = brand or product_brand.get("name")
                elif isinstance(product_brand, str):
                    brand = brand or product_brand

            if item_type == "BreadcrumbList":
                parts = []
                for entry in item.get("itemListElement", []):
                    entry_item = entry.get("item") or {}
                    name = entry_item.get("name") or entry.get("name")
                    if name:
                        parts.append(name)
                if parts:
                    breadcrumb = " > ".join(parts)

        if not title:
            title = get_html_meta_content(html, ["og:title", "twitter:title"])

        if not price:
            description = get_html_meta_content(
                html,
                ["description", "og:description", "twitter:description"],
            )
            if description:
                import re

                match = re.search(r"Rs\.?\s*([\d,]+)", description)
                if match:
                    price = match.group(1)

        if price and not str(price).startswith("₹"):
            price = f"₹{price}"

        if not title:
            message = "Could not find product title in Myntra HTML."
            if reason:
                message = f"{message} Browser error was: {reason}"
            return failed_result("myntra", product_id, url, message)

        result = success_result(
            "myntra",
            product_id,
            response.url,
            {
                "title": title,
                "price": price,
                "breadcrumb": breadcrumb,
            },
        )
        if brand:
            result["brand"] = brand
        elif not result.get("brand"):
            result.update(parse_breadcrumb_fields(breadcrumb))

        return result

    except Exception as exc:
        return failed_result("myntra", product_id, url, str(exc))


def scrape_myntra(page, product_id, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_load_state("networkidle", timeout=15000)

        brand = get_first_existing_text(page, TITLE_SELECTORS)
        name = get_first_existing_text(page, NAME_SELECTORS)
        title = " ".join(part for part in [brand, name] if part)

        if not title:
            title = get_meta_content(page, ["meta[property='og:title']"])

        price = get_first_existing_text(page, PRICE_SELECTORS)
        breadcrumb = extract_breadcrumb(page, BREADCRUMB_SELECTORS)

        if not title:
            return failed_result(
                "myntra",
                product_id,
                page.url,
                "Could not find product title. The URL may be invalid or blocked.",
            )

        return success_result(
            "myntra",
            product_id,
            page.url,
            {
                "title": title,
                "price": price,
                "breadcrumb": breadcrumb,
            },
        )

    except Exception as exc:
        return scrape_myntra_html(product_id, url, str(exc))
