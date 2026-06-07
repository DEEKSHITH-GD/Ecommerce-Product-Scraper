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
