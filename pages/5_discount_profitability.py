
import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_loader import load_sales_data
from utils.formatters import (
    format_compact_currency,
    format_number,
    format_percentage,
)
from components.filters import render_filters


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Discount & Profitability | Kimia Farma BI",
    page_icon="💰",
    layout="wide",
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = load_sales_data()


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("Discount & Profitability")

st.markdown(
    """
    **Discount and Profitability Analysis**

    Analisis distribusi diskon, kontribusi nett sales,
    dan estimasi laba kotor berdasarkan tingkat diskon
    pada transaksi Kimia Farma.
    """
)

st.divider()


# --------------------------------------------------
# FILTERS
# --------------------------------------------------

filtered_df, comparison_df, filter_state = render_filters(df)


# --------------------------------------------------
# MAIN CONTENT
# --------------------------------------------------

if filtered_df.empty:

    st.warning(
        "Tidak ada data untuk kombinasi filter yang dipilih. "
        "Silakan sesuaikan filter pada sidebar."
    )

else:

    # ==================================================
    # 1. PREPARE DISCOUNT GROUPS
    # ==================================================

    discount_data = filtered_df.copy()

    discount_bins = [
        -0.000001,
        0,
        0.05,
        0.10,
        0.15 + 0.000001,
    ]

    discount_labels = [
        "0%",
        ">0–5%",
        ">5–10%",
        ">10–15%",
    ]

    discount_data["discount_band"] = pd.cut(
        discount_data["discount_percentage"],
        bins=discount_bins,
        labels=discount_labels,
        include_lowest=True,
        right=True,
    )

    discount_summary = (
        discount_data
        .groupby("discount_band", observed=True)
        .agg(
            nett_sales=("nett_sales", "sum"),
            estimated_gross_profit=(
                "estimated_gross_profit",
                "sum",
            ),
            total_transactions=(
                "transaction_id",
                "nunique",
            ),
            average_discount=(
                "discount_percentage",
                "mean",
            ),
        )
        .reset_index()
    )

    discount_summary["estimated_gross_profit_margin"] = (
        discount_summary["estimated_gross_profit"]
        / discount_summary["nett_sales"]
    ).where(
        discount_summary["nett_sales"] != 0,
        0,
    )

    discount_summary["discount_band"] = (
        discount_summary["discount_band"].astype(str)
    )

    if discount_summary.empty:

        st.warning(
            "Tidak ditemukan data diskon yang dapat dianalisis."
        )

    else:

        # ==================================================
        # 2. DISCOUNT DISTRIBUTION
        # ==================================================

        st.subheader("Discount Distribution")

        st.caption(
            "Jumlah transaksi berdasarkan kelompok persentase diskon."
        )

        fig_distribution = px.bar(
            discount_summary,
            x="discount_band",
            y="total_transactions",
            text=discount_summary["total_transactions"].apply(
                format_number
            ),
            labels={
                "discount_band": "Discount Level",
                "total_transactions": "Total Transactions",
            },
        )

        fig_distribution.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Diskon %{x}</b>"
                "<br>Total Transaksi: %{y:,}"
                "<extra></extra>"
            ),
        )

        fig_distribution.update_layout(
            height=420,
            margin=dict(l=20, r=30, t=30, b=20),
            xaxis_title="Discount Level",
            yaxis_title="Total Transactions",
            yaxis=dict(
                tickformat=",",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_distribution,
            use_container_width=True,
        )

        st.divider()


        # ==================================================
        # 3. NETT SALES BY DISCOUNT LEVEL
        # ==================================================

        st.subheader("Nett Sales by Discount Level")

        st.caption(
            "Total nett sales yang dihasilkan dari setiap kelompok diskon."
        )

        sales_chart = discount_summary.copy()

        sales_chart["sales_label"] = (
            sales_chart["nett_sales"]
            .apply(format_compact_currency)
        )

        fig_sales = px.bar(
            sales_chart,
            x="discount_band",
            y="nett_sales",
            text="sales_label",
            labels={
                "discount_band": "Discount Level",
                "nett_sales": "Nett Sales",
            },
        )

        fig_sales.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Diskon %{x}</b>"
                "<br>Nett Sales: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_sales.update_layout(
            height=420,
            margin=dict(l=20, r=50, t=30, b=20),
            xaxis_title="Discount Level",
            yaxis_title="Nett Sales (Rp)",
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_sales,
            use_container_width=True,
        )

        st.divider()


        # ==================================================
        # 4. ESTIMATED GROSS PROFIT BY DISCOUNT LEVEL
        # ==================================================

        st.subheader("Estimated Gross Profit by Discount Level")

        st.caption(
            "Total estimasi laba kotor berdasarkan kelompok diskon. "
            "Nilai ini merupakan hasil perhitungan berdasarkan "
            "skema margin dalam dataset."
        )

        profit_chart = discount_summary.copy()

        profit_chart["profit_label"] = (
            profit_chart["estimated_gross_profit"]
            .apply(format_compact_currency)
        )

        fig_profit = px.bar(
            profit_chart,
            x="discount_band",
            y="estimated_gross_profit",
            text="profit_label",
            labels={
                "discount_band": "Discount Level",
                "estimated_gross_profit": "Estimated Gross Profit",
            },
        )

        fig_profit.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Diskon %{x}</b>"
                "<br>Estimated Gross Profit: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_profit.update_layout(
            height=420,
            margin=dict(l=20, r=50, t=30, b=20),
            xaxis_title="Discount Level",
            yaxis_title="Estimated Gross Profit (Rp)",
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_profit,
            use_container_width=True,
        )

        st.divider()


        # ==================================================
        # 5. ESTIMATED GROSS PROFIT MARGIN
        # ==================================================

        st.subheader("Estimated Gross Profit Margin by Discount Level")

        st.caption(
            "Perbandingan estimasi gross profit margin antar kelompok "
            "diskon. Margin dihitung secara agregat menggunakan "
            "total estimated gross profit dibagi total nett sales."
        )

        margin_chart = discount_summary.copy()

        margin_chart["margin_label"] = (
            margin_chart["estimated_gross_profit_margin"]
            .apply(format_percentage)
        )

        fig_margin = px.bar(
            margin_chart,
            x="discount_band",
            y="estimated_gross_profit_margin",
            text="margin_label",
            labels={
                "discount_band": "Discount Level",
                "estimated_gross_profit_margin": (
                    "Estimated Gross Profit Margin"
                ),
            },
        )

        fig_margin.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Diskon %{x}</b>"
                "<br>Estimated GP Margin: %{y:.2%}"
                "<extra></extra>"
            ),
        )

        fig_margin.update_layout(
            height=420,
            margin=dict(l=20, r=50, t=30, b=20),
            xaxis_title="Discount Level",
            yaxis_title="Estimated Gross Profit Margin",
            yaxis=dict(
                tickformat=".0%",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_margin,
            use_container_width=True,
        )

        st.divider()


        # ==================================================
        # 6. DISCOUNT & PROFITABILITY INSIGHTS
        # ==================================================

        st.subheader("Discount & Profitability Insights")

        total_transactions = (
            discount_summary["total_transactions"].sum()
        )

        total_sales = discount_summary["nett_sales"].sum()

        average_discount = (
            discount_data["discount_percentage"].mean()
        )

        highest_sales_band = discount_summary.loc[
            discount_summary["nett_sales"].idxmax()
        ]

        highest_transaction_band = discount_summary.loc[
            discount_summary["total_transactions"].idxmax()
        ]

        highest_profit_band = discount_summary.loc[
            discount_summary["estimated_gross_profit"].idxmax()
        ]

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                label="Average Discount",
                value=format_percentage(average_discount),
            )

            st.caption(
                "Rata-rata persentase diskon per transaksi."
            )

        with col2:

            st.metric(
                label="Highest Sales Discount Level",
                value=str(highest_sales_band["discount_band"]),
            )

            st.caption(
                format_compact_currency(
                    highest_sales_band["nett_sales"]
                )
            )

        with col3:

            st.metric(
                label="Highest Transaction Discount Level",
                value=str(highest_transaction_band["discount_band"]),
            )

            st.caption(
                format_number(
                    highest_transaction_band["total_transactions"]
                )
                + " transaksi"
            )

        st.write(
            f"Kelompok diskon **{highest_sales_band['discount_band']}** "
            f"menghasilkan nett sales tertinggi sebesar "
            f"**{format_compact_currency(highest_sales_band['nett_sales'])}**."
        )

        st.write(
            f"Kelompok diskon **{highest_profit_band['discount_band']}** "
            f"memiliki estimasi gross profit tertinggi sebesar "
            f"**{format_compact_currency(highest_profit_band['estimated_gross_profit'])}**."
        )

        st.info(
            "Perbedaan nett sales dan estimasi gross profit antar "
            "kelompok diskon tidak dapat langsung diartikan sebagai "
            "dampak kausal pemberian diskon. Hasil juga dipengaruhi "
            "oleh jumlah transaksi, jenis produk, dan harga produk."
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Discount & Profitability Analysis 2020–2023"
)
