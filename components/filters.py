import math
import streamlit as st
import pandas as pd

from utils.filtering import apply_filters


def render_filters(df: pd.DataFrame):
    """
    Menampilkan filter dashboard pada sidebar.

    Returns:
        filtered_df: Data dengan seluruh filter.
        comparison_df: Data dengan seluruh filter kecuali tahun.
        filter_state: Dictionary berisi pilihan filter pengguna.
    """

    st.sidebar.header("Filter Analisis")
    st.sidebar.caption(
        "Atur periode dan kategori data untuk mengubah hasil analisis."
    )

    # 1. Tahun
    years = sorted(
        df["year"].dropna().astype(int).unique().tolist()
    )

    selected_years = st.sidebar.multiselect(
        "Tahun",
        options=years,
        default=years,
        help="Pilih satu atau beberapa tahun analisis."
    )

    st.sidebar.divider()

    # 2. Provinsi
    provinces = sorted(
        df["provinsi"].dropna().unique().tolist()
    )

    selected_provinces = st.sidebar.multiselect(
        "Provinsi",
        options=provinces,
        default=[],
        help="Kosongkan untuk mencakup seluruh provinsi."
    )

    # 3. Kota
    cities = sorted(
        df["kota"].dropna().unique().tolist()
    )

    selected_cities = st.sidebar.multiselect(
        "Kota",
        options=cities,
        default=[],
        help="Kosongkan untuk mencakup seluruh kota."
    )

    st.sidebar.divider()

    # 4. Kategori cabang
    branch_categories = sorted(
        df["branch_category"].dropna().unique().tolist()
    )

    selected_branch_categories = st.sidebar.multiselect(
        "Kategori Cabang",
        options=branch_categories,
        default=[]
    )

    # 5. Kategori produk
    product_categories = sorted(
        df["product_category"].dropna().unique().tolist()
    )

    selected_product_categories = st.sidebar.multiselect(
        "Kategori Produk",
        options=product_categories,
        default=[]
    )

    st.sidebar.divider()

    # 6. Rentang diskon
    discount_values = pd.to_numeric(
        df["discount_percentage"],
        errors="coerce"
    ).dropna()

    discount_max = (
        math.ceil(discount_values.max() * 100)
        if not discount_values.empty
        else 15
    )

    discount_range_percent = st.sidebar.slider(
        "Rentang Diskon",
        min_value=0,
        max_value=max(discount_max, 1),
        value=(0, max(discount_max, 1)),
        step=1,
        format="%d%%",
        help="Pilih rentang persentase diskon transaksi."
    )

    # Konversi persen menjadi proporsi untuk menyesuaikan
    # format nilai di dataset, misalnya 15% menjadi 0.15.
    discount_range = (
        discount_range_percent[0] / 100,
        discount_range_percent[1] / 100
    )

    # Terapkan seluruh filter
    filtered_df, comparison_df = apply_filters(
        df,
        selected_years=selected_years,
        selected_provinces=selected_provinces,
        selected_cities=selected_cities,
        selected_branch_categories=selected_branch_categories,
        selected_product_categories=selected_product_categories,
        discount_range=discount_range
    )

    filter_state = {
        "selected_years": selected_years,
        "selected_provinces": selected_provinces,
        "selected_cities": selected_cities,
        "selected_branch_categories": selected_branch_categories,
        "selected_product_categories": selected_product_categories,
        "discount_range": discount_range,
    }

    return filtered_df, comparison_df, filter_state