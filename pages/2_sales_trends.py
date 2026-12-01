import streamlit as st
import plotly.express as px
import pandas as pd

from utils.data_loader import load_sales_data
from utils.aggregations import aggregate_by_period
from utils.comparisons import calculate_yoy
from utils.formatters import (
    format_compact_currency,
    format_number,
    format_yoy,
)
from components.filters import render_filters


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Sales Trends | Kimia Farma BI",
    page_icon="📈",
    layout="wide",
)


# =========================================================
# 2. LOAD DATA
# =========================================================

df = load_sales_data()


# =========================================================
# 3. PAGE HEADER
# =========================================================

st.title("Sales Trends")

st.markdown(
    """
    **Sales Performance Analysis**

    Analisis perkembangan penjualan bersih dan jumlah transaksi
    Kimia Farma berdasarkan periode 2020–2023.
    """
)

st.divider()


# =========================================================
# 4. SIDEBAR FILTERS
# =========================================================

filtered_df, comparison_df, filter_state = render_filters(df)


# =========================================================
# 5. EMPTY DATA HANDLING
# =========================================================

if filtered_df.empty:

    st.warning(
        "Tidak ada data untuk kombinasi filter yang dipilih. "
        "Silakan sesuaikan filter pada sidebar."
    )

else:

    # =====================================================
    # 6. ANNUAL SALES PERFORMANCE
    # =====================================================

    st.subheader("Annual Sales Performance")

    st.caption(
        "Perbandingan total nett sales antar tahun "
        "berdasarkan filter yang aktif."
    )

    annual_sales = aggregate_by_period(
        filtered_df,
        period_column="year",
    )

    if not annual_sales.empty:

        annual_sales["year_label"] = (
            annual_sales["year"].astype(str)
        )

        annual_sales["sales_label"] = (
            annual_sales["nett_sales"]
            .apply(format_compact_currency)
        )

        fig_annual = px.bar(
            annual_sales,
            x="year_label",
            y="nett_sales",
            text="sales_label",
            labels={
                "year_label": "Tahun",
                "nett_sales": "Nett Sales",
            },
        )

        fig_annual.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Tahun %{x}</b><br>"
                "Nett Sales: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_annual.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis_title="Tahun",
            yaxis_title="Nett Sales (Rp)",
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_annual,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 7. MONTHLY NETT SALES TREND
    # =====================================================

    st.subheader("Monthly Nett Sales Trend")

    st.caption(
        "Perkembangan penjualan bersih setiap bulan "
        "selama periode yang dipilih."
    )

    monthly_sales = aggregate_by_period(
        filtered_df,
        period_column="year_month",
    )

    if not monthly_sales.empty:

        monthly_sales["month_date"] = pd.to_datetime(
            monthly_sales["year_month"] + "-01",
            format="%Y-%m-%d",
        )

        fig_monthly_sales = px.line(
            monthly_sales,
            x="month_date",
            y="nett_sales",
            markers=True,
            labels={
                "month_date": "Periode",
                "nett_sales": "Nett Sales",
            },
        )

        fig_monthly_sales.update_traces(
            line=dict(width=2.5),
            marker=dict(size=6),
            hovertemplate=(
                "<b>%{x|%B %Y}</b><br>"
                "Nett Sales: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_monthly_sales.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Bulan",
            yaxis_title="Nett Sales (Rp)",
            xaxis=dict(
                tickformat="%b\n%Y",
                dtick="M3",
            ),
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            hovermode="x unified",
        )

        st.plotly_chart(
            fig_monthly_sales,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 8. MONTHLY TRANSACTION TREND
    # =====================================================

    st.subheader("Monthly Transaction Trend")

    st.caption(
        "Perkembangan jumlah transaksi unik setiap bulan. "
        "Grafik ini membantu melihat apakah perubahan penjualan "
        "diikuti oleh perubahan aktivitas transaksi."
    )

    if not monthly_sales.empty:

        fig_transactions = px.bar(
            monthly_sales,
            x="month_date",
            y="total_transactions",
            labels={
                "month_date": "Periode",
                "total_transactions": "Total Transaksi",
            },
        )

        fig_transactions.update_traces(
            hovertemplate=(
                "<b>%{x|%B %Y}</b><br>"
                "Total Transaksi: %{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_transactions.update_layout(
            height=380,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Bulan",
            yaxis_title="Jumlah Transaksi",
            xaxis=dict(
                tickformat="%b\n%Y",
                dtick="M3",
            ),
            yaxis=dict(
                tickformat=",",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_transactions,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 9. SALES TREND INSIGHTS
    # =====================================================

    st.subheader("Sales Trend Insights")

    if not monthly_sales.empty:

        highest_month = monthly_sales.loc[
            monthly_sales["nett_sales"].idxmax()
        ]

        lowest_month = monthly_sales.loc[
            monthly_sales["nett_sales"].idxmin()
        ]

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                label="Highest Monthly Sales",
                value=format_compact_currency(
                    highest_month["nett_sales"]
                ),
                help=(
                    "Bulan dengan nett sales tertinggi "
                    "dalam data yang terfilter."
                ),
            )

            st.caption(
                f"Periode: {highest_month['year_month']}"
            )

        with col2:
            st.metric(
                label="Lowest Monthly Sales",
                value=format_compact_currency(
                    lowest_month["nett_sales"]
                ),
                help=(
                    "Bulan dengan nett sales terendah "
                    "dalam data yang terfilter."
                ),
            )

            st.caption(
                f"Periode: {lowest_month['year_month']}"
            )

    # YoY comparison
    yoy_result = calculate_yoy(
        current_df=filtered_df,
        comparison_df=comparison_df,
    )

    if yoy_result.get("available", False):

        sales_yoy = yoy_result["metrics"]["nett_sales"][
            "percentage_change"
        ]

        if sales_yoy is not None:

            yoy_label = format_yoy(sales_yoy)

            if sales_yoy > 0:
                yoy_label = f"+{yoy_label}"

            st.metric(
                label=(
                    f"Nett Sales YoY "
                    f"({yoy_result['current_year']} vs "
                    f"{yoy_result['previous_year']})"
                ),
                value=yoy_label,
                delta_color="normal",
            )

        else:
            st.info(
                "Persentase perubahan YoY tidak dapat dihitung "
                "karena nilai penjualan periode pembanding adalah nol."
            )

    else:

        st.info(
            "Perbandingan YoY tidak tersedia: "
            + yoy_result.get("reason", "Data pembanding tidak tersedia.")
        )


# =========================================================
# 10. FOOTER
# =========================================================

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Sales Trends Analysis 2020–2023"
)