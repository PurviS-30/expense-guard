import pandas as pd
import streamlit as st

from tracker.anomaly import detect_anomalies
from tracker.data import load_csv, to_export

st.set_page_config(page_title="Expense Guard", layout="wide")


def highlight_flagged(row: pd.Series):
    if row["Status"] == "Flagged":
        return ["background-color: #FEF2F2; color: #991B1B"] * len(row)
    return [""] * len(row)


if "expenses" not in st.session_state:
    st.session_state.expenses = load_csv("data/sample.csv")

with st.sidebar:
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
        category = st.selectbox(
            "Category", ["Food", "Subscription", "Transport", "Utilities", "Other"]
        )
        amount = st.number_input("Amount (INR)", min_value=1.0, step=50.0)
        submitted = st.form_submit_button("Add Entry", use_container_width=True)

        if submitted and desc.strip():
            new_row = pd.DataFrame(
                [
                    {
                        "Date": str(date),
                        "Description": desc.strip(),
                        "Category": category,
                        "Amount": float(amount),
                    }
                ]
            )
            st.session_state.expenses = pd.concat(
                [st.session_state.expenses, new_row], ignore_index=True
            )
            st.rerun()

    st.divider()
    st.subheader("Import CSV")
    uploaded = st.file_uploader("Upload transactions", type=["csv"])
    if uploaded is not None:
        try:
            st.session_state.expenses = load_csv(uploaded)
            st.success(f"Loaded {len(st.session_state.expenses)} rows.")
        except Exception as exc:
            st.error(f"Could not parse CSV: {exc}")

st.title("Expense Guard")
st.caption("Personal expense tracking with Modified Z-score (MAD) anomaly detection.")

df = detect_anomalies(st.session_state.expenses, contamination=contamination)

total_spend = df["Amount"].sum()
flagged_count = int((df["Status"] == "Flagged").sum())
flagged_amount = df.loc[df["Status"] == "Flagged", "Amount"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Spend", f"INR {total_spend:,.0f}")
c2.metric("Transactions", len(df))
c3.metric("Flagged Entries", flagged_count)
c4.metric("Flagged Value", f"INR {flagged_amount:,.0f}")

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
        use_container_width=True,
        hide_index=True,
        column_config={
            "Amount": st.column_config.ProgressColumn(
                "Total Spend (INR)",
                format="INR %.0f",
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
        use_container_width=True,
        hide_index=True,
    )

    csv_export = to_export(display_df)
    st.download_button(
        label="Export Sanitized CSV",
        data=csv_export,
        file_name="expense_guard_report.csv",
        mime="text/csv",
    )