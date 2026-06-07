from scraper.helpers import (
    extract_breadcrumb,
    extract_link_breadcrumb,
    failed_result,
    get_first_existing_text,
    get_first_matching_text,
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

        if not title:
            return failed_result(
                "flipkart",
                product_id,
                page.url,
                "Could not find product title. The URL may be invalid or blocked.",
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
        return failed_result("flipkart", product_id, url, str(exc))
