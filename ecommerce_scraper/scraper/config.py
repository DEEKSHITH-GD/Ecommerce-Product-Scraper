import os


DEFAULT_URLS = {
    "flipkart": "https://www.flipkart.com/product/p/item?pid={id}",
    "myntra": "https://www.myntra.com/{id}",
    "amazon": "https://www.amazon.in/dp/{id}",
}

PLATFORMS = tuple(DEFAULT_URLS.keys())

DEFAULT_FIELDS = [
    "platform",
    "product_id",
    "status",
    "title",
    "price",
    "category",
    "gender",
    "product_type",
    "brand",
    #"breadcrumb",
    "resolved_url",
    "reason",
]

BROWSER_CHANNEL = os.getenv("PLAYWRIGHT_BROWSER_CHANNEL", "chrome").strip() or None
BROWSER_EXECUTABLE_PATH = (
    os.getenv("PLAYWRIGHT_CHROME_EXECUTABLE_PATH", "").strip() or None
)
