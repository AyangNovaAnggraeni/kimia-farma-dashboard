import streamlit as st
import plotly.express as px
import streamlit as st
import plotly.express as px
import pandas as pd

from utils.data_loader import load_sales_data
from utils.aggregations import (
    aggregate_by_period,
    aggregate_by_dimension,
)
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
# 6. ANNUAL BUSINESS PERFORMANCE
# =========================================================

st.divider()

st.subheader("Annual Business Performance")

st.caption(
    "Perbandingan perkembangan nett sales dan estimated gross profit "
    "berdasarkan tahun yang dipilih pada filter."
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

        st.info("Data performa tahunan tidak tersedia.")

    else:

        # Mengubah tahun menjadi kategori agar sumbu X
        # menampilkan tahun secara berurutan.
        annual_sales["year"] = (
            annual_sales["year"].astype(str)
        )

        # Membagi area grafik menjadi dua kolom.
        col_sales, col_profit = st.columns(2)

        # -------------------------------------------------
        # 6.1 ANNUAL NETT SALES
        # -------------------------------------------------

        with col_sales:

            st.markdown("**Annual Nett Sales**")

            st.caption(
                "Total penjualan bersih setiap tahun."
            )

            # Label nilai penjualan tahunan.
            sales_labels = [
                format_compact_currency(value)
                for value in annual_sales["nett_sales"]
            ]

            # Menghitung persentase perubahan Year-over-Year (YoY).
            sales_yoy = (
                annual_sales["nett_sales"]
                .pct_change()
                * 100
            )

            # Label perubahan YoY.
            sales_yoy_labels = [
                ""
                if i == 0 or pd.isna(value)
                else f"{value:+.2f}%"
                for i, value in enumerate(sales_yoy)
            ]

            fig_sales = px.line(
                annual_sales,
                x="year",
                y="nett_sales",
                markers=True,
                labels={
                    "year": "Tahun",
                    "nett_sales": "Nett Sales",
                },
            )

            fig_sales.update_traces(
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

            fig_sales.update_layout(
                height=350,
                margin=dict(l=10, r=10, t=30, b=20),
                xaxis_title="Tahun",
                yaxis_title="Nett Sales (Rp)",
                yaxis=dict(
                    tickformat="~s",
                    showgrid=True,
                ),
                hovermode="x unified",
            )

            # Menampilkan perubahan YoY di antara titik grafik.
            for i in range(1, len(annual_sales)):

                value = sales_yoy.iloc[i]

                if pd.notna(value):

                    fig_sales.add_annotation(
                        x=annual_sales["year"].iloc[i],
                        y=(
                            annual_sales["nett_sales"].iloc[i]
                            + annual_sales["nett_sales"].iloc[i - 1]
                        ) / 2,
                        text=sales_yoy_labels[i],
                        showarrow=False,
                        yshift=18,
                        font=dict(
                            size=11,
                            color="#16A34A" if value >= 0 else "#DC2626",
                        ),
                        bgcolor="rgba(255,255,255,0.85)",
                        borderpad=3,
                    )

            st.plotly_chart(
                fig_sales,
                use_container_width=True,
            )

        # -------------------------------------------------
        # 6.2 ANNUAL ESTIMATED GROSS PROFIT
        # -------------------------------------------------

        with col_profit:

            st.markdown("**Annual Estimated Gross Profit**")

            st.caption(
                "Estimasi laba kotor berdasarkan margin "
                "yang digunakan dalam dataset."
            )

            # Label estimated gross profit tahunan.
            profit_labels = [
                format_compact_currency(value)
                for value in annual_sales[
                    "estimated_gross_profit"
                ]
            ]

            # Menghitung persentase perubahan Year-over-Year (YoY).
            profit_yoy = (
                annual_sales["estimated_gross_profit"]
                .pct_change()
                * 100
            )

            # Label perubahan YoY.
            profit_yoy_labels = [
                ""
                if i == 0 or pd.isna(value)
                else f"{value:+.2f}%"
                for i, value in enumerate(profit_yoy)
            ]

            fig_profit = px.line(
                annual_sales,
                x="year",
                y="estimated_gross_profit",
                markers=True,
                labels={
                    "year": "Tahun",
                    "estimated_gross_profit": (
                        "Estimated Gross Profit"
                    ),
                },
            )

            fig_profit.update_traces(
                text=profit_labels,
                textposition="top center",
                mode="lines+markers+text",
                hovertemplate=(
                    "<b>Tahun %{x}</b><br>"
                    "Estimated Gross Profit: Rp%{y:,.0f}"
                    "<extra></extra>"
                ),
                line=dict(width=3),
                marker=dict(size=9),
            )

            fig_profit.update_layout(
                height=350,
                margin=dict(l=10, r=10, t=30, b=20),
                xaxis_title="Tahun",
                yaxis_title="Estimated Gross Profit (Rp)",
                yaxis=dict(
                    tickformat="~s",
                    showgrid=True,
                ),
                hovermode="x unified",
            )

            # Menampilkan perubahan YoY di antara titik grafik.
            for i in range(1, len(annual_sales)):

                value = profit_yoy.iloc[i]

                if pd.notna(value):

                    fig_profit.add_annotation(
                        x=annual_sales["year"].iloc[i],
                        y=(
                            annual_sales["estimated_gross_profit"].iloc[i]
                            + annual_sales["estimated_gross_profit"].iloc[i - 1]
                        ) / 2,
                        text=profit_yoy_labels[i],
                        showarrow=False,
                        yshift=18,
                        font=dict(
                            size=11,
                            color="#16A34A" if value >= 0 else "#DC2626",
                        ),
                        bgcolor="rgba(255,255,255,0.85)",
                        borderpad=3,
                    )

            st.plotly_chart(
                fig_profit,
                use_container_width=True,
            )


# =========================================================
# 7. AVERAGE MONTHLY NETT SALES
# =========================================================

st.divider()

st.subheader("Average Monthly Nett Sales")

st.caption(
    "Rata-rata total penjualan bersih setiap bulan "
    "berdasarkan tahun yang dipilih pada filter."
)

if filtered_df.empty:

    st.info(
        "Tidak ada data untuk menampilkan rata-rata "
        "penjualan bulanan."
    )

else:

    # Menghitung total nett sales untuk setiap bulan-tahun.
    monthly_totals = (
        filtered_df
        .groupby("year_month", as_index=False)
        .agg(
            nett_sales=("nett_sales", "sum")
        )
    )

    if monthly_totals.empty:

        st.info("Data penjualan bulanan tidak tersedia.")

    else:

        # Mengambil nomor bulan dari kolom year_month.
        monthly_totals["month"] = (
            pd.to_datetime(
                monthly_totals["year_month"].astype(str)
            ).dt.month
        )

        # Menghitung rata-rata total penjualan
        # untuk setiap bulan dari tahun yang dipilih.
        average_monthly_sales = (
            monthly_totals
            .groupby("month", as_index=False)
            .agg(
                average_nett_sales=("nett_sales", "mean")
            )
            .sort_values("month")
        )

        # Nama bulan untuk sumbu X.
        month_names = {
            1: "Jan",
            2: "Feb",
            3: "Mar",
            4: "Apr",
            5: "May",
            6: "Jun",
            7: "Jul",
            8: "Aug",
            9: "Sep",
            10: "Oct",
            11: "Nov",
            12: "Dec",
        }

        average_monthly_sales["month_name"] = (
            average_monthly_sales["month"].map(month_names)
        )

        # Label nilai di atas setiap batang.
        monthly_labels = [
            format_compact_currency(value)
            for value in average_monthly_sales[
                "average_nett_sales"
            ]
        ]

        # Membuat grafik batang.
        fig_monthly = px.bar(
            average_monthly_sales,
            x="month_name",
            y="average_nett_sales",
            text=monthly_labels,
            labels={
                "month_name": "Month",
                "average_nett_sales": "Average Nett Sales",
            },
        )

        fig_monthly.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Average Nett Sales: Rp%{y:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_monthly.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Month",
            yaxis_title="Average Nett Sales (Rp)",
            yaxis=dict(
                tickformat="~s",
                showgrid=True,
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_monthly,
            use_container_width=True,
        )



# =========================================================
# 8. TOP 5 PROVINCES BY NETT SALES
# =========================================================

st.divider()

st.subheader("Top 5 Provinces by Nett Sales")

st.caption(
    "Lima provinsi dengan kontribusi nett sales terbesar "
    "berdasarkan kombinasi filter yang dipilih."
)

if filtered_df.empty:

    st.info(
        "Tidak ada data untuk menampilkan performa penjualan "
        "berdasarkan provinsi."
    )

else:

    # Agregasi penjualan berdasarkan provinsi.
    province_sales = aggregate_by_dimension(
        filtered_df,
        dimension="provinsi",
    )

    if province_sales.empty:

        st.info("Data penjualan berdasarkan provinsi tidak tersedia.")

    else:

        # Mengambil lima provinsi dengan nett sales tertinggi.
        top_provinces = (
            province_sales
            .head(5)
            .sort_values("nett_sales", ascending=True)
        )

        # Label nilai penjualan.
        province_labels = [
            format_compact_currency(value)
            for value in top_provinces["nett_sales"]
        ]

        # Membuat horizontal bar chart.
        fig_province = px.bar(
            top_provinces,
            x="nett_sales",
            y="provinsi",
            orientation="h",
            text=province_labels,
            labels={
                "nett_sales": "Nett Sales",
                "provinsi": "Provinsi",
            },
        )

        fig_province.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Nett Sales: Rp%{x:,.0f}"
                "<extra></extra>"
            ),
        )

        fig_province.update_layout(
            height=350,
            margin=dict(l=20, r=100, t=30, b=20),
            xaxis_title="Nett Sales (Rp)",
            yaxis_title="",
            xaxis=dict(
                tickformat="~s",
                range=[0, 120_000_000_000],
                showgrid=True,
            ),
            yaxis=dict(
                categoryorder="total ascending",
            ),
            showlegend=False,
        )

        st.plotly_chart(
            fig_province,
            use_container_width=True,
        )



# =========================================================
# 8. SALES CONTRIBUTION BY BRANCH CATEGORY
# =========================================================

st.divider()

st.subheader("Sales Contribution by Branch Category")

st.caption(
    "Distribusi kontribusi nett sales berdasarkan "
    "kategori layanan cabang."
)

if filtered_df.empty:

    st.info(
        "Tidak ada data untuk menampilkan kontribusi "
        "penjualan berdasarkan kategori cabang."
    )

else:

    # Agregasi nett sales berdasarkan kategori cabang.
    category_sales = aggregate_by_dimension(
        filtered_df,
        dimension="branch_category",
    )

    if category_sales.empty:

        st.info(
            "Data kontribusi berdasarkan kategori cabang "
            "tidak tersedia."
        )

    else:

        # Menghitung persentase kontribusi penjualan.
        total_sales = category_sales["nett_sales"].sum()

        category_sales["sales_contribution"] = (
            category_sales["nett_sales"] / total_sales * 100
            if total_sales != 0
            else 0
        )

        # Membuat donut chart.
        fig_category = px.pie(
            category_sales,
            names="branch_category",
            values="nett_sales",
            hole=0.55,
            labels={
                "branch_category": "Branch Category",
                "nett_sales": "Nett Sales",
            },
        )

        fig_category.update_traces(
            textposition="inside",
            texttemplate="%{percent:.1%}",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Nett Sales: Rp%{value:,.0f}<br>"
                "Contribution: %{percent:.2%}"
                "<extra></extra>"
            ),
        )

        fig_category.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=30, b=20),
            legend_title_text="Branch Category",
        )

        st.plotly_chart(
            fig_category,
            use_container_width=True,
        )


