
import pandas as pd


def apply_filters(
    df: pd.DataFrame,
    selected_years=None,
    selected_provinces=None,
    selected_cities=None,
    selected_branch_categories=None,
    selected_product_categories=None,
    discount_range=None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Menerapkan filter dashboard.

    Returns:
        filtered_df:
            Data dengan seluruh filter, termasuk tahun.

        comparison_df:
            Data dengan seluruh filter kecuali tahun.
            Digunakan untuk perhitungan YoY.

    Ketentuan:
        - None atau list kosong berarti tidak membatasi filter.
        - Filter non-tahun berlaku pada kedua DataFrame.
        - Filter tahun hanya berlaku pada filtered_df.
        - discount_range menggunakan batas minimum dan maksimum.
    """

    filtered_base = df.copy()

    # Validasi kolom yang diperlukan
    required_columns = [
        "year",
        "provinsi",
        "kota",
        "branch_category",
        "product_category",
        "discount_percentage",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom filter tidak ditemukan: {missing_columns}"
        )

    # Filter provinsi
    if selected_provinces:
        filtered_base = filtered_base[
            filtered_base["provinsi"].isin(selected_provinces)
        ]

    # Filter kota
    if selected_cities:
        filtered_base = filtered_base[
            filtered_base["kota"].isin(selected_cities)
        ]

    # Filter kategori cabang
    if selected_branch_categories:
        filtered_base = filtered_base[
            filtered_base["branch_category"].isin(
                selected_branch_categories
            )
        ]

    # Filter kategori produk
    if selected_product_categories:
        filtered_base = filtered_base[
            filtered_base["product_category"].isin(
                selected_product_categories
            )
        ]

    # Filter rentang diskon
    if discount_range is not None:
        if len(discount_range) != 2:
            raise ValueError(
                "discount_range harus berisi dua nilai."
            )

        min_discount, max_discount = discount_range

        if min_discount > max_discount:
            raise ValueError(
                "Batas minimum diskon tidak boleh "
                "lebih besar dari batas maksimum."
            )

        discount_values = pd.to_numeric(
            filtered_base["discount_percentage"],
            errors="coerce"
        )

        filtered_base = filtered_base[
            discount_values.between(
                min_discount,
                max_discount,
                inclusive="both"
            )
        ]

    # Dataset pembanding: seluruh filter non-tahun
    comparison_df = filtered_base.copy()

    # Dataset utama: seluruh filter termasuk tahun
    filtered_df = filtered_base.copy()

    if selected_years:
        filtered_df = filtered_df[
            filtered_df["year"].isin(selected_years)
        ]

    return (
        filtered_df.reset_index(drop=True),
        comparison_df.reset_index(drop=True),
    )
