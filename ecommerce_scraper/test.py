print("TEST FILE STARTED", flush=True)

from scraper.myntra import scrape_myntra
from scraper.utils import generate_url


url = generate_url(
    platform="myntra",
    product_id="34294785"
)

print("Generated URL:", flush=True)
print(url, flush=True)

print("\nScraping...\n", flush=True)

result = scrape_myntra("https://www.myntra.com" , "34294785", url)

print(result, flush=True)