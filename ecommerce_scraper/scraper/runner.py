from playwright.sync_api import sync_playwright

from scraper.amazon import scrape_amazon
from scraper.flipkart import scrape_flipkart
from scraper.helpers import failed_result
from scraper.myntra import scrape_myntra
from scraper.utils import generate_url


SCRAPERS = {
    "flipkart": scrape_flipkart,
    "myntra": scrape_myntra,
    "amazon": scrape_amazon,
}


def scrape_rows(rows, headless=True, progress_callback=None):
    results = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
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
                custom_url = row.get("custom_url")

                if progress_callback:
                    progress_callback(index, total, platform, product_id)

                if not platform or not product_id:
                    results.append(
                        failed_result(
                            platform,
                            product_id,
                            None,
                            "Missing platform or product_id.",
                        )
                    )
                    continue

                scraper = SCRAPERS.get(platform)
                if not scraper:
                    results.append(
                        failed_result(
                            platform,
                            product_id,
                            None,
                            f"Unsupported platform: {platform}",
                        )
                    )
                    continue

                try:
                    url = generate_url(platform, product_id, custom_url)
                except Exception as exc:
                    results.append(failed_result(platform, product_id, None, str(exc)))
                    continue

                results.append(scraper(page, product_id, url))

        finally:
            context.close()
            browser.close()

    return results
