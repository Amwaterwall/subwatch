"""Streamlit web interface for Subwatch.

Drag-and-drop one or more bank CSV files and see detected subscriptions.
"""

import streamlit as st
import pandas as pd

from application.service import SubscriptionService


st.set_page_config(page_title="Subwatch", page_icon="💳", layout="wide")

# Session state for clearing the uploader
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

st.title("💳 Subwatch")
st.caption("Detect recurring subscriptions from bank CSV exports")

# Sidebar controls
with st.sidebar:
    st.header("Settings")
    min_occurrences = st.slider(
        "Minimum occurrences",
        min_value=2,
        max_value=12,
        value=3,
        help="How many times a charge must appear to be considered recurring",
    )
    st.markdown("---")
    if st.button("Clear all files & results", type="secondary"):
        st.session_state.uploader_key += 1
        st.rerun()
    st.markdown("---")
    st.markdown("**Expected CSV columns**")
    st.code("date, amount, merchant (or description)")

# File uploader (key changes on clear so it resets)
uploaded_files = st.file_uploader(
    "Drop your bank CSV files here",
    type=["csv"],
    accept_multiple_files=True,
    help="You can upload multiple statement files at once",
    key=f"uploader_{st.session_state.uploader_key}",
)

if uploaded_files:
    st.success(f"Loaded {len(uploaded_files)} file(s)")

    service = SubscriptionService()

    try:
        with st.spinner("Analyzing transactions..."):
            results = service.detect_from_buffers(
                buffers=uploaded_files,
                min_occurrences=min_occurrences,
            )

        if results:
            st.subheader("Likely subscriptions")
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Summary metrics
            col1, col2, col3 = st.columns(3)
            col1.metric("Subscriptions found", len(results))
            monthly = df["typical_amount"].sum()
            col2.metric("Estimated monthly total", f"${monthly:,.2f}")
            col3.metric("Files processed", len(uploaded_files))

            # Download button
            csv_bytes = df.to_csv(index=False).encode()
            st.download_button(
                label="Download results as CSV",
                data=csv_bytes,
                file_name="subwatch_results.csv",
                mime="text/csv",
            )
        else:
            st.info("No likely subscriptions detected. Try lowering the minimum occurrences or uploading more months.")

    except Exception as e:
        st.error(f"Could not process the files: {e}")
        st.markdown("Make sure your CSVs contain at least `date` and `amount` columns, plus `merchant` or `description`.")

else:
    st.info("Upload one or more CSV files to get started.")