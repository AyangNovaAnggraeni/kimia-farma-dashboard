
import pandas as pd


def calculate_kpis(df: pd.DataFrame) -> dict:
    """
    Menghitung KPI utama berdasarkan dataset transaksi
    yang sudah diterapkan filter.
    """

    if df.empty:
        return {
            "nett_sales": 0,
            "total_transactions": 0,
            "average_transaction_value": 0,
            "estimated_gross_profit": 0,
            "estimated_gross_profit_margin": 0,
            "average_transaction_rating": None,
            "average_branch_rating": None,
            "branch_coverage": 0,
        }

    # 1. Total transactions
    total_transactions = df["transaction_id"].nunique()

    # 2. Nett sales
    nett_sales = df["nett_sales"].sum()

    # 3. Average Transaction Value
    average_transaction_value = (
        nett_sales / total_transactions
        if total_transactions > 0
        else 0
    )

    # 4. Estimated Gross Profit
    estimated_gross_profit = (
        df["estimated_gross_profit"].sum()
    )

    # 5. Estimated Gross Profit Margin
    estimated_gross_profit_margin = (
        estimated_gross_profit / nett_sales
        if nett_sales > 0
        else 0
    )

    # 6. Average Transaction Rating
    average_transaction_rating = df["rating"].mean()

    # 7. Average Branch Rating
    # Satu rating untuk setiap cabang yang muncul
    # dalam data transaksi terfilter.
    unique_branches = df[
        ["branch_id", "rating_branch"]
    ].drop_duplicates(subset="branch_id")

    average_branch_rating = (
        unique_branches["rating_branch"].mean()
    )

    # 8. Branch Coverage
    branch_coverage = df["branch_id"].nunique()

    return {
        "nett_sales": nett_sales,
        "total_transactions": total_transactions,
        "average_transaction_value": average_transaction_value,
        "estimated_gross_profit": estimated_gross_profit,
        "estimated_gross_profit_margin": estimated_gross_profit_margin,
        "average_transaction_rating": average_transaction_rating,
        "average_branch_rating": average_branch_rating,
        "branch_coverage": branch_coverage,
    }
