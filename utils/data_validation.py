
import pandas as pd
import numpy as np

from config import EXPECTED_COLUMNS


def validate_dataset(df: pd.DataFrame) -> dict:
    """Memeriksa kelengkapan struktur dataset."""

    missing_columns = [
        col for col in EXPECTED_COLUMNS
        if col not in df.columns
    ]

    unexpected_columns = [
        col for col in df.columns
        if col not in EXPECTED_COLUMNS
    ]

    result = {
        "is_valid": len(missing_columns) == 0,
        "row_count": len(df),
        "column_count": len(df.columns),
        "missing_columns": missing_columns,
        "unexpected_columns": unexpected_columns,
        "duplicate_transaction_ids": (
            int(df["transaction_id"].duplicated().sum())
            if "transaction_id" in df.columns
            else None
        ),
    }

    return result


def build_quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    """Memeriksa validitas nilai dan konsistensi antar kolom."""

    checks = []

    def add_check(name, invalid_count, description):
        checks.append({
            "Check": name,
            "Invalid Records": int(invalid_count),
            "Description": description,
            "Status": (
                "Passed" if invalid_count == 0 else "Needs Review"
            )
        })

    # ==========================================
    # A. BASIC DATA QUALITY
    # ==========================================

    add_check(
        "Missing Values",
        df.isna().sum().sum(),
        "Jumlah seluruh nilai kosong pada dataset."
    )

    add_check(
        "Duplicate Transaction ID",
        df["transaction_id"].duplicated().sum(),
        "Transaction ID seharusnya unik."
    )

    # ==========================================
    # B. VALUE RANGE VALIDATION
    # ==========================================

    add_check(
        "Invalid Price",
        (df["price"] <= 0).sum(),
        "Harga produk harus lebih besar dari nol."
    )

    add_check(
        "Invalid Discount",
        (
            (df["discount_percentage"] < 0) |
            (df["discount_percentage"] > 1)
        ).sum(),
        "Diskon harus berada pada rentang 0 sampai 1."
    )

    add_check(
        "Invalid Transaction Rating",
        (
            (df["rating"] < 0) |
            (df["rating"] > 5)
        ).sum(),
        "Rating transaksi harus berada pada rentang 0 sampai 5."
    )

    add_check(
        "Invalid Branch Rating",
        (
            (df["rating_branch"] < 0) |
            (df["rating_branch"] > 5)
        ).sum(),
        "Rating cabang harus berada pada rentang 0 sampai 5."
    )

    add_check(
        "Invalid Gross Profit Percentage",
        (
            (df["gross_profit_percentage"] < 0) |
            (df["gross_profit_percentage"] > 1)
        ).sum(),
        "Persentase margin harus berada pada rentang 0 sampai 1."
    )

    add_check(
        "Negative Nett Sales",
        (df["nett_sales"] < 0).sum(),
        "Nett sales tidak boleh bernilai negatif."
    )

    add_check(
        "Negative Estimated Gross Profit",
        (df["estimated_gross_profit"] < 0).sum(),
        "Estimasi laba kotor tidak boleh negatif."
    )

    # ==========================================
    # C. CALCULATION CONSISTENCY
    # ==========================================

    expected_nett_sales = (
        df["price"] * (1 - df["discount_percentage"])
    )

    nett_sales_match = np.isclose(
        df["nett_sales"],
        expected_nett_sales,
        rtol=1e-9,
        atol=0.01
    )

    add_check(
        "Nett Sales Calculation",
        (~nett_sales_match).sum(),
        "Membandingkan nett_sales dengan harga setelah diskon."
    )

    expected_gross_profit = (
        df["nett_sales"] * df["gross_profit_percentage"]
    )

    gross_profit_match = np.isclose(
        df["estimated_gross_profit"],
        expected_gross_profit,
        rtol=1e-9,
        atol=0.01
    )

    add_check(
        "Estimated Gross Profit Calculation",
        (~gross_profit_match).sum(),
        "Membandingkan estimasi laba kotor dengan nett sales × margin."
    )

    # ==========================================
    # D. DATE CONSISTENCY
    # ==========================================

    add_check(
        "Year Consistency",
        (df["year"] != df["date"].dt.year).sum(),
        "Tahun harus sesuai dengan tanggal transaksi."
    )

    add_check(
        "Month Consistency",
        (df["month"] != df["date"].dt.month).sum(),
        "Bulan harus sesuai dengan tanggal transaksi."
    )

    expected_year_month = df["date"].dt.strftime("%Y-%m")

    add_check(
        "Year-Month Consistency",
        (df["year_month"] != expected_year_month).sum(),
        "year_month harus sesuai dengan tanggal transaksi."
    )

    # ==========================================
    # E. DIMENSION CONSISTENCY
    # ==========================================

    branch_columns = [
        "branch_name",
        "kota",
        "provinsi",
        "branch_category",
        "rating_branch"
    ]

    inconsistent_branches = 0

    for column in branch_columns:
        inconsistent_branches += (
            df.groupby("branch_id")[column]
            .nunique(dropna=False)
            .gt(1)
            .sum()
        )

    add_check(
        "Branch Dimension Consistency",
        inconsistent_branches,
        "Jumlah kombinasi ID cabang dan atributnya yang tidak konsisten."
    )

    product_columns = [
        "product_name",
        "product_category"
    ]

    inconsistent_products = 0

    for column in product_columns:
        inconsistent_products += (
            df.groupby("product_id")[column]
            .nunique(dropna=False)
            .gt(1)
            .sum()
        )

    add_check(
        "Product Dimension Consistency",
        inconsistent_products,
        "Jumlah kombinasi ID produk dan atributnya yang tidak konsisten."
    )

    return pd.DataFrame(checks)
