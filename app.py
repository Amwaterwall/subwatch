"""Streamlit web interface for Subwatch.

Drag-and-drop one or more bank CSV files and see detected subscriptions.
Includes a review screen to accept, reject, or merge suggestions.
"""

import streamlit as st
import pandas as pd

from application.service import SubscriptionService


st.set_page_config(page_title="Subwatch", page_icon="💳", layout="wide")

# Session state
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "review_status" not in st.session_state:
    st.session_state.review_status = {}  # merchant_norm -> "accepted" | "rejected"
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []

st.title("💳 Subwatch")
st.caption("Detect recurring subscriptions from bank CSV exports")

# Sidebar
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
        st.session_state.review_status = {}
        st.session_state.watchlist = []
        st.rerun()
    st.markdown("---")
    st.markdown("**Expected CSV columns**")
    st.code("date, amount, merchant (or description)")

# File uploader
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
            df = pd.DataFrame(results)

            # Summary metrics
            col1, col2, col3 = st.columns(3)
            col1.metric("Suggestions found", len(results))
            monthly = df["typical_amount"].sum()
            col2.metric("Estimated monthly total", f"${monthly:,.2f}")
            col3.metric("Files processed", len(uploaded_files))

            st.subheader("Review suggestions")
            st.caption("Accept to add to your watchlist, Reject to dismiss, or Merge similar items.")

            # Review table with actions
            for idx, row in df.iterrows():
                key = row.get("merchant_normalized", row["merchant"])
                status = st.session_state.review_status.get(key, "pending")

                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 1, 2])
                    with c1:
                        known = "✓ known service" if row.get("known_service") else ""
                        st.markdown(f"**{row['merchant']}**  \n"
                                    f"${row['typical_amount']:.2f} · {row.get('cadence', '—')} · "
                                    f"{row['occurrences']} times · {row['confidence']} {known}")
                        if row.get("next_charge"):
                            st.caption(f"Next charge: {row['next_charge']} · Cancel by: {row.get('cancel_by', '—')}")
                    with c2:
                        st.caption(f"Last seen: {row.get('last_seen', '—')}")
                    with c3:
                        if status == "accepted":
                            st.success("Accepted")
                        elif status == "rejected":
                            st.error("Rejected")
                        else:
                            a, r = st.columns(2)
                            if a.button("Accept", key=f"acc_{idx}"):
                                st.session_state.review_status[key] = "accepted"
                                if key not in [w.get("merchant_normalized") for w in st.session_state.watchlist]:
                                    st.session_state.watchlist.append(row.to_dict())
                                st.rerun()
                            if r.button("Reject", key=f"rej_{idx}"):
                                st.session_state.review_status[key] = "rejected"
                                st.session_state.watchlist = [
                                    w for w in st.session_state.watchlist
                                    if w.get("merchant_normalized") != key
                                ]
                                st.rerun()

            # Merge section
            pending = [r for _, r in df.iterrows()
                       if st.session_state.review_status.get(r.get("merchant_normalized", r["merchant"]), "pending") == "pending"]
            if len(pending) >= 2:
                st.markdown("---")
                st.subheader("Merge similar suggestions")
                options = [f"{r['merchant']} (${r['typical_amount']:.2f})" for r in pending]
                selected = st.multiselect("Select two or more to merge into one", options)
                if st.button("Merge selected") and len(selected) >= 2:
                    # Simple merge: keep the first, mark others rejected, note the merge
                    first_label = selected[0]
                    first_row = next(r for r in pending if f"{r['merchant']} (${r['typical_amount']:.2f})" == first_label)
                    first_key = first_row.get("merchant_normalized", first_row["merchant"])
                    st.session_state.review_status[first_key] = "accepted"
                    if first_key not in [w.get("merchant_normalized") for w in st.session_state.watchlist]:
                        st.session_state.watchlist.append(first_row.to_dict())
                    for label in selected[1:]:
                        r = next(r for r in pending if f"{r['merchant']} (${r['typical_amount']:.2f})" == label)
                        k = r.get("merchant_normalized", r["merchant"])
                        st.session_state.review_status[k] = "rejected"
                    st.success(f"Merged {len(selected)} items into '{first_row['merchant']}'")
                    st.rerun()

            # Watchlist
            if st.session_state.watchlist:
                st.markdown("---")
                st.subheader("Confirmed watchlist")
                wl_df = pd.DataFrame(st.session_state.watchlist)
                st.dataframe(wl_df, use_container_width=True, hide_index=True)
                csv_bytes = wl_df.to_csv(index=False).encode()
                st.download_button(
                    label="Download watchlist as CSV",
                    data=csv_bytes,
                    file_name="subwatch_watchlist.csv",
                    mime="text/csv",
                )

            # Full results download (optional)
            with st.expander("Download all suggestions (unreviewed)"):
                csv_all = df.to_csv(index=False).encode()
                st.download_button(
                    label="Download all suggestions",
                    data=csv_all,
                    file_name="subwatch_all_suggestions.csv",
                    mime="text/csv",
                )

        else:
            st.info("No likely subscriptions detected. Try lowering the minimum occurrences or uploading more months.")

    except Exception as e:
        st.error(f"Could not process the files: {e}")
        st.markdown("Make sure your CSVs contain at least `date` and `amount` columns, plus `merchant` or `description`.")

else:
    st.info("Upload one or more CSV files to get started.")
