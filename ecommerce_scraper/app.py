import streamlit as st
import pandas as pd
from io import BytesIO

from scraper.config import DEFAULT_FIELDS, PLATFORMS
from scraper.runner import scrape_rows
from scraper.utils import normalize_requested_fields


st.title("Ecommerce Scraper")

st.caption("Upload one platform file at a time, or a common file with a platform column.")

if "output_excel" not in st.session_state:
    st.session_state.output_excel = None
if "failed_excel" not in st.session_state:
    st.session_state.failed_excel = None
if "last_output_df" not in st.session_state:
    st.session_state.last_output_df = None

platform_mode = st.radio(
    "Input type",
    ["Common file with platform column", "Flipkart file", "Myntra file", "Amazon file"],
)

selected_platform = None
if platform_mode != "Common file with platform column":
    selected_platform = platform_mode.split()[0].lower()

requested_fields_text = st.text_input(
    "Output columns",
    value=", ".join(DEFAULT_FIELDS),
    help="Comma-separated columns. Example: product_id, category, gender, price",
)

debug_browser = st.checkbox(
    "Show browser while scraping",
    value=False,
    help="Use only for debugging. Headless mode is faster for normal runs.",
)

uploaded_file = st.file_uploader(
    "Upload Excel File",
    type=["xlsx"]
)


def to_excel_bytes(dataframe):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="results")
    return buffer.getvalue()


def prepare_input(dataframe, platform):
    df = dataframe.copy()
    df.columns = [
        str(column).strip().lower().replace(" ", "_")
        for column in df.columns
    ]

    if platform:
        df["platform"] = platform

    if "product_id" not in df.columns:
        if "id" in df.columns:
            df = df.rename(columns={"id": "product_id"})
        else:
            raise ValueError("Input Excel must contain product_id or id column.")

    if "platform" not in df.columns:
        raise ValueError("Input Excel must contain platform column.")

    df["platform"] = df["platform"].astype(str).str.strip().str.lower()
    unsupported = sorted(set(df["platform"]) - set(PLATFORMS))
    if unsupported:
        raise ValueError(f"Unsupported platform values: {', '.join(unsupported)}")

    return df


if uploaded_file:

    try:
        df = prepare_input(pd.read_excel(uploaded_file), selected_platform)
    except Exception as exc:
        st.error(str(exc))
        st.stop()

    st.write(df)

    if st.button("Start Scraping"):
        progress = st.progress(0)
        status = st.empty()

        def update_progress(done, total, platform, product_id):
            progress.progress(done / total)
            status.write(f"Scraping {done}/{total}: {platform} - {product_id}")

        rows = df.to_dict(orient="records")
        results = scrape_rows(
            rows,
            headless=not debug_browser,
            progress_callback=update_progress,
        )

        full_output_df = pd.DataFrame(results)
        output_df = full_output_df.copy()
        requested_fields = normalize_requested_fields(requested_fields_text)

        if requested_fields:
            for field in requested_fields:
                if field not in output_df.columns:
                    output_df[field] = None
            output_df = output_df[requested_fields]

        st.write(output_df)

        failed_df = full_output_df[
            full_output_df.get("status", pd.Series(dtype=str)).astype(str).str.upper()
            == "FAILED"
        ]

        st.session_state.output_excel = to_excel_bytes(output_df)
        st.session_state.failed_excel = (
            to_excel_bytes(failed_df) if not failed_df.empty else None
        )
        st.session_state.last_output_df = output_df

        st.success("Scraping completed!")

if st.session_state.output_excel:
    st.download_button(
        "Download output Excel",
        data=st.session_state.output_excel,
        file_name="scraped_products.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        key="download_output_excel",
        on_click="ignore",
    )

if st.session_state.failed_excel:
    st.download_button(
        "Download failed records Excel",
        data=st.session_state.failed_excel,
        file_name="failed_products.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        key="download_failed_excel",
        on_click="ignore",
    )
