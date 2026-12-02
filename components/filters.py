import math
import streamlit as st
import pandas as pd

from utils.filtering import apply_filters


def _reset_filters(defaults):
    """Mengembalikan pilihan filter ke cakupan awal."""
    for key, value in defaults.items():
        st.session_state[key] = value


def render_filters(df: pd.DataFrame):
    """
    Menampilkan filter dashboard pada sidebar.

    Returns:
        filtered_df: Data dengan seluruh filter.
        comparison_df: Data dengan seluruh filter kecuali tahun.
        filter_state: Dictionary berisi pilihan filter pengguna.
    """

    st.sidebar.header("Filter Analisis")
    st.sidebar.caption("Atur periode dan kategori data untuk mengubah hasil analisis.")

    # 1. Tahun
    years = sorted(df["year"].dropna().astype(int).unique().tolist())

    discount_values = pd.to_numeric(df["discount_percentage"], errors="coerce").dropna()

    discount_max = math.ceil(discount_values.max() * 100) if not discount_values.empty else 15

    reset_defaults = {
        "filter_years": years,
        "filter_provinces": [],
        "filter_cities": [],
        "filter_branch_categories": [],
        "filter_product_categories": [],
        "filter_discount": (0, max(discount_max, 1)),
    }
    st.sidebar.button(
        "Reset Filter",
        on_click=_reset_filters,
        args=(reset_defaults,),
        key="reset_analysis_filters",
        width="stretch",
        help="Tampilkan seluruh tahun, wilayah, kategori, dan rentang diskon.",
    )

    selected_years = st.sidebar.multiselect(
        "Tahun",
        key="filter_years",
        options=years,
        default=years,
        help="Pilih satu atau beberapa tahun analisis.",
    )

    st.sidebar.divider()

    # 2. Provinsi
    provinces = sorted(df["provinsi"].dropna().unique().tolist())

    selected_provinces = st.sidebar.multiselect(
        "Provinsi",
        key="filter_provinces",
        options=provinces,
        default=[],
        help="Kosongkan untuk mencakup seluruh provinsi.",
    )

    # 3. Kota
    city_values = df["kota"]
    if selected_provinces:
        city_values = city_values[df["provinsi"].isin(selected_provinces)]

    cities = sorted(city_values.dropna().unique().tolist())

    # Hapus pilihan kota yang tidak termasuk dalam provinsi terpilih.
    previous_cities = st.session_state.get("filter_cities", [])
    valid_cities = [city for city in previous_cities if city in cities]
    if valid_cities != previous_cities:
        st.session_state["filter_cities"] = valid_cities

    selected_cities = st.sidebar.multiselect(
        "Kota",
        options=cities,
        key="filter_cities",
        help=(
            "Pilihan kota mengikuti provinsi yang dipilih. "
            "Kosongkan untuk mencakup seluruh kota pada wilayah tersebut."
        ),
    )

    st.sidebar.divider()

    # 4. Kategori cabang
    branch_categories = sorted(df["branch_category"].dropna().unique().tolist())

    selected_branch_categories = st.sidebar.multiselect(
        "Kategori Cabang", key="filter_branch_categories", options=branch_categories, default=[]
    )

    # 5. Kategori produk
    product_categories = sorted(df["product_category"].dropna().unique().tolist())

    selected_product_categories = st.sidebar.multiselect(
        "Kategori Produk",
        key="filter_product_categories",
        options=product_categories,
        default=[],
    )

    st.sidebar.divider()

    # 6. Rentang diskon
    discount_range_percent = st.sidebar.slider(
        "Rentang Diskon",
        key="filter_discount",
        min_value=0,
        max_value=max(discount_max, 1),
        value=(0, max(discount_max, 1)),
        step=1,
        format="%d%%",
        help="Pilih rentang persentase diskon transaksi.",
    )

    # Konversi persen menjadi proporsi untuk menyesuaikan
    # format nilai di dataset, misalnya 15% menjadi 0.15.
    discount_range = (discount_range_percent[0] / 100, discount_range_percent[1] / 100)

    # Terapkan seluruh filter
    filtered_df, comparison_df = apply_filters(
        df,
        selected_years=selected_years,
        selected_provinces=selected_provinces,
        selected_cities=selected_cities,
        selected_branch_categories=selected_branch_categories,
        selected_product_categories=selected_product_categories,
        discount_range=discount_range,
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



