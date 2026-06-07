from scraper.config import DEFAULT_URLS
from scraper.helpers import replace_query_param


def is_blank(value):
    if value is None:
        return True
    try:
        if value != value:
            return True
    except Exception:
        pass
    return str(value).strip() == ""


def generate_url(platform, product_id, custom_url=None):
    platform = str(platform).strip().lower()
    product_id = str(product_id).strip()
    custom_url = "" if is_blank(custom_url) else str(custom_url).strip()

    if custom_url:
        if "{id}" in custom_url:
            return custom_url.replace("{id}", product_id)
        if platform == "flipkart" and "pid=" in custom_url:
            return replace_query_param(custom_url, "pid", product_id)
        return custom_url

    if platform in DEFAULT_URLS:
        return DEFAULT_URLS[platform].replace("{id}", product_id)

    raise ValueError(f"Unsupported platform: {platform}")


def normalize_requested_fields(raw_fields):
    if not raw_fields:
        return []

    if isinstance(raw_fields, str):
        fields = raw_fields.split(",")
    else:
        fields = raw_fields

    return [
        str(field).strip().lower().replace(" ", "_")
        for field in fields
        if str(field).strip()
    ]
