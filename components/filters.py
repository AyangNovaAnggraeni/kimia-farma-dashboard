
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

    Cascading filter:
        - Kota mengikuti Provinsi yang dipilih.
        - Jika Provinsi berubah, pilihan Kota yang tidak
          relevan akan otomatis dihapus.
        - Jika tidak ada Provinsi dipilih, semua Kota tersedia.
    """

    st.sidebar.header("Filter Analisis")
    st.sidebar.caption(
        "Atur periode dan kategori data untuk mengubah hasil analisis."
    )

    # =====================================================
    # 1. TAHUN
    # =====================================================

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

    # =====================================================
    # 2. PROVINSI
    # =====================================================

    provinces = sorted(
        df["provinsi"].dropna().unique().tolist()
    )

    # Inisialisasi state Provinsi.
    if "filter_provinces" not in st.session_state:
        st.session_state["filter_provinces"] = []

    # Memastikan pilihan Provinsi masih valid.
    st.session_state["filter_provinces"] = [
        province
        for province in st.session_state["filter_provinces"]
        if province in provinces
    ]

    selected_provinces = st.sidebar.multiselect(
        "Provinsi",
        options=provinces,
        key="filter_provinces",
        help="Pilih provinsi untuk membatasi pilihan kota."
    )

    # =====================================================
    # 3. KOTA (CASCADING FILTER)
    # =====================================================

    # Jika Provinsi dipilih, hanya tampilkan kota
    # yang berasal dari Provinsi tersebut.
    if selected_provinces:

        province_filtered_df = df[
            df["provinsi"].isin(selected_provinces)
        ]

    # Jika tidak ada Provinsi dipilih,
    # tampilkan seluruh kota.
    else:

        province_filtered_df = df

    cities = sorted(
        province_filtered_df["kota"]
        .dropna()
        .unique()
        .tolist()
    )

    # Inisialisasi state Kota.
    if "filter_cities" not in st.session_state:
        st.session_state["filter_cities"] = []

    # Menghapus kota yang tidak lagi sesuai
    # dengan Provinsi yang dipilih.
    st.session_state["filter_cities"] = [
        city
        for city in st.session_state["filter_cities"]
        if city in cities
    ]

    selected_cities = st.sidebar.multiselect(
        "Kota",
        options=cities,
        key="filter_cities",
        help=(
            "Pilihan kota menyesuaikan provinsi yang dipilih. "
            "Kosongkan untuk mencakup seluruh kota yang tersedia."
        )
    )

    st.sidebar.divider()

    # =====================================================
    # 4. KATEGORI CABANG
    # =====================================================

    branch_categories = sorted(
        df["branch_category"].dropna().unique().tolist()
    )

    selected_branch_categories = st.sidebar.multiselect(
        "Kategori Cabang",
        options=branch_categories,
        default=[]
    )

    # =====================================================
    # 5. KATEGORI PRODUK
    # =====================================================

    product_categories = sorted(
        df["product_category"].dropna().unique().tolist()
    )

    selected_product_categories = st.sidebar.multiselect(
        "Kategori Produk",
        options=product_categories,
        default=[]
    )

    st.sidebar.divider()

    # =====================================================
    # 6. RENTANG DISKON
    # =====================================================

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

    # Konversi persen menjadi proporsi.
    discount_range = (
        discount_range_percent[0] / 100,
        discount_range_percent[1] / 100
    )

    # =====================================================
    # 7. TERAPKAN SELURUH FILTER
    # =====================================================

    filtered_df, comparison_df = apply_filters(
        df,
        selected_years=selected_years,
        selected_provinces=selected_provinces,
        selected_cities=selected_cities,
        selected_branch_categories=selected_branch_categories,
        selected_product_categories=selected_product_categories,
        discount_range=discount_range
    )

    # =====================================================
    # 8. FILTER STATE
    # =====================================================

    filter_state = {
        "selected_years": selected_years,
        "selected_provinces": selected_provinces,
        "selected_cities": selected_cities,
        "selected_branch_categories": selected_branch_categories,
        "selected_product_categories": selected_product_categories,
        "discount_range": discount_range,
    }

    return filtered_df, comparison_df, filter_state