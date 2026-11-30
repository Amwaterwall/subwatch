"""Streamlit web interface for Subwatch.

This is the User layer for the web version of the app.
Users can:
- Upload one or more bank CSV files
- See automatically detected subscription suggestions
- Accept, reject, or merge those suggestions
- Manually add any subscription the detector missed
- Download the confirmed watchlist

All processing stays local. No data is sent to the internet.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from application.service import SubscriptionService


# Page configuration
st.set_page_config(page_title="Subwatch", page_icon="💳", layout="wide")

# ---------------------------------------------------------------------------
# Session state
# These values live only while the browser tab is open.
# Refreshing the page clears them (persistent storage is a future feature).
# ---------------------------------------------------------------------------
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0          # used to force the file uploader to reset
if "review_status" not in st.session_state:
    st.session_state.review_status = {}        # merchant_key -> "accepted" | "rejected"
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []            # list of accepted / manually added subscriptions


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("💳 Subwatch")
st.caption("Detect recurring subscriptions from bank CSV exports")


# ---------------------------------------------------------------------------
# Sidebar – settings and clear button
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")

    # How many times a charge must appear before it is considered recurring
    min_occurrences = st.slider(
        "Minimum occurrences",
        min_value=2,
        max_value=12,
        value=3,
        help="How many times a charge must appear to be considered recurring",
    )

    st.markdown("---")

    # Clears uploaded files, review decisions, and the watchlist
    if st.button("Clear all files & results", type="secondary"):
        st.session_state.uploader_key += 1
        st.session_state.review_status = {}
        st.session_state.watchlist = []
        st.rerun()

    st.markdown("---")
    st.markdown("**Expected CSV columns**")
    st.code("date, amount, merchant (or description)")


# ---------------------------------------------------------------------------
# File uploader
# Changing the key forces Streamlit to forget previously uploaded files.
# ---------------------------------------------------------------------------
uploaded_files = st.file_uploader(
    "Drop your bank CSV files here",
    type=["csv"],
    accept_multiple_files=True,
    help="You can upload multiple statement files at once",
    key=f"uploader_{st.session_state.uploader_key}",
)


# ---------------------------------------------------------------------------
# Main area – only shown after files are uploaded
# ---------------------------------------------------------------------------
if uploaded_files:
    st.success(f"Loaded {len(uploaded_files)} file(s)")

    service = SubscriptionService()

    try:
        # Run the existing layered pipeline (data → domain)
        with st.spinner("Analyzing transactions..."):
            results = service.detect_from_buffers(
                buffers=uploaded_files,
                min_occurrences=min_occurrences,
            )

        if results:
            df = pd.DataFrame(results)

            # ----------------------------------------------------------------
            # Summary metrics
            # ----------------------------------------------------------------
            col1, col2, col3 = st.columns(3)
            col1.metric("Suggestions found", len(results))
            monthly = df["typical_amount"].sum()
            col2.metric("Estimated monthly total", f"${monthly:,.2f}")
            col3.metric("Files processed", len(uploaded_files))

            # ----------------------------------------------------------------
            # Review section – Accept / Reject each suggestion
            # ----------------------------------------------------------------
            st.subheader("Review suggestions")
            st.caption("Accept to add to your watchlist, Reject to dismiss, or Merge similar items.")

            for idx, row in df.iterrows():
                # Unique key for this suggestion
                key = row.get("merchant_normalized", row["merchant"])
                status = st.session_state.review_status.get(key, "pending")

                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 1, 2])

                    with c1:
                        known = "✓ known service" if row.get("known_service") else ""
                        st.markdown(
                            f"**{row['merchant']}**  \n"
                            f"${row['typical_amount']:.2f} · {row.get('cadence', '—')} · "
                            f"{row['occurrences']} times · {row['confidence']} {known}"
                        )
                        if row.get("next_charge"):
                            st.caption(
                                f"Next charge: {row['next_charge']} · "
                                f"Cancel by: {row.get('cancel_by', '—')}"
                            )

                    with c2:
                        st.caption(f"Last seen: {row.get('last_seen', '—')}")

                    with c3:
                        if status == "accepted":
                            st.success("Accepted")
                        elif status == "rejected":
                            st.error("Rejected")
                        else:
                            # Show Accept / Reject buttons only while still pending
                            a, r = st.columns(2)
                            if a.button("Accept", key=f"acc_{idx}"):
                                st.session_state.review_status[key] = "accepted"
                                # Add to watchlist if not already present
                                if key not in [w.get("merchant_normalized") for w in st.session_state.watchlist]:
                                    st.session_state.watchlist.append(row.to_dict())
                                st.rerun()
                            if r.button("Reject", key=f"rej_{idx}"):
                                st.session_state.review_status[key] = "rejected"
                                # Remove from watchlist if it was previously accepted
                                st.session_state.watchlist = [
                                    w for w in st.session_state.watchlist
                                    if w.get("merchant_normalized") != key
                                ]
                                st.rerun()

            # ----------------------------------------------------------------
            # Merge section – combine two or more pending suggestions
            # ----------------------------------------------------------------
            pending = [
                r for _, r in df.iterrows()
                if st.session_state.review_status.get(
                    r.get("merchant_normalized", r["merchant"]), "pending"
                ) == "pending"
            ]
            if len(pending) >= 2:
                st.markdown("---")
                st.subheader("Merge similar suggestions")
                options = [f"{r['merchant']} (${r['typical_amount']:.2f})" for r in pending]
                selected = st.multiselect("Select two or more to merge into one", options)
                if st.button("Merge selected") and len(selected) >= 2:
                    # Keep the first selected item, reject the rest
                    first_label = selected[0]
                    first_row = next(
                        r for r in pending
                        if f"{r['merchant']} (${r['typical_amount']:.2f})" == first_label
                    )
                    first_key = first_row.get("merchant_normalized", first_row["merchant"])
                    st.session_state.review_status[first_key] = "accepted"
                    if first_key not in [w.get("merchant_normalized") for w in st.session_state.watchlist]:
                        st.session_state.watchlist.append(first_row.to_dict())
                    for label in selected[1:]:
                        r = next(
                            r for r in pending
                            if f"{r['merchant']} (${r['typical_amount']:.2f})" == label
                        )
                        k = r.get("merchant_normalized", r["merchant"])
                        st.session_state.review_status[k] = "rejected"
                    st.success(f"Merged {len(selected)} items into '{first_row['merchant']}'")
                    st.rerun()

            # ----------------------------------------------------------------
            # Manual add – for subscriptions the detector missed
            # ----------------------------------------------------------------
            st.markdown("---")
            st.subheader("Add a missed subscription")
            st.caption("Use this if the detector did not find a subscription you know about.")

            with st.form("manual_add_form"):
                m_col1, m_col2 = st.columns(2)
                merchant_name = m_col1.text_input("Merchant name", placeholder="e.g. Netflix")
                amount = m_col2.number_input("Typical amount ($)", min_value=0.0, step=0.01, value=9.99)
                cadence = st.selectbox("Cadence", ["monthly", "weekly", "annual"])
                last_seen = st.date_input("Last seen date", value=datetime.today())
                submitted = st.form_submit_button("Add to watchlist")

                if submitted and merchant_name.strip():
                    # Simple next-charge / cancel-by calculation
                    gap_days = {"weekly": 7, "monthly": 30, "annual": 365}[cadence]
                    next_charge = last_seen + timedelta(days=gap_days)
                    cancel_by = next_charge - timedelta(days=3)

                    manual_entry = {
                        "merchant": merchant_name.strip(),
                        "merchant_normalized": merchant_name.strip().lower(),
                        "typical_amount": round(float(amount), 2),
                        "occurrences": 1,
                        "months_seen": 1,
                        "median_days_between": gap_days,
                        "cadence": cadence,
                        "last_seen": last_seen.strftime("%Y-%m-%d"),
                        "next_charge": next_charge.strftime("%Y-%m-%d"),
                        "cancel_by": cancel_by.strftime("%Y-%m-%d"),
                        "confidence": "manual",
                        "known_service": False,
                    }
                    st.session_state.watchlist.append(manual_entry)
                    st.success(f"Added '{merchant_name}' to the watchlist")
                    st.rerun()

            # ----------------------------------------------------------------
            # Before / after spend summary
            # ----------------------------------------------------------------
            st.markdown("---")
            st.subheader("Spend summary")

            # "Before" = all detected suggestions
            before_total = df["typical_amount"].sum()

            # "After" = only items currently on the confirmed watchlist
            if st.session_state.watchlist:
                after_df = pd.DataFrame(st.session_state.watchlist)
                after_total = after_df["typical_amount"].sum()
            else:
                after_total = 0.0

            savings = before_total - after_total

            s1, s2, s3 = st.columns(3)
            s1.metric("Before (all suggestions)", f"${before_total:,.2f}")
            s2.metric("After (watchlist only)", f"${after_total:,.2f}")
            s3.metric("Potential monthly savings", f"${savings:,.2f}", delta=f"-${savings:,.2f}")

            # ----------------------------------------------------------------
            # Confirmed watchlist
            # ----------------------------------------------------------------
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

            # Optional download of every suggestion (reviewed or not)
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