# =========================================================
# 9. KEY BUSINESS INSIGHTS
# =========================================================

st.divider()

st.subheader("Key Business Insights")

st.caption(
    "Ringkasan temuan utama berdasarkan performa bisnis "
    "dan kombinasi filter yang dipilih."
)

if filtered_df.empty:

    st.info(
        "Insight tidak tersedia karena tidak ada data "
        "untuk kombinasi filter yang dipilih."
    )

else:

    # -----------------------------------------------------
    # 9.1 ANNUAL SALES PERFORMANCE
    # -----------------------------------------------------

    annual_insights = aggregate_by_period(
        filtered_df,
        period_column="year",
    )

    if not annual_insights.empty:

        highest_year = annual_insights.loc[
            annual_insights["nett_sales"].idxmax()
        ]

        lowest_year = annual_insights.loc[
            annual_insights["nett_sales"].idxmin()
        ]

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("**Best Performing Year**")

            st.metric(
                label="Highest Nett Sales",
                value=str(int(highest_year["year"])),
                help="Tahun dengan total nett sales tertinggi."
            )

            st.caption(
                f"Total nett sales: "
                f"{format_compact_currency(highest_year['nett_sales'])}"
            )

        with col2:

            st.markdown("**Lowest Performing Year**")

            st.metric(
                label="Lowest Nett Sales",
                value=str(int(lowest_year["year"])),
                help="Tahun dengan total nett sales terendah."
            )

            st.caption(
                f"Total nett sales: "
                f"{format_compact_currency(lowest_year['nett_sales'])}"
            )

        # Perubahan nett sales dari tahun pertama ke terakhir.
        if len(annual_insights) >= 2:

            first_year = annual_insights.iloc[0]
            last_year = annual_insights.iloc[-1]

            if first_year["nett_sales"] != 0:

                sales_change = (
                    (
                        last_year["nett_sales"]
                        - first_year["nett_sales"]
                    )
                    / first_year["nett_sales"]
                    * 100
                )

                st.markdown("**Overall Sales Growth**")

                st.metric(
                    label=(
                        f"{int(first_year['year'])} to "
                        f"{int(last_year['year'])}"
                    ),
                    value=f"{sales_change:+.2f}%",
                    help=(
                        "Perubahan nett sales antara tahun "
                        "pertama dan tahun terakhir yang dipilih."
                    ),
                )

                if sales_change > 0:

                    st.write(
                        "Nett sales menunjukkan peningkatan "
                        "dibandingkan tahun awal periode yang dipilih."
                    )

                elif sales_change < 0:

                    st.write(
                        "Nett sales mengalami penurunan "
                        "dibandingkan tahun awal periode yang dipilih."
                    )

                else:

                    st.write(
                        "Nett sales relatif tidak berubah "
                        "antara awal dan akhir periode."
                    )

    st.divider()

    # -----------------------------------------------------
    # 9.2 REGIONAL PERFORMANCE
    # -----------------------------------------------------

    province_insights = aggregate_by_dimension(
        filtered_df,
        dimension="provinsi",
    )

    if not province_insights.empty:

        top_province = province_insights.iloc[0]

        province_total_sales = province_insights[
            "nett_sales"
        ].sum()

        province_contribution = (
            top_province["nett_sales"]
            / province_total_sales
            * 100
            if province_total_sales != 0
            else 0
        )

        st.markdown("**Top Performing Province**")

        st.metric(
            label=top_province["provinsi"],
            value=format_compact_currency(
                top_province["nett_sales"]
            ),
        )

        st.caption(
            f"Kontribusi terhadap total nett sales: "
            f"{province_contribution:.2f}%"
        )

    st.divider()

    # -----------------------------------------------------
    # 9.3 BRANCH CATEGORY PERFORMANCE
    # -----------------------------------------------------

    category_insights = aggregate_by_dimension(
        filtered_df,
        dimension="branch_category",
    )

    if not category_insights.empty:

        top_category = category_insights.iloc[0]

        category_total_sales = category_insights[
            "nett_sales"
        ].sum()

        category_contribution = (
            top_category["nett_sales"]
            / category_total_sales
            * 100
            if category_total_sales != 0
            else 0
        )

        st.markdown("**Leading Branch Category**")

        st.metric(
            label=top_category["branch_category"],
            value=format_compact_currency(
                top_category["nett_sales"]
            ),
        )

        st.caption(
            f"Kontribusi terhadap total nett sales: "
            f"{category_contribution:.2f}%"
        )

    st.divider()

    # -----------------------------------------------------
    # 9.4 MONTHLY SALES PERFORMANCE
    # -----------------------------------------------------

    monthly_insights = (
        filtered_df
        .groupby("year_month", as_index=False)
        .agg(
            nett_sales=("nett_sales", "sum")
        )
    )

    if not monthly_insights.empty:

        monthly_insights["month"] = (
            pd.to_datetime(
                monthly_insights["year_month"].astype(str)
            ).dt.month
        )

        average_monthly_insights = (
            monthly_insights
            .groupby("month", as_index=False)
            .agg(
                average_nett_sales=("nett_sales", "mean")
            )
            .sort_values(
                "average_nett_sales",
                ascending=False,
            )
        )

        best_month = average_monthly_insights.iloc[0]

        month_names = {
            1: "January",
            2: "February",
            3: "March",
            4: "April",
            5: "May",
            6: "June",
            7: "July",
            8: "August",
            9: "September",
            10: "October",
            11: "November",
            12: "December",
        }

        best_month_name = month_names[
            int(best_month["month"])
        ]

        st.markdown("**Best Performing Month**")

        st.metric(
            label=best_month_name,
            value=format_compact_currency(
                best_month["average_nett_sales"]
            ),
        )

        st.caption(
            "Berdasarkan rata-rata total nett sales "
            "bulanan dari tahun-tahun yang dipilih."
        )

# =========================================================
# 10. FOOTER
# =========================================================

st.divider()

st.caption(
    "Kimia Farma Business Intelligence | "
    "Business Performance Analysis 2020–2023"
)