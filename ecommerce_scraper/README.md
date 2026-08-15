# Ecommerce Scraper

Local Streamlit tool for scraping product data from Flipkart, Myntra, and Amazon into Excel.

## Input Excel

You can upload either a common file or one platform-specific file.

Common file columns:

```text
platform
product_id
custom_url
```

Platform-specific file columns:

```text
product_id
custom_url
```

`custom_url` is optional. For Flipkart, it can be a real product URL containing `pid=...`; the tool will replace that `pid` with each input product ID.

## Supported Platforms

```text
flipkart
myntra
amazon
```

## Output Fields

Default output columns:

```text
platform, product_id, status, title, price, category, gender, product_type, brand, breadcrumb, resolved_url, reason
```

You can change the output columns in the app by entering a comma-separated list, for example:

```text
product_id, category, gender, price
```

## Run

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start the app:

```powershell
streamlit run app.py
```

The scraper uses your local Google Chrome installation by default. If Chrome is
installed in a non-standard location, set `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`
before starting the app:

```powershell
$env:PLAYWRIGHT_CHROME_EXECUTABLE_PATH="C:\Path\To\chrome.exe"
streamlit run app.py
```

## Notes

This is a free local tool, but ecommerce websites can still block requests, change HTML, or show verification pages. Failed rows are reported separately so they can be retried with a manual `custom_url`.
