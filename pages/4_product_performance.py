
import streamlit as st
import plotly.express as px

from utils.data_loader import load_sales_data
from utils.aggregations import (
    aggregate_by_dimension,
    aggregate_product_performance,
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
    page_title="Product Performance | Kimia Farma BI",
    page_icon="💊",
    layout="wide",
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = load_sales_data()


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("Product Performance")

st.markdown(
    """
    **Product Business Analysis**

    Analisis kontribusi penjualan, aktivitas transaksi,
    dan performa produk Kimia Farma berdasarkan kategori
    dan masing-masing produk.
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
    # 1. PRODUCT CATEGORY PERFORMANCE
    # ==================================================

    st.subheader("Product Category Performance")

    st.caption(
        "Perbandingan nett sales antar kategori produk "
        "berdasarkan filter aktif."
    )

    category_data = aggregate_by_dimension(
        filtered_df,
        dimension="product_category",
    )

    if not category_data.empty:

        category_chart = (
            category_data
            .nlargest(10, "nett_sales")
            .sort_values("nett_sales", ascending=True)
            .copy()
        )

        category_chart["sales_label"] = (
            category_chart["nett_sales"]
            .apply(format_compact_currency)
        )

        fig_category = px.bar(
            category_chart,
            x="nett_sales",
            y="product_category",
            orientation="h",
            text="sales_label",
            labels={
                "nett_sales": "Nett Sales",
                "product_category": "Product Category",
            },
        )

        fig_category.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b>"
                "<br>Nett Sales: Rp%{x:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_category.update_layout(
            height=480,
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="Product Category",
            xaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_category,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 2. PRODUCT CATEGORY CONTRIBUTION
    # ==================================================

    st.subheader("Product Category Contribution")

    st.caption(
        "Proporsi kontribusi setiap kategori produk "
        "terhadap total nett sales pada data terfilter."
    )

    if not category_data.empty:

        contribution_data = category_data.copy()

        total_sales = contribution_data["nett_sales"].sum()

        contribution_data["sales_contribution"] = (
            contribution_data["nett_sales"] / total_sales
            if total_sales != 0
            else 0
        )

        fig_contribution = px.treemap(
            contribution_data,
            path=["product_category"],
            values="nett_sales",
            color="sales_contribution",
            color_continuous_scale="Blues",
            labels={
                "product_category": "Product Category",
                "nett_sales": "Nett Sales",
                "sales_contribution": "Sales Contribution",
            },
            hover_data={
                "sales_contribution": ":.2%",
            },
        )

        fig_contribution.update_layout(
            height=480,
            margin=dict(l=10, r=10, t=30, b=10),
            coloraxis_colorbar=dict(
                title="Contribution",
                tickformat=".0%",
            ),
        )

        fig_contribution.update_traces(
            hovertemplate=(
                "<b>%{label}</b>"
                "<br>Nett Sales: Rp%{value:,.0f}"
                "<br>Contribution: %{customdata[0]:.2%}"
                "<extra></extra>"
            ),
        )

        st.plotly_chart(
            fig_contribution,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 3. TOP 10 PRODUCTS BY NETT SALES
    # ==================================================

    st.subheader("Top 10 Products by Nett Sales")

    st.caption(
        "Sepuluh produk dengan nett sales tertinggi "
        "beserta kategori produknya."
    )

    product_data = aggregate_product_performance(filtered_df)

    if not product_data.empty:

        top_products = (
            product_data
            .nlargest(10, "nett_sales")
            .sort_values("nett_sales", ascending=True)
            .copy()
        )

        top_products["product_label"] = (
            top_products["product_name"].fillna("Unknown Product").astype(str)
            + " ("
            + top_products["product_id"].astype(str)
            + ")"
        )

        top_products["sales_label"] = (
            top_products["nett_sales"]
            .apply(format_compact_currency)
        )

        fig_products = px.bar(
            top_products,
            x="nett_sales",
            y="product_label",
            orientation="h",
            text="sales_label",
            color="product_category",
            hover_data={
                "product_category": True,
                "total_transactions": ":,",
                "estimated_gross_profit": ":,.0f",
                "branch_coverage": ":,",
            },
            labels={
                "nett_sales": "Nett Sales",
                "product_label": "Product",
                "product_category": "Product Category",
                "total_transactions": "Total Transactions",
                "estimated_gross_profit": "Estimated Gross Profit",
                "branch_coverage": "Branch Coverage",
            },
        )

        fig_products.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b>"
                "<br>Nett Sales: Rp%{x:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_products.update_layout(
            height=500,
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="Product",
            xaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            legend_title="Product Category",
        )

        st.plotly_chart(
            fig_products,
            use_container_width=True,
        )

    st.divider()


    # ==================================================
    # 4. PRODUCT OPERATIONAL PERFORMANCE
    # ==================================================

    st.subheader("Product Operational Performance")

    st.caption(
        "Hubungan antara jumlah transaksi dan nett sales "
        "masing-masing produk. Ukuran gelembung menunjukkan "
        "jumlah cabang unik tempat produk tercatat terjual."
    )

    if not product_data.empty:

        fig_scatter = px.scatter(
            product_data,
            x="total_transactions",
            y="nett_sales",
            size="branch_coverage",
            hover_name="product_name",
            color="product_category",
            hover_data={
                "product_id": True,
                "total_transactions": ":,",
                "nett_sales": ":,.0f",
                "estimated_gross_profit": ":,.0f",
                "branch_coverage": ":,",
                "average_transaction_value": ":,.0f",
            },
            labels={
                "product_id": "Product ID",
                "product_name": "Product",
                "total_transactions": "Total Transactions",
                "nett_sales": "Nett Sales",
                "estimated_gross_profit": "Estimated Gross Profit",
                "branch_coverage": "Branch Coverage",
                "average_transaction_value": "Average Transaction Value",
                "product_category": "Product Category",
            },
            size_max=40,
        )

        fig_scatter.update_layout(
            height=550,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis=dict(
                title="Total Transactions",
                tickformat=",",
                showgrid=True,
            ),
            yaxis=dict(
                title="Nett Sales (Rp)",
                tickformat="~s",
                showgrid=True,
            ),
            legend_title="Product Category",
        )

        st.plotly_chart(
            fig_scatter,
            use_container_width=True,
        )

        st.caption(
            "Catatan: hubungan antara jumlah transaksi dan nett sales "
            "tidak menunjukkan hubungan sebab-akibat. Nilai penjualan "
            "juga dipengaruhi oleh harga dan komposisi produk."
        )

    st.divider()


    # ==================================================
    # 5. PRODUCT INSIGHTS
    # ==================================================

    st.subheader("Product Insights")

    if not category_data.empty and not product_data.empty:

        top_category = category_data.loc[
            category_data["nett_sales"].idxmax()
        ]

        top_transaction_category = category_data.loc[
            category_data["total_transactions"].idxmax()
        ]

        top_product = product_data.loc[
            product_data["nett_sales"].idxmax()
        ]

        top_transaction_product = product_data.loc[
            product_data["total_transactions"].idxmax()
        ]

        total_category_sales = category_data["nett_sales"].sum()

        top_category_contribution = (
            top_category["nett_sales"] / total_category_sales
            if total_category_sales != 0
            else 0
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                label="Highest Sales Category",
                value=str(top_category["product_category"]),
            )

            st.caption(
                format_compact_currency(top_category["nett_sales"])
            )

        with col2:

            st.metric(
                label="Highest Sales Product",
                value=str(top_product["product_name"]),
            )

            st.caption(
                format_compact_currency(top_product["nett_sales"])
            )

        with col3:

            st.metric(
                label="Most Transacted Product",
                value=str(top_transaction_product["product_name"]),
            )

            st.caption(
                format_number(
                    top_transaction_product["total_transactions"]
                )
                + " transaksi"
            )

        st.write(
            f"Kategori **{top_category['product_category']}** "
            f"berkontribusi sebesar "
            f"**{format_percentage(top_category_contribution)}** "
            f"terhadap total nett sales pada data terfilter."
        )

        if (
            top_category["product_category"]
            != top_transaction_category["product_category"]
        ):

            st.info(
                "Kategori dengan nett sales tertinggi berbeda "
                "dengan kategori yang memiliki jumlah transaksi "
                "tertinggi. Perbedaan ini dapat berkaitan dengan "
                "harga dan komposisi produk yang terjual."
            )

        else:

            st.info(
                "Kategori dengan nett sales tertinggi juga menjadi "
                "kategori dengan jumlah transaksi tertinggi "
                "pada data terfilter."
            )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Product Performance Analysis 2020–2023"
)
