
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from utils.data_loader import load_sales_data
from utils.aggregations import (
    aggregate_branch_performance,
    aggregate_product_performance,
    aggregate_by_dimension,
)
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
    page_title="Sales Concentration | Kimia Farma BI",
    page_icon="📊",
    layout="wide",
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = load_sales_data()


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("Sales Concentration")

st.markdown(
    """
    **Sales Concentration Analysis**

    Analisis distribusi dan konsentrasi nett sales
    berdasarkan kontribusi cabang, produk, dan provinsi
    Kimia Farma.
    """
)

st.divider()


# --------------------------------------------------
# FILTERS
# --------------------------------------------------

filtered_df, comparison_df, filter_state = render_filters(df)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def build_concentration_curve(
    entity_data: pd.DataFrame,
) -> pd.DataFrame:

    if entity_data.empty:
        return pd.DataFrame()

    sorted_data = (
        entity_data
        .sort_values("nett_sales", ascending=False)
        .reset_index(drop=True)
        .copy()
    )

    total_sales = sorted_data["nett_sales"].sum()

    if total_sales <= 0:
        return pd.DataFrame()

    sorted_data["cumulative_sales_share"] = (
        sorted_data["nett_sales"].cumsum() / total_sales
    )

    sorted_data["entity_share"] = (
        np.arange(1, len(sorted_data) + 1)
        / len(sorted_data)
    )

    curve_data = pd.DataFrame({
        "entity_share": [0]
        + sorted_data["entity_share"].tolist(),

        "cumulative_sales_share": [0]
        + sorted_data["cumulative_sales_share"].tolist(),
    })

    return curve_data


def build_concentration_summary(
    entity_data: pd.DataFrame,
    entity_name: str,
) -> pd.DataFrame:

    if entity_data.empty:
        return pd.DataFrame()

    sorted_data = (
        entity_data
        .sort_values("nett_sales", ascending=False)
        .reset_index(drop=True)
        .copy()
    )

    total_sales = sorted_data["nett_sales"].sum()

    if total_sales <= 0:
        return pd.DataFrame()

    entity_count = len(sorted_data)

    target_shares = [0.10, 0.20, 0.40, 0.60, 0.80]

    results = []

    for target_share in target_shares:

        top_count = max(
            1,
            int(np.ceil(entity_count * target_share)),
        )

        top_sales = (
            sorted_data
            .head(top_count)["nett_sales"]
            .sum()
        )

        results.append({
            "entity_type": entity_name,
            "entity_share": target_share,
            "sales_contribution": top_sales / total_sales,
        })

    return pd.DataFrame(results)


