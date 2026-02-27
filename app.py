from __future__ import annotations

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from src.auth import get_active_user_id
from src.config import CATEGORIES, EXPENSE_CATEGORIES, TRANSACTION_TYPES
from src.db import init_db
from src.finance_service import (
    add_transaction,
    delete_transaction,
    get_budget_alerts,
    get_budget_limits,
    get_category_breakdown_current_month,
    get_emergency_fund_target,
    get_income_expense_trend,
    get_month_metrics,
    get_monthly_summary,
    get_transactions,
    get_weekly_summary,
    set_emergency_fund_target,
    update_transaction,
    upsert_budget_limit,
)


st.set_page_config(page_title="Personal Financial Control System", page_icon="💼", layout="wide")

# Lightweight CSS for clean spacing and centered chart containers.
st.markdown(
    """
    <style>
        .main > div {
            max-width: 1200px;
            margin: 0 auto;
        }
        @media (max-width: 768px) {
            .main > div {
                padding: 0.5rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# System bootstrap: ensure schema exists and user context is available.
init_db()
user_id = get_active_user_id()

st.title("Personal Financial Control System")
st.caption("Discipline-first finance OS for a student entrepreneur")

# Sidebar contains operator controls and future SaaS placeholders.
with st.sidebar:
    st.subheader("System Controls")
    st.info("Auth placeholder active: single local user mode.")

    emergency_target = get_emergency_fund_target(user_id)
    new_target = st.number_input(
        "Emergency Fund Target (PHP)",
        min_value=0.0,
        value=float(emergency_target),
        step=500.0,
    )
    if st.button("Save Emergency Target", use_container_width=True):
        set_emergency_fund_target(user_id, new_target)
        st.success("Emergency fund target updated.")

    st.markdown("---")
    st.write("**Budget Limits (Monthly)**")
    budget_category = st.selectbox("Category", EXPENSE_CATEGORIES)
    budget_limit = st.number_input("Limit (PHP)", min_value=0.0, step=100.0, key="budget_limit")
    if st.button("Save Budget Limit", use_container_width=True):
        upsert_budget_limit(user_id, budget_category, budget_limit)
        st.success(f"Budget for {budget_category} saved.")

# Input form for adding new transactions.
with st.expander("Add New Transaction", expanded=True):
    with st.form("add_txn_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            txn_type = st.selectbox("Type", TRANSACTION_TYPES)
        with col2:
            category = st.selectbox("Category", CATEGORIES)
        with col3:
            amount = st.number_input("Amount (PHP)", min_value=0.0, step=50.0)

        col4, col5 = st.columns([1, 2])
        with col4:
            txn_date = st.date_input("Transaction Date", value=date.today())
        with col5:
            notes = st.text_input("Notes")

        submitted = st.form_submit_button("Add Transaction", use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("Amount must be greater than 0.")
            elif txn_type == "income" and category != "Income":
                st.warning("For consistency, income should use the 'Income' category.")
            else:
                add_transaction(user_id, txn_type, category, amount, notes, txn_date)
                st.success("Transaction added.")
                st.rerun()

metrics = get_month_metrics(user_id)

# Top dashboard metrics.
mcol1, mcol2, mcol3, mcol4, mcol5, mcol6 = st.columns(6)
mcol1.metric("Total Balance", f"₱{metrics['total_balance']:,.2f}")
mcol2.metric("Income This Month", f"₱{metrics['income_month']:,.2f}")
mcol3.metric("Expenses This Month", f"₱{metrics['expense_month']:,.2f}")
mcol4.metric("Savings %", f"{metrics['savings_pct']:.2f}%")
mcol5.metric("Net Cashflow (Month)", f"₱{metrics['net_cashflow_month']:,.2f}")
mcol6.metric("7D Expense Avg", f"₱{metrics['rolling_7d_expense_avg']:,.2f}")

# Emergency fund progress tracking.
emergency_target = get_emergency_fund_target(user_id)
if emergency_target > 0:
    progress = max(0.0, min(1.0, metrics["total_balance"] / emergency_target))
    st.progress(progress, text=f"Emergency Fund Progress: ₱{metrics['total_balance']:,.2f} / ₱{emergency_target:,.2f}")
else:
    st.info("Set an emergency fund target from the sidebar.")

# Budget warning alerts by category.
budget_alerts = get_budget_alerts(user_id)
if not budget_alerts.empty:
    for _, row in budget_alerts.iterrows():
        if row["monthly_limit"] <= 0:
            continue
        if row["usage_pct"] >= 100:
            st.error(f"Budget exceeded: {row['category']} at {row['usage_pct']:.1f}% this month.")
        elif row["usage_pct"] >= 90:
            st.warning(f"Budget warning: {row['category']} at {row['usage_pct']:.1f}% this month.")

trend_df = get_income_expense_trend(user_id)
category_df = get_category_breakdown_current_month(user_id)

# Centered charts section.
left, center, right = st.columns([1, 4, 1])
with center:
    st.subheader("Income vs Expense Trend (Last 90 Days)")
    if trend_df.empty:
        st.info("Not enough data for trend chart.")
    else:
        trend_chart = trend_df.melt(
            id_vars=["txn_date"], value_vars=["income", "expense"], var_name="type", value_name="amount"
        )
        chart = (
            alt.Chart(trend_chart)
            .mark_line(point=True)
            .encode(
                x=alt.X("txn_date:T", title="Date"),
                y=alt.Y("amount:Q", title="Amount (PHP)"),
                color=alt.Color("type:N", title="Type"),
                tooltip=["txn_date:T", "type:N", "amount:Q"],
            )
            .properties(height=320)
        )
        st.altair_chart(chart, use_container_width=True)

    st.subheader("Category Breakdown (Current Month Expenses)")
    if category_df.empty:
        st.info("No expense transactions for current month.")
    else:
        pie = (
            alt.Chart(category_df)
            .mark_arc(innerRadius=50)
            .encode(
                theta=alt.Theta(field="total", type="quantitative"),
                color=alt.Color(field="category", type="nominal"),
                tooltip=["category", "total"],
            )
            .properties(height=320)
        )
        st.altair_chart(pie, use_container_width=True)

# Weekly and monthly summaries.
st.subheader("Weekly & Monthly Summaries")
weekly_df = get_weekly_summary(user_id)
monthly_df = get_monthly_summary(user_id)
summary_col1, summary_col2 = st.columns(2)
summary_col1.write("**Weekly Summary**")
summary_col1.dataframe(weekly_df, use_container_width=True, hide_index=True)
summary_col2.write("**Monthly Summary**")
summary_col2.dataframe(monthly_df, use_container_width=True, hide_index=True)

# Transaction management (read, edit, delete).
st.subheader("Transaction Ledger")
ledger_df = get_transactions(user_id)
if ledger_df.empty:
    st.info("No transactions yet.")
else:
    display_df = ledger_df.copy()
    display_df["txn_date"] = display_df["txn_date"].dt.date
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    tx_ids = display_df["id"].tolist()
    selected_id = st.selectbox("Select transaction ID", tx_ids)
    selected_row = display_df[display_df["id"] == selected_id].iloc[0]

    with st.expander("Edit Selected Transaction"):
        with st.form("edit_txn_form"):
            ecol1, ecol2, ecol3 = st.columns(3)
            with ecol1:
                e_type = st.selectbox("Type", TRANSACTION_TYPES, index=TRANSACTION_TYPES.index(selected_row["txn_type"]))
            with ecol2:
                e_category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(selected_row["category"]))
            with ecol3:
                e_amount = st.number_input("Amount (PHP)", min_value=0.0, value=float(selected_row["amount"]), step=50.0)

            edcol1, edcol2 = st.columns([1, 2])
            with edcol1:
                e_date = st.date_input("Transaction Date", value=pd.to_datetime(selected_row["txn_date"]).date())
            with edcol2:
                e_notes = st.text_input("Notes", value=str(selected_row["notes"] or ""))

            if st.form_submit_button("Save Changes", use_container_width=True):
                update_transaction(selected_id, user_id, e_type, e_category, e_amount, e_notes, e_date)
                st.success("Transaction updated.")
                st.rerun()

    with st.expander("Delete Selected Transaction"):
        confirm_delete = st.checkbox("I understand this cannot be undone.")
        if st.button("Delete Transaction", type="primary", use_container_width=True, disabled=not confirm_delete):
            delete_transaction(selected_id, user_id)
            st.success("Transaction deleted.")
            st.rerun()

# Budget table and CSV export.
st.subheader("Budget Table & Export")
budgets_df = get_budget_limits(user_id)
if budgets_df.empty:
    st.caption("No budget limits set yet.")
else:
    st.dataframe(budgets_df, use_container_width=True, hide_index=True)

if not ledger_df.empty:
    export_df = ledger_df.copy().sort_values(by=["txn_date", "id"], ascending=[False, False])
    export_df["txn_date"] = pd.to_datetime(export_df["txn_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    export_df["created_at"] = pd.to_datetime(export_df["created_at"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    export_df["updated_at"] = pd.to_datetime(export_df["updated_at"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    export_df = export_df.rename(
        columns={
            "id": "transaction_id",
            "txn_type": "type",
            "txn_date": "transaction_date",
        }
    )
    export_df = export_df[
        [
            "transaction_id",
            "transaction_date",
            "type",
            "category",
            "amount",
            "notes",
            "created_at",
            "updated_at",
        ]
    ]

    csv_data = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Export Transactions to CSV",
        data=csv_data,
        file_name="transactions_export.csv",
        mime="text/csv",
        use_container_width=False,
    )

    emergency_saved_total = max(0.0, metrics["total_balance"])
    emergency_remaining = max(0.0, emergency_target - emergency_saved_total)
    emergency_progress_pct = (emergency_saved_total / emergency_target * 100) if emergency_target > 0 else 0.0

    summary_df = pd.DataFrame(
        [
            {"metric": "Total Balance", "value": round(metrics["total_balance"], 2)},
            {"metric": "Total Income This Month", "value": round(metrics["income_month"], 2)},
            {"metric": "Total Expenses This Month", "value": round(metrics["expense_month"], 2)},
            {"metric": "Savings Percentage", "value": round(metrics["savings_pct"], 2)},
            {"metric": "Net Cashflow This Month", "value": round(metrics["net_cashflow_month"], 2)},
            {"metric": "7-Day Rolling Expense Average", "value": round(metrics["rolling_7d_expense_avg"], 2)},
            {"metric": "Emergency Fund Target", "value": round(emergency_target, 2)},
            {"metric": "Total Emergency Savings", "value": round(emergency_saved_total, 2)},
            {"metric": "Emergency Savings Remaining", "value": round(emergency_remaining, 2)},
            {"metric": "Emergency Fund Progress %", "value": round(emergency_progress_pct, 2)},
        ]
    )
    summary_csv_data = summary_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Export Financial Summary to CSV",
        data=summary_csv_data,
        file_name="financial_summary_export.csv",
        mime="text/csv",
        use_container_width=False,
    )
