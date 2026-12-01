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
# 7. KEY BUSINESS INSIGHTS
# =========================================================

st.divider()

st.subheader("Key Business Insights")

if not filtered_df.empty:

    annual_sales = aggregate_by_period(
        filtered_df,
        period_column="year",
    )

    if not annual_sales.empty:

        highest_year = annual_sales.loc[
            annual_sales["nett_sales"].idxmax()
        ]

        lowest_year = annual_sales.loc[
            annual_sales["nett_sales"].idxmin()
        ]

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                label="Highest Sales Year",
                value=str(int(highest_year["year"])),
                help="Tahun dengan total nett sales tertinggi."
            )

        with col2:
            st.metric(
                label="Lowest Sales Year",
                value=str(int(lowest_year["year"])),
                help="Tahun dengan total nett sales terendah."
            )

        if len(annual_sales) >= 2:

            first_year = annual_sales.iloc[0]
            last_year = annual_sales.iloc[-1]

            change = (
                (
                    last_year["nett_sales"]
                    - first_year["nett_sales"]
                )
                / first_year["nett_sales"]
                * 100
                if first_year["nett_sales"] != 0
                else None
            )

            if change is not None:

                st.write(
                    f"Perubahan nett sales dari "
                    f"{int(first_year['year'])} hingga "
                    f"{int(last_year['year'])}: "
                    f"**{change:+.2f}%**"
                )

else:

    st.info(
        "Insight tidak tersedia karena tidak ada data "
        "untuk kombinasi filter yang dipilih."
    )


# =========================================================
# 8. FOOTER
# =========================================================

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Business Performance Analysis 2020–2023"
)