def count_entities_for_target(
    entity_data: pd.DataFrame,
    target_contribution: float = 0.80,
) -> int:

    if entity_data.empty:
        return 0

    sorted_data = entity_data.sort_values(
        "nett_sales",
        ascending=False,
    )

    total_sales = sorted_data["nett_sales"].sum()

    if total_sales <= 0:
        return 0

    cumulative_share = (
        sorted_data["nett_sales"].cumsum() / total_sales
    )

    return int(
        (cumulative_share < target_contribution).sum() + 1
    )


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
    # 1. AGGREGATE DATA
    # ==================================================

    branch_data = aggregate_branch_performance(filtered_df)

    product_data = aggregate_product_performance(filtered_df)

    province_data = aggregate_by_dimension(
        filtered_df,
        dimension="provinsi",
    )

    branch_curve = build_concentration_curve(branch_data)

    product_curve = build_concentration_curve(product_data)


    # ==================================================
    # 2. BRANCH SALES CONCENTRATION
    # ==================================================

    st.subheader("Branch Sales Concentration")

    st.caption(
        "Kontribusi kumulatif nett sales dari cabang yang "
        "diurutkan berdasarkan penjualan tertinggi hingga terendah."
    )

    if not branch_curve.empty:

        fig_branch = px.line(
            branch_curve,
            x="entity_share",
            y="cumulative_sales_share",
            labels={
                "entity_share": "Cumulative Share of Branches",
                "cumulative_sales_share": "Cumulative Sales Contribution",
            },
        )

        fig_branch.add_shape(
            type="line",
            x0=0,
            y0=0,
            x1=1,
            y1=1,
            line=dict(
                dash="dash",
                width=1,
                color="gray",
            ),
        )

        fig_branch.update_traces(
            mode="lines",
            line=dict(width=3),
            hovertemplate=(
                "Cabang Teratas: %{x:.1%}"
                "<br>Kontribusi Penjualan: %{y:.2%}"
                "<extra></extra>"
            ),
        )

        fig_branch.update_layout(
            height=450,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis=dict(
                title="Cumulative Share of Branches",
                tickformat=".0%",
                range=[0, 1],
                showgrid=True,
            ),
            yaxis=dict(
                title="Cumulative Sales Contribution",
                tickformat=".0%",
                range=[0, 1],
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_branch,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 3. PRODUCT SALES CONCENTRATION
    # ==================================================

    st.subheader("Product Sales Concentration")

    st.caption(
        "Kontribusi kumulatif nett sales dari produk yang "
        "diurutkan berdasarkan penjualan tertinggi hingga terendah."
    )

    if not product_curve.empty:

        fig_product = px.line(
            product_curve,
            x="entity_share",
            y="cumulative_sales_share",
            labels={
                "entity_share": "Cumulative Share of Products",
                "cumulative_sales_share": "Cumulative Sales Contribution",
            },
        )

        fig_product.add_shape(
            type="line",
            x0=0,
            y0=0,
            x1=1,
            y1=1,
            line=dict(
                dash="dash",
                width=1,
                color="gray",
            ),
        )

        fig_product.update_traces(
            mode="lines",
            line=dict(width=3),
            hovertemplate=(
                "Produk Teratas: %{x:.1%}"
                "<br>Kontribusi Penjualan: %{y:.2%}"
                "<extra></extra>"
            ),
        )

        fig_product.update_layout(
            height=450,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis=dict(
                title="Cumulative Share of Products",
                tickformat=".0%",
                range=[0, 1],
                showgrid=True,
            ),
            yaxis=dict(
                title="Cumulative Sales Contribution",
                tickformat=".0%",
                range=[0, 1],
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_product,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 4. CONCENTRATION COMPARISON
    # ==================================================

    st.subheader("Branch vs Product Concentration")

    st.caption(
        "Perbandingan kontribusi nett sales dari 10%, 20%, "
        "40%, 60%, dan 80% entitas teratas."
    )

    branch_summary = build_concentration_summary(
        branch_data,
        "Branch",
    )

    product_summary = build_concentration_summary(
        product_data,
        "Product",
    )

    comparison_data = pd.concat(
        [branch_summary, product_summary],
        ignore_index=True,
    )

    if not comparison_data.empty:

        comparison_data["contribution_label"] = (
            comparison_data["sales_contribution"]
            .apply(format_percentage)
        )

        fig_comparison = px.bar(
            comparison_data,
            x="entity_share",
            y="sales_contribution",
            color="entity_type",
            barmode="group",
            text="contribution_label",
            labels={
                "entity_share": "Share of Top Entities",
                "sales_contribution": "Sales Contribution",
                "entity_type": "Entity Type",
            },
            category_orders={
                "entity_share": [
                    0.10,
                    0.20,
                    0.40,
                    0.60,
                    0.80,
                ],
            },
        )

        fig_comparison.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "%{fullData.name}"
                "<br>Top Entities: %{x:.0%}"
                "<br>Sales Contribution: %{y:.2%}"
                "<extra></extra>"
            ),
        )

        fig_comparison.update_layout(
            height=480,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis=dict(
                title="Share of Top Entities",
                tickformat=".0%",
            ),
            yaxis=dict(
                title="Sales Contribution",
                tickformat=".0%",
                showgrid=True,
            ),
            legend_title="Entity Type",
        )

        st.plotly_chart(
            fig_comparison,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 5. PROVINCIAL SALES CONCENTRATION
    # ==================================================

    st.subheader("Provincial Sales Concentration")

    st.caption(
        "Kontribusi nett sales provinsi yang diurutkan "
        "dari penjualan tertinggi hingga terendah."
    )

    if not province_data.empty:

        province_chart = (
            province_data
            .sort_values("nett_sales", ascending=False)
            .copy()
        )

        total_province_sales = province_chart["nett_sales"].sum()

        province_chart["sales_contribution"] = (
            province_chart["nett_sales"] / total_province_sales
            if total_province_sales != 0
            else 0
        )

        province_chart["cumulative_contribution"] = (
            province_chart["sales_contribution"].cumsum()
        )

        province_chart["province_label"] = (
            province_chart["provinsi"].astype(str)
        )

        top_provinces = province_chart.head(15).copy()

        fig_province = px.bar(
            top_provinces,
            x="nett_sales",
            y="province_label",
            orientation="h",
            text=top_provinces["sales_contribution"].apply(
                format_percentage
            ),
            labels={
                "nett_sales": "Nett Sales",
                "province_label": "Province",
            },
        )

        fig_province.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b>"
                "<br>Nett Sales: Rp%{x:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_province.update_layout(
            height=550,
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="Province",
            xaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            yaxis=dict(
                autorange="reversed",
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_province,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 6. SALES CONCENTRATION INSIGHTS
    # ==================================================

    st.subheader("Sales Concentration Insights")

    if (
        not branch_data.empty
        and not product_data.empty
        and not province_data.empty
    ):

        branch_top_10 = branch_summary.loc[
            branch_summary["entity_share"] == 0.10,
            "sales_contribution",
        ].iloc[0]

        product_top_10 = product_summary.loc[
            product_summary["entity_share"] == 0.10,
            "sales_contribution",
        ].iloc[0]

        province_count_80 = count_entities_for_target(
            province_data,
            target_contribution=0.80,
        )

        top_branch = branch_data.iloc[0]

        top_product = product_data.iloc[0]

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                label="Top 10% Branch Contribution",
                value=format_percentage(branch_top_10),
            )

        with col2:

            st.metric(
                label="Top 10% Product Contribution",
                value=format_percentage(product_top_10),
            )

        with col3:

            st.metric(
                label="Provinces to Reach 80% Sales",
                value=format_number(province_count_80),
            )

            st.caption(
                f"Dari {len(province_data)} provinsi yang tercatat"
            )

        st.write(
            f"Cabang dengan nett sales tertinggi menghasilkan "
            f"**{format_compact_currency(top_branch['nett_sales'])}** "
            f"dari total penjualan pada data terfilter."
        )

        st.write(
            f"Produk dengan nett sales tertinggi adalah "
            f"**{top_product['product_name']}**, dengan kontribusi "
            f"penjualan sebesar "
            f"**{format_compact_currency(top_product['nett_sales'])}**."
        )

        if product_top_10 > branch_top_10:

            st.info(
                "Konsentrasi penjualan produk lebih tinggi daripada "
                "konsentrasi penjualan cabang pada kelompok 10% teratas. "
                "Artinya, sebagian kecil produk menyumbang proporsi "
                "penjualan yang relatif lebih besar dibandingkan "
                "sebagian kecil cabang."
            )

        elif branch_top_10 > product_top_10:

            st.info(
                "Konsentrasi penjualan cabang lebih tinggi daripada "
                "konsentrasi penjualan produk pada kelompok 10% teratas."
            )

        else:

            st.info(
                "Kontribusi penjualan kelompok 10% cabang dan produk "
                "teratas memiliki nilai yang sama."
            )

        st.caption(
            "Catatan: persentase kelompok entitas teratas menggunakan "
            "pembulatan ke atas jumlah entitas. Konsentrasi penjualan "
            "menggambarkan distribusi kontribusi, bukan hubungan "
            "sebab-akibat."
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Sales Concentration Analysis 2020–2023"
)
