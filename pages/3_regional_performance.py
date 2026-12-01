import streamlit as st
import plotly.express as px

from utils.data_loader import load_sales_data
from utils.aggregations import aggregate_by_dimension
from utils.formatters import (
    format_compact_currency,
    format_currency,
    format_number,
    format_percentage,
)
from components.filters import render_filters


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Regional Performance | Kimia Farma BI",
    page_icon="🌏",
    layout="wide",
)


# =========================================================
# 2. LOAD DATA
# =========================================================

df = load_sales_data()


# =========================================================
# 3. PAGE HEADER
# =========================================================

st.title("Regional Performance")

st.markdown(
    """
    **Regional Business Analysis**

    Analisis distribusi penjualan, aktivitas transaksi, dan
    cakupan cabang Kimia Farma berdasarkan wilayah operasional.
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
    # 6. PROVINCIAL SALES PERFORMANCE
    # =====================================================

    st.subheader("Provincial Sales Performance")

    st.caption(
        "Perbandingan nett sales seluruh provinsi "
        "berdasarkan filter aktif."
    )

    province_data = aggregate_by_dimension(
        filtered_df,
        dimension="provinsi",
    )

    if not province_data.empty:

        province_data = province_data.sort_values(
            "nett_sales",
            ascending=True,
        )

        province_data["sales_label"] = (
            province_data["nett_sales"]
            .apply(format_compact_currency)
        )

        fig_province = px.bar(
            province_data,
            x="nett_sales",
            y="provinsi",
            orientation="h",
            text="sales_label",
            labels={
                "nett_sales": "Nett Sales",
                "provinsi": "Provinsi",
            },
        )

        fig_province.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Nett Sales: Rp%{x:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_province.update_layout(
            height=max(500, len(province_data) * 27),
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="",
            xaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_province,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 7. PROVINCIAL SALES CONTRIBUTION
    # =====================================================

    st.subheader("Provincial Sales Contribution")

    st.caption(
        "Kontribusi masing-masing provinsi terhadap total "
        "nett sales pada data yang terfilter."
    )

    if not province_data.empty:

        contribution_data = province_data.copy()

        total_sales = contribution_data["nett_sales"].sum()

        contribution_data["sales_contribution"] = (
            contribution_data["nett_sales"] / total_sales
            if total_sales != 0
            else 0
        )

        fig_contribution = px.treemap(
            contribution_data,
            path=["provinsi"],
            values="nett_sales",
            color="sales_contribution",
            color_continuous_scale="Blues",
            labels={
                "provinsi": "Provinsi",
                "nett_sales": "Nett Sales",
                "sales_contribution": "Kontribusi Penjualan",
            },
            hover_data={
                "sales_contribution": ":.2%",
            },
        )

        fig_contribution.update_layout(
            height=480,
            margin=dict(l=10, r=10, t=30, b=10),
            coloraxis_colorbar=dict(
                title="Kontribusi",
                tickformat=".0%",
            ),
        )

        fig_contribution.update_traces(
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Nett Sales: Rp%{value:,.0f}<br>"
                "Kontribusi: %{color:.2%}"
                "<extra></extra>"
            ),
        )

        st.plotly_chart(
            fig_contribution,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 8. TOP 10 CITIES BY NETT SALES
    # =====================================================

    st.subheader("Top 10 Cities by Nett Sales")

    st.caption(
        "Sepuluh kota dengan nett sales tertinggi. "
        "Kota dikelompokkan bersama provinsinya agar "
        "nama kota yang sama di provinsi berbeda tidak digabung."
    )

    city_data = (
        filtered_df.groupby(
            ["provinsi", "kota"],
            dropna=False,
        )
        .agg(
            nett_sales=("nett_sales", "sum"),
            total_transactions=("transaction_id", "nunique"),
            branch_coverage=("branch_id", "nunique"),
        )
        .reset_index()
    )

    if not city_data.empty:

        city_data["average_transaction_value"] = (
            city_data["nett_sales"]
            / city_data["total_transactions"]
        ).where(
            city_data["total_transactions"] != 0,
            0,
        )

        top_cities = (
            city_data.nlargest(10, "nett_sales")
            .sort_values("nett_sales", ascending=True)
            .copy()
        )

        top_cities["city_label"] = (
            top_cities["kota"]
            + " ("
            + top_cities["provinsi"]
            + ")"
        )

        fig_cities = px.bar(
            top_cities,
            x="nett_sales",
            y="city_label",
            orientation="h",
            text=top_cities["nett_sales"].apply(
                format_compact_currency
            ),
            labels={
                "nett_sales": "Nett Sales",
                "city_label": "Kota",
            },
            hover_data={
                "total_transactions": True,
                "branch_coverage": True,
                "average_transaction_value": ":,.0f",
            },
        )

        fig_cities.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Nett Sales: Rp%{x:,.0f}<br>"
                "<extra></extra>"
            ),
        )

        fig_cities.update_layout(
            height=450,
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="",
            xaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_cities,
            use_container_width=True,
        )

    st.divider()


    # =====================================================
    # 9. REGIONAL OPERATIONAL PERFORMANCE
    # =====================================================

    st.subheader("Regional Operational Performance")

    st.caption(
        "Hubungan antara jumlah transaksi dan nett sales "
        "antarprovinsi. Ukuran gelembung merepresentasikan "
        "jumlah cabang unik yang tercatat."
    )

    if not province_data.empty:

        fig_scatter = px.scatter(
            province_data,
            x="total_transactions",
            y="nett_sales",
            size="branch_coverage",
            color="provinsi",
            hover_name="provinsi",
            hover_data={
                "total_transactions": ":,",
                "nett_sales": ":,.0f",
                "branch_coverage": ":,",
                "average_transaction_value": ":,.0f",
            },
            labels={
                "total_transactions": "Total Transaksi",
                "nett_sales": "Nett Sales",
                "branch_coverage": "Jumlah Cabang",
                "average_transaction_value": "Average Transaction Value",
                "provinsi": "Provinsi",
            },
            size_max=45,
        )

        fig_scatter.update_layout(
            height=550,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis=dict(
                title="Total Transaksi",
                tickformat=",",
                showgrid=True,
            ),
            yaxis=dict(
                title="Nett Sales (Rp)",
                tickformat="~s",
                showgrid=True,
            ),
            legend_title="Provinsi",
        )

        st.plotly_chart(
            fig_scatter,
            use_container_width=True,
        )

        st.caption(
            "Catatan: hubungan antara jumlah transaksi dan "
            "penjualan tidak menunjukkan hubungan sebab-akibat. "
            "Keduanya juga dipengaruhi oleh skala aktivitas wilayah."
        )

    st.divider()


    # =====================================================
    # 10. REGIONAL INSIGHTS
    # =====================================================

    st.subheader("Regional Insights")

    if not province_data.empty and not city_data.empty:

        top_sales_province = province_data.loc[
            province_data["nett_sales"].idxmax()
        ]

        top_transaction_province = province_data.loc[
            province_data["total_transactions"].idxmax()
        ]

        top_city = city_data.loc[
            city_data["nett_sales"].idxmax()
        ]

        total_regional_sales = province_data["nett_sales"].sum()

        top_province_contribution = (
            top_sales_province["nett_sales"]
            / total_regional_sales
            if total_regional_sales != 0
            else 0
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                label="Highest Sales Province",
                value=top_sales_province["provinsi"],
                help="Provinsi dengan nett sales tertinggi.",
            )

            st.caption(
                format_compact_currency(
                    top_sales_province["nett_sales"]
                )
            )

        with col2:
            st.metric(
                label="Highest Transaction Province",
                value=top_transaction_province["provinsi"],
                help="Provinsi dengan jumlah transaksi tertinggi.",
            )

            st.caption(
                format_number(
                    top_transaction_province["total_transactions"]
                )
                + " transaksi"
            )

        with col3:
            st.metric(
                label="Highest Sales City",
                value=top_city["kota"],
                help="Kota dengan nett sales tertinggi.",
            )

            st.caption(
                f"{top_city['provinsi']} · "
                f"{format_compact_currency(top_city['nett_sales'])}"
            )

        st.write(
            f"Provinsi **{top_sales_province['provinsi']}** "
            f"berkontribusi sebesar "
            f"**{format_percentage(top_province_contribution)}** "
            f"terhadap total nett sales pada data terfilter."
        )

        if (
            top_sales_province["provinsi"]
            != top_transaction_province["provinsi"]
        ):

            st.info(
                "Provinsi dengan penjualan tertinggi berbeda "
                "dengan provinsi yang memiliki jumlah transaksi "
                "tertinggi. Hal ini menunjukkan bahwa besarnya "
                "penjualan tidak hanya berkaitan dengan frekuensi "
                "transaksi, tetapi juga nilai rata-rata transaksi."
            )

        else:

            st.info(
                "Provinsi dengan penjualan tertinggi juga "
                "merupakan provinsi dengan jumlah transaksi "
                "tertinggi pada data terfilter."
            )


# =========================================================
# 11. FOOTER
# =========================================================

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Regional Performance Analysis 2020–2023"
)