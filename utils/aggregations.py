
import pandas as pd


# ==========================================
# 1. REUSABLE AGGREGATION HELPER
# ==========================================

def _aggregate_metrics(
    df: pd.DataFrame,
    group_column: str
) -> pd.DataFrame:
    """
    Menghitung metrik bisnis berdasarkan satu dimensi.
    """

    if group_column not in df.columns:
        raise ValueError(
            f"Kolom '{group_column}' tidak ditemukan."
        )

    if df.empty:
        return pd.DataFrame()

    result = (
        df.groupby(group_column, dropna=False)
        .agg(
            nett_sales=("nett_sales", "sum"),
            estimated_gross_profit=(
                "estimated_gross_profit", "sum"
            ),
            total_transactions=(
                "transaction_id", "nunique"
            ),
            average_transaction_rating=("rating", "mean"),
            branch_coverage=("branch_id", "nunique"),
        )
        .reset_index()
    )

    # Average Transaction Value
    result["average_transaction_value"] = (
        result["nett_sales"] /
        result["total_transactions"]
    )

    # Estimated Gross Profit Margin
    result["estimated_gross_profit_margin"] = (
        result["estimated_gross_profit"] /
        result["nett_sales"]
    ).where(result["nett_sales"] != 0, 0)

    return result


# ==========================================
# 2. PERIOD AGGREGATION
# ==========================================

def aggregate_by_period(
    df: pd.DataFrame,
    period_column: str = "year_month"
) -> pd.DataFrame:
    """
    Mengagregasi data berdasarkan tahun atau bulan.
    """

    allowed_columns = ["year", "year_month"]

    if period_column not in allowed_columns:
        raise ValueError(
            "period_column hanya boleh 'year' atau 'year_month'."
        )

    result = _aggregate_metrics(df, period_column)

    if not result.empty:
        result = result.sort_values(
            period_column
        ).reset_index(drop=True)

    return result


# ==========================================
# 3. DIMENSION AGGREGATION
# ==========================================

def aggregate_by_dimension(
    df: pd.DataFrame,
    dimension: str
) -> pd.DataFrame:
    """
    Mengagregasi performa berdasarkan dimensi bisnis.
    Contoh: provinsi, kota, branch_category,
    product_category.
    """

    allowed_dimensions = [
        "provinsi",
        "kota",
        "branch_category",
        "product_category",
    ]

    if dimension not in allowed_dimensions:
        raise ValueError(
            f"Dimensi '{dimension}' tidak didukung."
        )

    result = _aggregate_metrics(df, dimension)

    if not result.empty:
        result = result.sort_values(
            "nett_sales",
            ascending=False
        ).reset_index(drop=True)

    return result


# ==========================================
# 4. BRANCH PERFORMANCE
# ==========================================

def aggregate_branch_performance(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Menghitung performa masing-masing cabang.
    """

    result = _aggregate_metrics(df, "branch_id")

    if result.empty:
        return result

    # Mengambil atribut cabang yang sudah tervalidasi
    branch_info = (
        df[
            [
                "branch_id",
                "branch_name",
                "kota",
                "provinsi",
                "branch_category",
                "rating_branch",
            ]
        ]
        .drop_duplicates(subset="branch_id")
    )

    result = result.merge(
        branch_info,
        on="branch_id",
        how="left",
        validate="one_to_one"
    )

    result = result.sort_values(
        "nett_sales",
        ascending=False
    ).reset_index(drop=True)

    return result


# ==========================================
# 5. PRODUCT PERFORMANCE
# ==========================================

def aggregate_product_performance(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Menghitung performa masing-masing produk.
    """

    result = _aggregate_metrics(df, "product_id")

    if result.empty:
        return result

    # Mengambil atribut produk yang sudah tervalidasi
    product_info = (
        df[
            [
                "product_id",
                "product_name",
                "product_category",
                "price",
            ]
        ]
        .drop_duplicates(subset="product_id")
    )

    result = result.merge(
        product_info,
        on="product_id",
        how="left",
        validate="one_to_one"
    )

    result = result.sort_values(
        "nett_sales",
        ascending=False
    ).reset_index(drop=True)

    return result
