import streamlit as st
import plotly.express as px

from utils.data_loader import load_sales_data
from utils.aggregations import aggregate_by_period
from utils.formatters import (
    format_currency,
    format_compact_currency,
    format_number,
)
from components.filters import render_filters
from components.kpi_cards import render_kpi_cards


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Executive Summary | Kimia Farma BI",
    page_icon="💊",
    layout="wide",
)


# =========================================================
# 2. LOAD DATA
# =========================================================

df = load_sales_data()


# =========================================================
# 3. PAGE HEADER
# =========================================================

st.title("Kimia Farma Business Intelligence")

st.markdown(
    """
    **Executive Summary**

    Ringkasan kinerja bisnis Kimia Farma berdasarkan data transaksi
    periode 2020–2023. Gunakan filter pada sidebar untuk mengeksplorasi
    kinerja berdasarkan periode, wilayah, kategori cabang, dan produk.
    """
)

st.divider()


# =========================================================
# 4. SIDEBAR FILTERS
# =========================================================

filtered_df, comparison_df, filter_state = render_filters(df)


# =========================================================
# 5. BUSINESS PERFORMANCE OVERVIEW
# =========================================================

render_kpi_cards(
    filtered_df=filtered_df,
    comparison_df=comparison_df,
)


# =========================================================
# 6. ANNUAL NETT SALES TREND
# =========================================================

st.divider()

st.subheader("Annual Nett Sales Trend")

st.caption(
    "Perkembangan total penjualan bersih berdasarkan tahun "
    "yang dipilih pada filter."
)

if filtered_df.empty:

    st.warning(
        "Tidak ada data untuk ditampilkan. "
        "Silakan ubah pilihan filter."
    )

else:

    annual_sales = aggregate_by_period(
        filtered_df,
        period_column="year",
    )

    if annual_sales.empty:

        st.info("Data penjualan tahunan tidak tersedia.")

    else:

        # Mengubah tahun menjadi kategori agar sumbu X
        # menampilkan tahun secara berurutan.
        annual_sales["year"] = (
            annual_sales["year"].astype(str)
        )

        # Label nilai di atas setiap titik grafik.
        sales_labels = [
            format_compact_currency(value)
            for value in annual_sales["nett_sales"]
        ]

        fig = px.line(
            annual_sales,
            x="year",
            y="nett_sales",
            markers=True,
            labels={
                "year": "Tahun",
                "nett_sales": "Nett Sales",
            },
        )

        fig.update_traces(
            text=sales_labels,
            textposition="top center",
            mode="lines+markers+text",
            hovertemplate=(
                "<b>Tahun %{x}</b><br>"
                "Nett Sales: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
            line=dict(width=3),
            marker=dict(size=9),
        )

        fig.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis_title="Tahun",
            yaxis_title="Nett Sales (Rp)",
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            hovermode="x unified",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )


# =========================================================
# 7. ANNUAL PERFORMANCE TABLE
# =========================================================

st.subheader("Annual Performance Summary")

if not filtered_df.empty:

    annual_summary = aggregate_by_period(
        filtered_df,
        period_column="year",
    )

    if not annual_summary.empty:

        display_summary = annual_summary[
            [
                "year",
                "nett_sales",
                "total_transactions",
                "average_transaction_value",
                "estimated_gross_profit",
                "estimated_gross_profit_margin",
            ]
        ].copy()

        display_summary = display_summary.rename(
            columns={
                "year": "Tahun",
                "nett_sales": "Nett Sales",
                "total_transactions": "Total Transaksi",
                "average_transaction_value": "Average Transaction Value",
                "estimated_gross_profit": "Estimated Gross Profit",
                "estimated_gross_profit_margin": "Estimated GP Margin",
            }
        )

        display_summary["Nett Sales"] = (
            display_summary["Nett Sales"]
            .apply(format_currency)
        )

        display_summary["Total Transaksi"] = (
            display_summary["Total Transaksi"]
            .apply(format_number)
        )

        display_summary["Average Transaction Value"] = (
            display_summary["Average Transaction Value"]
            .apply(format_currency)
        )

        display_summary["Estimated Gross Profit"] = (
            display_summary["Estimated Gross Profit"]
            .apply(format_compact_currency)
        )

        display_summary["Estimated GP Margin"] = (
            display_summary["Estimated GP Margin"]
            .apply(lambda value: f"{value * 100:.2f}%".replace(".", ","))
        )

        st.dataframe(
            display_summary,
            hide_index=True,
            use_container_width=True,
        )

else:

    st.info(
        "Ringkasan tahunan tidak tersedia karena data kosong."
    )


# =========================================================
# 8. FOOTER
# =========================================================

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Business Performance Analysis 2020–2023"
)