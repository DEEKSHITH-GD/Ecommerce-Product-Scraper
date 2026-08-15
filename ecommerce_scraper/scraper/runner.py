from playwright.sync_api import sync_playwright

from scraper.amazon import scrape_amazon, scrape_amazon_html
from scraper.config import BROWSER_CHANNEL, BROWSER_EXECUTABLE_PATH
from scraper.flipkart import scrape_flipkart, scrape_flipkart_html
from scraper.helpers import failed_result
from scraper.myntra import scrape_myntra, scrape_myntra_html
from scraper.utils import generate_url


SCRAPERS = {
    "flipkart": scrape_flipkart,
    "myntra": scrape_myntra,
    "amazon": scrape_amazon,
}

HTML_SCRAPERS = {
    "flipkart": scrape_flipkart_html,
    "myntra": scrape_myntra_html,
    "amazon": scrape_amazon_html,
}


def build_row_result(row, page=None, browser_error=None):
    platform = str(row.get("platform", "")).strip().lower()
    product_id = str(row.get("product_id", "")).strip()
    custom_url = row.get("custom_url")

    if not platform or not product_id:
        return failed_result(
            platform,
            product_id,
            None,
            "Missing platform or product_id.",
        )

    try:
        url = generate_url(platform, product_id, custom_url)
    except Exception as exc:
        return failed_result(platform, product_id, None, str(exc))

    if page is not None:
        scraper = SCRAPERS.get(platform)
        if not scraper:
            return failed_result(
                platform,
                product_id,
                None,
                f"Unsupported platform: {platform}",
            )
        return scraper(page, product_id, url)

    scraper = HTML_SCRAPERS.get(platform)
    if not scraper:
        return failed_result(
            platform,
            product_id,
            None,
            f"Unsupported platform: {platform}",
        )
    return scraper(product_id, url, browser_error)


def scrape_rows_with_html(rows, progress_callback=None, browser_error=None):
    results = []
    total = len(rows)

    for index, row in enumerate(rows, start=1):
        platform = str(row.get("platform", "")).strip().lower()
        product_id = str(row.get("product_id", "")).strip()
        if progress_callback:
            progress_callback(index, total, platform, product_id)
        results.append(build_row_result(row, browser_error=browser_error))

    return results


def scrape_rows(rows, headless=True, progress_callback=None):
    results = []

    try:
        with sync_playwright() as playwright:
            launch_options = {"headless": headless}
            if BROWSER_EXECUTABLE_PATH:
                launch_options["executable_path"] = BROWSER_EXECUTABLE_PATH
            elif BROWSER_CHANNEL:
                launch_options["channel"] = BROWSER_CHANNEL

            browser = playwright.chromium.launch(**launch_options)
            context = browser.new_context(
                viewport={"width": 1366, "height": 768},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()

            try:
                total = len(rows)
                for index, row in enumerate(rows, start=1):
                    platform = str(row.get("platform", "")).strip().lower()
                    product_id = str(row.get("product_id", "")).strip()

                    if progress_callback:
                        progress_callback(index, total, platform, product_id)

                    results.append(build_row_result(row, page=page))

            finally:
                context.close()
                browser.close()
    except Exception as exc:
        return scrape_rows_with_html(rows, progress_callback, str(exc))

    return results
