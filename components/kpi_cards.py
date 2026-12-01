import streamlit as st
import pandas as pd

from utils.calculations import calculate_kpis
from utils.comparisons import calculate_yoy
from utils.formatters import (
    format_currency,
    format_compact_currency,
    format_number,
    format_percentage,
    format_yoy,
    format_rating,
)


def _get_yoy_delta(yoy_result: dict, metric_name: str):
    """
    Mengambil persentase perubahan YoY untuk suatu metrik.
    Mengembalikan None jika perbandingan tidak tersedia.
    """

    if not yoy_result.get("available", False):
        return None

    metric_result = yoy_result["metrics"].get(metric_name)

    if metric_result is None:
        return None

    percentage_change = metric_result.get("percentage_change")

    if percentage_change is None:
        return None

    formatted = format_yoy(percentage_change)

    if percentage_change > 0:
        formatted = f"+{formatted}"

    return f"{formatted} YoY"


def render_kpi_cards(
    filtered_df: pd.DataFrame,
    comparison_df: pd.DataFrame,
):
    """
    Menampilkan KPI cards berdasarkan data yang sudah difilter.
    """

    st.subheader("Business Performance Overview")

    # Jika tidak ada data setelah filter
    if filtered_df.empty:
        st.warning(
            "Tidak ada data untuk kombinasi filter yang dipilih. "
            "KPI tidak dapat ditampilkan."
        )
        return

    # Hitung KPI dan YoY
    kpis = calculate_kpis(filtered_df)

    yoy_result = calculate_yoy(
        current_df=filtered_df,
        comparison_df=comparison_df,
    )

    # Ambil perubahan YoY untuk metrik yang didukung
    sales_delta = _get_yoy_delta(
        yoy_result, "nett_sales"
    )

    transaction_delta = _get_yoy_delta(
        yoy_result, "transaction_id"
    )

    profit_delta = _get_yoy_delta(
        yoy_result, "estimated_gross_profit"
    )

    # Informasi bantuan untuk metrik
    sales_help = "Total penjualan bersih berdasarkan filter aktif."
    transaction_help = "Jumlah transaksi unik berdasarkan filter aktif."
    atv_help = (
        "Average Transaction Value: nett sales dibagi jumlah "
        "transaksi unik."
    )
    profit_help = (
        "Estimasi laba kotor berdasarkan gross profit percentage "
        "yang tersedia pada dataset."
    )
    margin_help = (
        "Estimated gross profit dibagi nett sales. "
        "Bukan margin laba aktual perusahaan."
    )
    transaction_rating_help = (
        "Rata-rata rating transaksi pada data yang terfilter."
    )
    branch_rating_help = (
        "Rata-rata rating unik per cabang yang muncul dalam "
        "transaksi terfilter."
    )

    # Baris pertama: 4 KPI utama
    row_one = st.columns(4)

    with row_one[0]:
        st.metric(
            label="Nett Sales",
            value=format_compact_currency(kpis["nett_sales"]),
            delta=sales_delta,
            delta_color="normal",
            help=sales_help,
        )

    with row_one[1]:
        st.metric(
            label="Total Transactions",
            value=format_number(kpis["total_transactions"]),
            delta=transaction_delta,
            delta_color="normal",
            help=transaction_help,
        )

    with row_one[2]:
        st.metric(
            label="Average Transaction Value",
            value=format_currency(
                kpis["average_transaction_value"]
            ),
            help=atv_help,
        )

    with row_one[3]:
        st.metric(
            label="Estimated Gross Profit",
            value=format_compact_currency(
                kpis["estimated_gross_profit"]
            ),
            delta=profit_delta,
            delta_color="normal",
            help=profit_help,
        )

    # Baris kedua: 3 KPI pendukung
    row_two = st.columns(3)

    with row_two[0]:
        st.metric(
            label="Estimated Gross Profit Margin",
            value=format_percentage(
                kpis["estimated_gross_profit_margin"]
            ),
            help=margin_help,
        )

    with row_two[1]:
        st.metric(
            label="Average Transaction Rating",
            value=format_rating(
                kpis["average_transaction_rating"]
            ),
            help=transaction_rating_help,
        )

    with row_two[2]:
        st.metric(
            label="Average Branch Rating",
            value=format_rating(
                kpis["average_branch_rating"]
            ),
            help=branch_rating_help,
        )

    # Informasi status periode perbandingan
    if yoy_result.get("available", False):
        st.caption(
            f"Perubahan YoY membandingkan tahun "
            f"{yoy_result['current_year']} dengan "
            f"{yoy_result['previous_year']}."
        )
    else:
        st.caption(
            f"Perbandingan YoY tidak tersedia: "
            f"{yoy_result.get('reason', 'Data pembanding tidak tersedia.')}"
        )

    # Operational Coverage
    st.divider()

    st.subheader("Operational Coverage")

    st.metric(
        label="Cabang Unik Tercatat",
        value=format_number(kpis["branch_coverage"]),
        help=(
            "Jumlah branch_id unik yang muncul dalam "
            "transaksi berdasarkan filter aktif."
        ),
    )