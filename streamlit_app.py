"""Streamlit web UI for Smart Expense Tracker.

Reuses the existing domain models, services, and CSV repositories directly.
Run with: streamlit run streamlit_app.py
"""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from repositories.csv_budget_repository import CSVBudgetRepository
from repositories.csv_expense_repository import CSVExpenseRepository
from services.budget_service import BudgetService
from services.expense_manager import ExpenseManager
from utils.exceptions import ExpenseTrackerError
from utils.formatters import format_currency
from utils.validators import CATEGORIES, PAYMENT_METHODS

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

st.set_page_config(
    page_title="Smart Expense Tracker",
    page_icon="💰",
    layout="wide",
)

# Subtle executive palette matching the UI & I/O specification
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #17324D !important; font-weight: 700; }
    section[data-testid="stSidebar"] { background-color: #17324D; }
    section[data-testid="stSidebar"] * { color: #F4F7FA !important; }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE4EC;
        border-top: 4px solid #2F6690;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        box-shadow: 0 2px 8px rgba(23, 50, 77, 0.06);
    }
    div[data-testid="stMetricLabel"] p { color: #5C6F84 !important; font-weight: 600; }
    div[data-testid="stMetricValue"] div { color: #17324D !important; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

def load_services():
    expense_repo = CSVExpenseRepository(DATA_DIR / "expenses.csv")
    budget_repo = CSVBudgetRepository(DATA_DIR / "budgets.csv")
    manager = ExpenseManager(expense_repo)
    budget_service = BudgetService(budget_repo)
    return manager, budget_service


try:
    manager, budget_service = load_services()
except ExpenseTrackerError as exc:
    st.error(f"Startup Error: {exc}")
    st.stop()

for warning in manager.load_warnings + budget_service.load_warnings:
    st.warning(f"Data warning: {warning}")

# Sidebar navigation
st.sidebar.title("💰 Smart Expense Tracker")
page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Add Expense", "Transactions", "Reports", "Budget"],
)
st.sidebar.divider()
st.sidebar.caption("Local-first CSV storage in `data/`")

today = date.today()
default_ym = today.strftime("%Y-%m")


def expenses_to_df(expenses) -> pd.DataFrame:
    if not expenses:
        return pd.DataFrame(
            columns=["ID", "Date", "Category", "Description", "Payment", "Amount (₹)"]
        )
    return pd.DataFrame(
        [
            {
                "ID": e.expense_id,
                "Date": e.expense_date.isoformat(),
                "Category": e.category,
                "Description": e.description,
                "Payment": e.payment_method,
                "Amount (₹)": float(e.amount),
            }
            for e in expenses
        ]
    )


# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
if page == "Dashboard":
    st.title("Dashboard")
    selected_ym = st.text_input("Month (YYYY-MM)", value=default_ym, max_chars=7)

    try:
        summary = manager.monthly_summary(selected_ym)
        b_status = budget_service.get_budget_status(selected_ym, summary["total"])
    except ExpenseTrackerError as exc:
        st.error(str(exc))
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Spent", format_currency(summary["total"]))
    c2.metric("Transactions", summary["count"])
    c3.metric("Avg Daily Spend", format_currency(summary["avg_daily"]))
    if b_status["budget_set"]:
        c4.metric(
            "Budget Remaining",
            format_currency(b_status["remaining"]),
            delta=f"{b_status['usage_pct']}% used ({b_status['status']})",
            delta_color="inverse" if b_status["status"] in ("Warning", "Exceeded") else "normal",
        )
    else:
        c4.metric("Budget Remaining", "Not Set")

    if b_status["budget_set"]:
        pct_clamped = min(float(b_status["usage_pct"]) / 100.0, 1.0)
        st.progress(pct_clamped)
        if b_status["status"] == "Exceeded":
            st.error(b_status["message"])
        elif b_status["status"] == "Warning":
            st.warning(b_status["message"])
        else:
            st.success(b_status["message"])
    else:
        st.info("No monthly budget set yet. Go to **Budget** to set one.")

    col_left, col_right = st.columns([1.2, 1])
    with col_left:
        st.subheader("Recent Transactions")
        month_expenses = [
            e for e in manager.view_expenses() if e.year_month == selected_ym
        ][:10]
        if month_expenses:
            st.dataframe(
                expenses_to_df(month_expenses),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No expenses recorded for this month yet.")

    with col_right:
        st.subheader("Spending by Category")
        if summary["categories"]:
            cat_df = pd.DataFrame(
                [
                    {"Category": cat, "Amount": float(amt)}
                    for cat, amt, _ in summary["categories"]
                ]
            ).set_index("Category")
            st.bar_chart(cat_df, color="#2F6690")
        else:
            st.info("No category data for this month.")


# ---------------------------------------------------------------------------
# ADD EXPENSE
# ---------------------------------------------------------------------------
elif page == "Add Expense":
    st.title("Add New Expense")
    with st.form("add_expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            amount_str = st.text_input("Amount (₹) *", placeholder="e.g. 250.00")
            category = st.selectbox("Category *", CATEGORIES)
            exp_date = st.date_input("Date *", value=today)
        with col2:
            payment = st.selectbox("Payment Method *", PAYMENT_METHODS)
            description = st.text_input("Description *", placeholder="e.g. Lunch with friends")

        submitted = st.form_submit_button("Save Expense", type="primary")
        if submitted:
            try:
                expense = manager.add_expense(
                    amount_str,
                    category,
                    description,
                    exp_date.isoformat(),
                    payment,
                )
                st.success(f"Expense #{expense.expense_id} saved successfully!")

                summary = manager.monthly_summary(expense.year_month)
                b_status = budget_service.get_budget_status(expense.year_month, summary["total"])
                if b_status["budget_set"] and b_status["status"] == "Exceeded":
                    st.error(b_status["message"])
                elif b_status["budget_set"] and b_status["status"] == "Warning":
                    st.warning(b_status["message"])
            except ExpenseTrackerError as exc:
                st.error(str(exc))


# ---------------------------------------------------------------------------
# TRANSACTIONS (View, Filter, Edit, Delete)
# ---------------------------------------------------------------------------
elif page == "Transactions":
    st.title("Transactions")

    with st.expander("Search & Filter", expanded=True):
        f1, f2, f3 = st.columns(3)
        keyword = f1.text_input("Keyword (ID / description / category)")
        cat_filter = f2.selectbox("Category", ["All"] + CATEGORIES)
        pay_filter = f3.selectbox("Payment Method", ["All"] + PAYMENT_METHODS)

    filtered = manager.search_expenses(
        keyword=keyword if keyword.strip() else None,
        category=None if cat_filter == "All" else cat_filter,
        payment_method=None if pay_filter == "All" else pay_filter,
    )

    df = expenses_to_df(filtered)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption(
        f"Filtered count: **{len(filtered)}** | Filtered subtotal: **{format_currency(manager.calculate_total(filtered))}**"
    )

    if filtered:
        st.download_button(
            "Download Filtered CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="smart_expense_tracker_export.csv",
            mime="text/csv",
        )

    all_expenses = manager.view_expenses()
    if all_expenses:
        st.divider()
        st.subheader("Edit or Delete an Expense")
        id_options = [e.expense_id for e in all_expenses]
        selected_id = st.selectbox("Select Expense ID", id_options)
        target = manager.get_expense(selected_id)

        tab_edit, tab_delete = st.tabs(["Edit Expense", "Delete Expense"])
        with tab_edit:
            with st.form("edit_expense_form"):
                c1, c2 = st.columns(2)
                new_amount = c1.text_input("Amount (₹)", value=f"{target.amount:.2f}")
                new_cat = c1.selectbox(
                    "Category",
                    CATEGORIES,
                    index=CATEGORIES.index(target.category),
                )
                new_date = c1.date_input("Date", value=target.expense_date)
                new_pay = c2.selectbox(
                    "Payment Method",
                    PAYMENT_METHODS,
                    index=PAYMENT_METHODS.index(target.payment_method),
                )
                new_desc = c2.text_input("Description", value=target.description)
                if st.form_submit_button("Update Expense", type="primary"):
                    try:
                        updated = manager.update_expense(
                            selected_id,
                            amount_raw=new_amount,
                            category_raw=new_cat,
                            description_raw=new_desc,
                            date_raw=new_date.isoformat(),
                            payment_raw=new_pay,
                        )
                        st.success(f"Expense #{updated.expense_id} updated!")
                        st.rerun()
                    except ExpenseTrackerError as exc:
                        st.error(str(exc))

        with tab_delete:
            st.warning(
                f"Delete expense **#{target.expense_id}** — {target.description} — "
                f"**{format_currency(target.amount)}**? This action cannot be undone."
            )
            if st.button("Confirm Delete", type="primary"):
                try:
                    manager.delete_expense(selected_id, confirmed=True)
                    st.success(f"Expense #{selected_id} deleted.")
                    st.rerun()
                except ExpenseTrackerError as exc:
                    st.error(str(exc))


# ---------------------------------------------------------------------------
# REPORTS
# ---------------------------------------------------------------------------
elif page == "Reports":
    st.title("Reports & Category Analysis")
    mode = st.radio("Scope", ["Specific Month", "All Time"], horizontal=True)
    ym = None
    if mode == "Specific Month":
        ym = st.text_input("Month (YYYY-MM)", value=default_ym, max_chars=7)

    try:
        rows, grand_total = manager.category_summary(ym)
    except ExpenseTrackerError as exc:
        st.error(str(exc))
        st.stop()

    if not rows:
        st.info("No expenses recorded for this period.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Category Breakdown Table")
            rep_df = pd.DataFrame(
                [
                    {
                        "Category": cat,
                        "Amount (₹)": float(amt),
                        "Share (%)": float(pct),
                    }
                    for cat, amt, pct in rows
                ]
            )
            st.dataframe(rep_df, use_container_width=True, hide_index=True)
            st.metric("Period Total", format_currency(grand_total))

        with c2:
            st.subheader("Spending Chart")
            chart_df = rep_df[["Category", "Amount (₹)"]].set_index("Category")
            st.bar_chart(chart_df, color="#3A7D8C")


# ---------------------------------------------------------------------------
# BUDGET
# ---------------------------------------------------------------------------
elif page == "Budget":
    st.title("Monthly Budget Management")

    with st.form("set_budget_form"):
        c1, c2 = st.columns(2)
        ym_input = c1.text_input("Month (YYYY-MM)", value=default_ym, max_chars=7)
        amt_input = c2.text_input("Budget Amount (₹)", placeholder="e.g. 10000.00")
        if st.form_submit_button("Save Monthly Budget", type="primary"):
            try:
                saved = budget_service.set_budget(ym_input, amt_input)
                st.success(
                    f"Budget for **{saved.year_month}** set to **{format_currency(saved.budget_amount)}**."
                )
            except ExpenseTrackerError as exc:
                st.error(str(exc))

    st.divider()
    st.subheader("Check Budget Status")
    check_ym = st.text_input("Check Month (YYYY-MM)", value=default_ym, max_chars=7, key="check_ym")
    try:
        spent = manager.monthly_summary(check_ym)["total"]
        status = budget_service.get_budget_status(check_ym, spent)
    except ExpenseTrackerError as exc:
        st.error(str(exc))
        st.stop()

    if status["budget_set"]:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Monthly Budget", format_currency(status["budget_amount"]))
        m2.metric("Total Spent", format_currency(status["spent"]))
        m3.metric("Remaining", format_currency(status["remaining"]))
        m4.metric("Usage", f"{status['usage_pct']}%")
        st.progress(min(float(status["usage_pct"]) / 100.0, 1.0))
        if status["status"] == "Exceeded":
            st.error(status["message"])
        elif status["status"] == "Warning":
            st.warning(status["message"])
        else:
            st.success(status["message"])
    else:
        st.info(status["message"])