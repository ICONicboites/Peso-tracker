from __future__ import annotations

from datetime import date

import pandas as pd

from src.db import run_command, run_query


def add_transaction(
    user_id: int,
    txn_type: str,
    category: str,
    amount: float,
    notes: str,
    txn_date: date,
) -> int:
    return run_command(
        """
        INSERT INTO transactions (user_id, txn_type, category, amount, notes, txn_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, txn_type, category, amount, notes.strip(), txn_date.isoformat()),
    )


def update_transaction(
    txn_id: int,
    user_id: int,
    txn_type: str,
    category: str,
    amount: float,
    notes: str,
    txn_date: date,
) -> None:
    run_command(
        """
        UPDATE transactions
        SET txn_type = ?,
            category = ?,
            amount = ?,
            notes = ?,
            txn_date = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
        """,
        (txn_type, category, amount, notes.strip(), txn_date.isoformat(), txn_id, user_id),
    )


def delete_transaction(txn_id: int, user_id: int) -> None:
    run_command(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (txn_id, user_id),
    )


def get_transactions(user_id: int, limit: int = 500) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT
            id,
            txn_type,
            category,
            amount,
            notes,
            txn_date,
            datetime(created_at, '+8 hours') AS created_at,
            datetime(updated_at, '+8 hours') AS updated_at
        FROM transactions
        WHERE user_id = ?
        ORDER BY txn_date DESC, id DESC
        LIMIT ?
        """,
        (user_id, limit),
    )
    if not rows:
        return pd.DataFrame(
            columns=["id", "txn_type", "category", "amount", "notes", "txn_date", "created_at", "updated_at"]
        )
    df = pd.DataFrame(rows)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    return df


def get_month_metrics(user_id: int) -> dict:
    rows = run_query(
        """
        SELECT
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE 0 END) AS income_month,
            SUM(CASE WHEN txn_type = 'expense' THEN amount ELSE 0 END) AS expense_month
        FROM transactions
        WHERE user_id = ?
          AND strftime('%Y-%m', txn_date) = strftime('%Y-%m', 'now', 'localtime')
        """,
        (user_id,),
    )
    row = rows[0] if rows else {}
    income = float(row.get("income_month") or 0)
    expense = float(row.get("expense_month") or 0)
    savings = income - expense
    savings_pct = (savings / income * 100) if income > 0 else 0.0

    balance_rows = run_query(
        """
        SELECT
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE -amount END) AS total_balance
        FROM transactions
        WHERE user_id = ?
        """,
        (user_id,),
    )
    total_balance = float((balance_rows[0].get("total_balance") if balance_rows else 0) or 0)

    rolling_rows = run_query(
        """
        SELECT txn_date, SUM(amount) AS expense
        FROM transactions
        WHERE user_id = ?
          AND txn_type = 'expense'
          AND date(txn_date) >= date('now', '-6 day')
        GROUP BY txn_date
        ORDER BY txn_date
        """,
        (user_id,),
    )
    if rolling_rows:
        rolling_df = pd.DataFrame(rolling_rows)
        rolling_daily_avg = float(rolling_df["expense"].sum()) / 7
    else:
        rolling_daily_avg = 0.0

    return {
        "total_balance": total_balance,
        "income_month": income,
        "expense_month": expense,
        "savings_pct": savings_pct,
        "net_cashflow_month": savings,
        "rolling_7d_expense_avg": rolling_daily_avg,
    }


def get_weekly_summary(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT
            strftime('%Y-W%W', txn_date) AS week,
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN txn_type = 'expense' THEN amount ELSE 0 END) AS expense,
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE -amount END) AS net
        FROM transactions
        WHERE user_id = ?
        GROUP BY strftime('%Y-W%W', txn_date)
        ORDER BY week DESC
        LIMIT 12
        """,
        (user_id,),
    )
    return pd.DataFrame(rows)


def get_monthly_summary(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT
            strftime('%Y-%m', txn_date) AS month,
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN txn_type = 'expense' THEN amount ELSE 0 END) AS expense,
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE -amount END) AS net
        FROM transactions
        WHERE user_id = ?
        GROUP BY strftime('%Y-%m', txn_date)
        ORDER BY month DESC
        LIMIT 12
        """,
        (user_id,),
    )
    return pd.DataFrame(rows)


def get_category_breakdown_current_month(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
          AND txn_type = 'expense'
          AND strftime('%Y-%m', txn_date) = strftime('%Y-%m', 'now', 'localtime')
        GROUP BY category
        ORDER BY total DESC
        """,
        (user_id,),
    )
    return pd.DataFrame(rows)


def get_income_expense_trend(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT
            txn_date,
            SUM(CASE WHEN txn_type = 'income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN txn_type = 'expense' THEN amount ELSE 0 END) AS expense
        FROM transactions
        WHERE user_id = ?
          AND date(txn_date) >= date('now', '-90 day')
        GROUP BY txn_date
        ORDER BY txn_date
        """,
        (user_id,),
    )
    df = pd.DataFrame(rows)
    if not df.empty:
        df["txn_date"] = pd.to_datetime(df["txn_date"])
    return df


def upsert_budget_limit(user_id: int, category: str, monthly_limit: float) -> None:
    run_command(
        """
        INSERT INTO category_budgets (user_id, category, monthly_limit)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, category)
        DO UPDATE SET
            monthly_limit = excluded.monthly_limit,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_id, category, monthly_limit),
    )


def get_budget_limits(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT category, monthly_limit, updated_at
        FROM category_budgets
        WHERE user_id = ?
        ORDER BY category
        """,
        (user_id,),
    )
    return pd.DataFrame(rows)


def get_budget_alerts(user_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT
            b.category,
            b.monthly_limit,
            COALESCE(SUM(t.amount), 0) AS spent,
            CASE
                WHEN b.monthly_limit = 0 THEN 0
                ELSE (COALESCE(SUM(t.amount), 0) / b.monthly_limit) * 100
            END AS usage_pct
        FROM category_budgets b
        LEFT JOIN transactions t
            ON t.user_id = b.user_id
           AND t.category = b.category
           AND t.txn_type = 'expense'
           AND strftime('%Y-%m', t.txn_date) = strftime('%Y-%m', 'now', 'localtime')
        WHERE b.user_id = ?
        GROUP BY b.category, b.monthly_limit
        ORDER BY usage_pct DESC
        """,
        (user_id,),
    )
    return pd.DataFrame(rows)


def set_emergency_fund_target(user_id: int, target_amount: float) -> None:
    run_command(
        """
        INSERT INTO user_settings (user_id, setting_key, setting_value)
        VALUES (?, 'emergency_fund_target', ?)
        ON CONFLICT(user_id, setting_key)
        DO UPDATE SET
            setting_value = excluded.setting_value,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_id, str(target_amount)),
    )


def get_emergency_fund_target(user_id: int) -> float:
    rows = run_query(
        """
        SELECT setting_value
        FROM user_settings
        WHERE user_id = ? AND setting_key = 'emergency_fund_target'
        LIMIT 1
        """,
        (user_id,),
    )
    if not rows:
        return 0.0
    try:
        return float(rows[0]["setting_value"])
    except (TypeError, ValueError):
        return 0.0
