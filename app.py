import pandas as pd
import streamlit as st

from tracker.anomaly import detect_anomalies
from tracker.data import load_csv, to_export

st.set_page_config(page_title="Expense Guard", layout="wide")

def highlight_flagged(row: pd.Series):
    if row["Status"] == "Flagged":
        CATEGORY_COLORS = {
    "Food": "background-color: #1E3A2F; color: #86EFAC;",        
    "Transport": "background-color: #1E293B; color: #93C5FD;",   
    "Other": "background-color: #2E1F3A; color: #D8B4FE;",       
}

def style_row(row):
    if row["Status"] == "Flagged":
        return ["background-color: #FEF2F2; color: #991B1B;"] * len(row)
        
    styles = [""] * len(row)
    cat_style = CATEGORY_COLORS.get(row["Category"], "")
    if cat_style:
        cat_idx = row.index.get_loc("Category")
        styles[cat_idx] = cat_style
    return styles

if "expenses" not in st.session_state:
    st.session_state.expenses = pd.DataFrame(
        columns=["Date", "Description", "Category", "Amount"]
    )

with st.sidebar:
    st.subheader("Customize App")
    currency = "INR"
    raw_categories = st.text_input(
        "Categories",
        "Food, Subscription, Transport, Utilities, Other",
    )
    categories = [c.strip() for c in raw_categories.split(",") if c.strip()] or ["Other"]

    st.divider()
    st.subheader("Model Settings")
    contamination = st.slider(
        "Anomaly sensitivity",
        min_value=0.05,
        max_value=0.40,
        value=0.20,
        step=0.05,
    )

    st.divider()
    st.subheader("Add Transaction")
    with st.form("expense_form", clear_on_submit=True):
        date = st.date_input("Date")
        desc = st.text_input("Description", placeholder="e.g., Cloud Hosting")
        category = st.selectbox("Category", categories)
        amount_raw = st.text_input(f"Amount ({currency})", placeholder="e.g., 1,500")
        submitted = st.form_submit_button("Add Entry", width="stretch")

        if submitted and desc.strip():
            cleaned = amount_raw.replace(",", "").strip()
            try:
                amount = float(cleaned)
                if amount <= 0:
                    st.error("Amount must be greater than 0.")
                else:
                    new_row = pd.DataFrame(
                        [
                            {
                            "Date": str(date),
                            "Description": desc.strip(),
                            "Category": category,
                            "Amount": amount,
                            }
                        ]
                    )
                    st.session_state.expenses = pd.concat(
                        [st.session_state.expenses, new_row], ignore_index=True)
                    st.rerun()
            except ValueError:
                st.error("Enter a valid number (e.g., 1500 or 1,500).") 

    st.divider()
    st.subheader("Import CSV")
    uploaded = st.file_uploader("Upload transactions", type=["csv"])
    if uploaded is not None:
        try:
            st.session_state.expenses = load_csv(uploaded)
            st.success(f"Loaded {len(st.session_state.expenses)} rows.")
        except Exception as exc:
            st.error(f"Could not parse CSV: {exc}")

    if not st.session_state.expenses.empty:
        st.divider()
        if st.button("Clear All Data", width="stretch"):
            st.session_state.expenses = pd.DataFrame(
                columns=["Date", "Description", "Category", "Amount"]
            )
            st.rerun()

st.title("Expense Guard")
st.caption("Personal expense tracking with Modified Z-score (MAD) anomaly detection.")

if st.session_state.expenses.empty:
    st.info(
        "No transactions yet. Use the sidebar to add an entry or upload a CSV file."
    )
    st.stop()

df = detect_anomalies(st.session_state.expenses, contamination=contamination)

total_spend = df["Amount"].sum()
flagged_count = int((df["Status"] == "Flagged").sum())
flagged_amount = df.loc[df["Status"] == "Flagged", "Amount"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Spend", f"{currency} {total_spend:,.0f}")
c2.metric("Transactions", len(df))
c3.metric("Flagged Entries", flagged_count)
c4.metric("Flagged Value", f"{currency} {flagged_amount:,.0f}")

st.divider()

left_col, right_col = st.columns([1.2, 2])

with left_col:
    st.subheader("Spend by Category")
    cat_summary = (
        df.groupby("Category", as_index=False)["Amount"]
        .sum()
        .sort_values("Amount", ascending=False)
    )
    max_amount = float(cat_summary["Amount"].max()) if not cat_summary.empty else 1.0
    st.dataframe(
        cat_summary,
        width="stretch",
        hide_index=True,
        column_config={
            "Amount": st.column_config.ProgressColumn(
                f"Total Spend ({currency})",
                format=f"{currency} %.0f",
                min_value=0,
                max_value=max_amount,
            )
        },
    )

with right_col:
    st.subheader("Transaction Log")
    display_df = df[["Date", "Description", "Category", "Amount", "Status"]]
    st.dataframe(
        display_df.style.apply(highlight_flagged, axis=1).format(
            {"Amount": "{:,.2f}"}
        ),
        width="stretch",
        hide_index=True,
    )

    csv_export = to_export(display_df)
    st.download_button(
        label="Export Sanitized CSV",
        data=csv_export,
        file_name="expense_guard_report.csv",
        mime="text/csv",
    )
