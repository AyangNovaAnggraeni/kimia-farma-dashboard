import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.filters import render_filters
from components.kpi_cards import render_kpi_cards
from utils.aggregations import (
    aggregate_branch_performance,
    aggregate_by_dimension,
    aggregate_by_period,
)
from pathlib import Path
from utils.data_loader import load_sales_data
from utils.formatters import (
    format_compact_currency,
    format_currency,
    format_number,
    format_percentage,
    format_rating,
    format_yoy,
)

BILLION = 1_000_000_000
MONTH_NAMES = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
]
MONTH_FULL_NAMES = [
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]
MONTH_COLORS = [
    "#2563EB",
    "#14B8A6",
    "#F59E0B",
    "#8B5CF6",
    "#EF4444",
    "#06B6D4",
    "#F97316",
    "#10B981",
    "#EC4899",
    "#6366F1",
    "#84CC16",
    "#A855F7",
]


def aggregate_city_diagnostics(data):
    """Mengelompokkan kota bersama provinsinya untuk membedakan nama kota yang sama."""
    cities = (
        data.dropna(subset=["provinsi", "kota"])
        .groupby(["provinsi", "kota"], as_index=False)
        .agg(
            nett_sales=("nett_sales", "sum"),
            total_transactions=("transaction_id", "nunique"),
            branch_coverage=("branch_id", "nunique"),
            average_transaction_rating=("rating", "mean"),
        )
    )
    cities["average_transaction_value"] = cities["nett_sales"].div(
        cities["total_transactions"].where(cities["total_transactions"].ne(0))
    )
    cities["location_label"] = (
        cities["kota"].astype(str) + " · " + cities["provinsi"].astype(str)
    )
    return cities


def calculate_city_yoy(current_data, comparison_data):
    """Membandingkan tahun terbaru terpilih dengan tahun kalender sebelumnya."""
    current_year = int(current_data["year"].max())
    previous_year = current_year - 1
    current = aggregate_city_diagnostics(current_data[current_data["year"] == current_year])
    previous = aggregate_city_diagnostics(
        comparison_data[comparison_data["year"] == previous_year]
    )
    comparison = current.merge(
        previous[["provinsi", "kota", "nett_sales"]],
        on=["provinsi", "kota"],
        how="outer",
        suffixes=("_current", "_previous"),
        indicator=True,
        validate="one_to_one",
    )
    comparison["location_label"] = (
        comparison["kota"].astype(str) + " · " + comparison["provinsi"].astype(str)
    )
    comparison["status"] = (
        comparison["_merge"]
        .map(
            {
                "left_only": "Data tahun sebelumnya belum tersedia",
                "right_only": "Data tahun terpilih belum tersedia",
                "both": "Dapat dibandingkan",
            }
        )
        .astype(str)
    )
    both_years = comparison["_merge"].eq("both")
    eligible = both_years & comparison["nett_sales_previous"].gt(0)
    comparison.loc[both_years & ~eligible, "status"] = "Penjualan dasar nol atau negatif"
    comparison["change_amount"] = (
        comparison["nett_sales_current"] - comparison["nett_sales_previous"]
    )
    comparison["yoy_percent"] = (
        comparison["change_amount"].div(comparison["nett_sales_previous"].where(eligible)) * 100
    )
    return comparison.drop(columns="_merge"), current_year, previous_year


def show_chart(figure, key, height=350):
    """Menyamakan tampilan grafik dan pemisah angka Indonesia."""
    figure.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=16, r=32, t=36, b=28),
        font=dict(size=12, color="#475569"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        separators=",.",
        hoverlabel=dict(bgcolor="#FFFFFF", font_color="#0F172A"),
    )
    st.plotly_chart(
        figure,
        width="stretch",
        theme=None,
        key=key,
        config={"displaylogo": False},
    )


def annual_chart(annual_data, metric, title, color):
    """Membuat tren tahunan dengan nominal hover dalam rupiah."""
    chart_data = annual_data.copy()
    chart_data["year_label"] = chart_data["year"].astype(int).astype(str)
    chart_data["value_miliar"] = chart_data[metric] / BILLION
    figure = px.line(
        chart_data,
        x="year_label",
        y="value_miliar",
        custom_data=[metric],
        markers=True,
    )
    text_positions = ["top center"] * len(chart_data)
    text_positions[0] = "top right"
    text_positions[-1] = "top left"
    figure.update_traces(
        text=[format_compact_currency(value) for value in chart_data[metric]],
        textposition=text_positions,
        mode="lines+markers+text",
        line=dict(width=3, color=color),
        marker=dict(size=9, color=color, line=dict(width=2, color="#FFFFFF")),
        cliponaxis=False,
        hovertemplate=(
            "<b>Tahun %{x}</b><br>" + title + ": Rp%{customdata[0]:,.0f}<extra></extra>"
        ),
    )
    figure.update_xaxes(
        title="Tahun",
        type="category",
        showgrid=False,
        categoryorder="array",
        categoryarray=chart_data["year_label"].tolist(),
    )
    figure.update_yaxes(
        title=f"{title} (Rp)",
        tickformat=".6~f",
        ticksuffix=" M",
        gridcolor="#E8EDF5",
        zeroline=False,
    )
    figure.update_layout(hovermode="x unified")

    changes = chart_data[metric].pct_change(fill_method=None) * 100
    for index in range(1, len(chart_data)):
        change = changes.iloc[index]
        if pd.notna(change) and abs(change) != float("inf"):
            figure.add_annotation(
                x=index,
                y=chart_data["value_miliar"].iloc[index - 1 : index + 1].mean(),
                text=f"{change:+.2f}%".replace(".", ","),
                showarrow=False,
                yshift=18,
                font=dict(size=11, color="#16A34A" if change >= 0 else "#DC2626"),
                bgcolor="rgba(255,255,255,0.9)",
                borderpad=4,
            )
    return figure


st.set_page_config(
    page_title="Ringkasan Eksekutif | Kimia Farma BI",
    page_icon="💊",
    layout="wide",
)


st.markdown(
    """
    <style>

    /* ==============================
       GLOBAL LAYOUT
    ============================== */
    .block-container {
        max-width: 1480px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    /* ==============================
       SIDEBAR - CORPORATE NAVY
    ============================== */
    [data-testid="stSidebar"] {
        background-color: #123B66;
    }

    /* Sidebar text */
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #FFFFFF;
    }

    /* Sidebar help / tooltip icon */
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] {
        color: #FFFFFF !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {
        fill: none !important;
        stroke: #FFFFFF !important;
    }

    /* Help icon hover */
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"]:hover {
        color: #93C5FD !important;
    }

    /* Sidebar captions and descriptions */
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #CBD5E1;
    }

    /* Sidebar divider */
    [data-testid="stSidebar"] hr {
        border-color: #365575;
    }

    /* Sidebar input and select backgrounds */
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #FFFFFF;
        border-color: #CBD5E1;
    }

    /* Sidebar input text */
    [data-testid="stSidebar"] [data-baseweb="select"] input,
    [data-testid="stSidebar"] [data-baseweb="select"] div {
        color: #123B66;
    }

    /* ==============================
       CHART CONTAINERS
    ============================== */
    .st-key-annual-sales, .st-key-annual-profit,
    .st-key-monthly-sales, .st-key-sales-heatmap,
    .st-key-province-sales, .st-key-branch-category,
    .st-key-city-diagnostics, .st-key-city-yoy-diagnostics,
    .st-key-branch-margin-diagnostics {
        border-radius: 18px;
        box-shadow: 0 4px 18px rgba(15,23,42,0.04);
    }

    /* ==============================
       INSIGHT CARDS
    ============================== */
    .st-key-insight-province {
        border-top: 3px solid #F59E0B;
        border-radius: 16px;
    }

    .st-key-insight-month {
        border-top: 3px solid #8B5CF6;
        border-radius: 16px;
    }

    .st-key-insight-growth {
        border-top: 3px solid #10B981;
        border-radius: 16px;
    }

    .st-key-key-insights [data-testid="stMetricValue"] {
        font-size: clamp(1.35rem, 2vw, 1.9rem);
    }

    /* ==============================
       RESPONSIVE LAYOUT
    ============================== */
    @media (max-width: 1100px) {
        .st-key-performance-overview [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
        }

        .st-key-performance-overview [data-testid="stColumn"] {
            flex: 1 1 calc(50% - 0.5rem);
            max-width: calc(50% - 0.5rem);
            min-width: 0;
        }
    }

    @media (max-width: 900px) {
        .st-key-annual-row [data-testid="stHorizontalBlock"],
        .st-key-regional-row [data-testid="stHorizontalBlock"],
        .st-key-key-insights [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
        }

        .st-key-annual-row [data-testid="stColumn"],
        .st-key-regional-row [data-testid="stColumn"],
        .st-key-key-insights [data-testid="stColumn"] {
            flex: 1 1 100%;
            max-width: 100%;
            min-width: 0;
        }
    }

    @media (max-width: 600px) {
        .st-key-performance-overview [data-testid="stColumn"] {
            flex: 1 1 100%;
            max-width: 100%;
        }
    }

    @media (max-width: 768px) {
        .block-container {
            padding-top: 1.2rem;
        }
    }

    </style>
    """,
    unsafe_allow_html=True,
)


logo_col, title_col = st.columns([1, 8], vertical_alignment="center")

with logo_col:
    st.image(
        "assets/logo.png",
        width=100
    )

with title_col:
    st.markdown(
        """
        <h1 style="color:#123B66; margin-bottom:0;">
            Dashboard Kinerja Kimia Farma
        </h1>
        <p style="color:#64748B; margin-top:4px;">
            BUSINESS INTELLIGENCE · 2020–2023
        </p>
        """,
        unsafe_allow_html=True
    )

st.markdown("### Ringkasan Eksekutif")
st.caption(
    "Ringkasan penjualan, estimasi laba, dan performa wilayah berdasarkan filter aktif."
)

df = load_sales_data()
filtered_df, comparison_df, filter_state = render_filters(df)

selected_years = filter_state["selected_years"] or sorted(df["year"].dropna().unique())
province_scope = ", ".join(filter_state["selected_provinces"]) or "Semua provinsi"
city_scope = ", ".join(filter_state["selected_cities"]) or "Semua kota"
st.caption(
    "Tahun "
    + ", ".join(str(int(year)) for year in sorted(selected_years))
    + " · "
    + province_scope
    + " · "
    + city_scope
)
branch_scope = ", ".join(filter_state["selected_branch_categories"]) or "Semua kategori cabang"
product_scope = (
    ", ".join(filter_state["selected_product_categories"]) or "Semua kategori produk"
)
minimum_discount, maximum_discount = filter_state["discount_range"]
st.caption(
    branch_scope
    + " · "
    + product_scope
    + f" · Diskon {format_number(minimum_discount * 100)}–{format_number(maximum_discount * 100)}%"
)

if filtered_df.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Silakan ubah pilihan pada sidebar.")
    st.stop()

annual_sales = aggregate_by_period(filtered_df, "year")
monthly_totals = aggregate_by_period(filtered_df, "year_month")
province_sales = aggregate_by_dimension(filtered_df, "provinsi")
category_sales = aggregate_by_dimension(filtered_df, "branch_category")

render_kpi_cards(filtered_df, comparison_df, monthly_metrics=monthly_totals)

st.divider()
st.subheader("Kinerja Bisnis Tahunan")
st.caption(
    "Label persen membandingkan titik tahun yang berurutan pada grafik. M berarti miliar rupiah."
)
with st.container(key="annual-row"):
    sales_column, profit_column = st.columns(2, gap="medium")
    with sales_column, st.container(border=True, key="annual-sales", height="stretch"):
        st.markdown("**Penjualan Bersih Tahunan**")
        show_chart(
            annual_chart(annual_sales, "nett_sales", "Penjualan Bersih", "#2563EB"),
            "annual-sales-chart",
        )
    with profit_column, st.container(border=True, key="annual-profit", height="stretch"):
        st.markdown("**Estimasi Laba Kotor Tahunan**")
        show_chart(
            annual_chart(
                annual_sales, "estimated_gross_profit", "Estimasi Laba Kotor", "#10B981"
            ),
            "annual-profit-chart",
        )

monthly_totals["period_date"] = pd.to_datetime(
    monthly_totals["year_month"].astype(str), errors="coerce"
)
monthly_totals["month"] = monthly_totals["period_date"].dt.month
average_monthly_sales = (
    monthly_totals.groupby("month", as_index=False)
    .agg(average_nett_sales=("nett_sales", "mean"))
    .sort_values("month")
)

with st.container(border=True, key="monthly-sales"):
    st.subheader("Rata-rata Penjualan Bersih Bulanan")
    st.caption("Rata-rata total penjualan setiap bulan dari tahun-tahun yang dipilih.")
    if average_monthly_sales.empty:
        st.info("Data penjualan bulanan belum tersedia.")
    else:
        average_monthly_sales["month_name"] = average_monthly_sales["month"].map(
            dict(enumerate(MONTH_NAMES, start=1))
        )
        average_monthly_sales["value_miliar"] = (
            average_monthly_sales["average_nett_sales"] / BILLION
        )

        # 1. Tentukan kategori warna berdasarkan nilai penjualan
        average_monthly_sales["bar_category"] = "Bulan lainnya"

        valid_sales = average_monthly_sales["average_nett_sales"].dropna()

        if valid_sales.nunique() > 1:
            highest_value = valid_sales.max()
            lowest_value = valid_sales.min()

            average_monthly_sales.loc[
                average_monthly_sales["average_nett_sales"] == highest_value,
                "bar_category"
            ] = "Tertinggi"

            average_monthly_sales.loc[
                average_monthly_sales["average_nett_sales"] == lowest_value,
                "bar_category"
            ] = "Terendah"

        # 2. Buat grafik dengan warna berdasarkan kategori
        figure = px.bar(
            average_monthly_sales,
            x="month_name",
            y="value_miliar",
            color="bar_category",
            category_orders={
                "bar_category": [
                    "Tertinggi",
                    "Terendah",
                    "Bulan lainnya"
                ]
            },
            color_discrete_map={
                "Tertinggi": "#16A34A",
                "Terendah": "#DC4545",
                "Bulan lainnya": "#7CA1D6",
            },
            custom_data=["average_nett_sales"],
            text=[
                format_compact_currency(value)
                for value in average_monthly_sales["average_nett_sales"]
            ],
        )

        figure.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{x}</b>"
                "<br>Rata-rata Penjualan Bersih: Rp%{customdata[0]:,.0f}"
                "<extra></extra>"
            ),
        )
        
        figure.update_xaxes(
            title="Bulan", showgrid=False, categoryorder="array", categoryarray=MONTH_NAMES
        )
        figure.update_yaxes(
            title="Rata-rata Penjualan Bersih (Rp)",
            tickformat=".6~f",
            ticksuffix=" M",
            gridcolor="#E8EDF5",
        )
        figure.update_layout(
            showlegend=True,
            legend=dict(
                title=None,
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
            ),
            bargap=0.25,
        )
        show_chart(figure, "monthly-sales-chart", height=380)

with st.container(border=True, key="sales-heatmap"):
    st.subheader("Heatmap Penjualan Bulanan")
    st.caption(
        "Total penjualan per tahun dan bulan dalam miliar rupiah. Kotak kosong menunjukkan bulan tanpa data."
    )
    heatmap_values = (
        filtered_df.groupby(["year", "month"])["nett_sales"]
        .sum()
        .unstack("month")
        .reindex(columns=range(1, 13))
        .sort_index()
    )
    heatmap_text = [
        [format_number(value / BILLION, decimals=2) if pd.notna(value) else "" for value in row]
        for row in heatmap_values.to_numpy()
    ]
    figure = go.Figure(
        go.Heatmap(
            x=MONTH_NAMES,
            y=[str(int(year)) for year in heatmap_values.index],
            z=heatmap_values.to_numpy() / BILLION,
            customdata=heatmap_values.to_numpy(),
            text=heatmap_text,
            texttemplate="%{text}",
            textfont=dict(size=12),
            colorscale="Blues",
            xgap=4,
            ygap=4,
            hoverongaps=False,
            colorbar=dict(title="Rp miliar", tickformat=".6~f", ticksuffix=" M", thickness=12),
            hovertemplate="<b>%{x} %{y}</b><br>Penjualan Bersih: Rp%{customdata:,.0f}<extra></extra>",
        )
    )
    figure.update_xaxes(
        title=None,
        showgrid=False,
        type="category",
        categoryorder="array",
        categoryarray=MONTH_NAMES,
    )
    figure.update_yaxes(title=None, showgrid=False, type="category", autorange="reversed")
    show_chart(figure, "sales-heatmap-chart", height=max(260, 90 + len(heatmap_values) * 48))

st.divider()
with st.container(key="regional-row"):
    province_column, category_column = st.columns([3, 2], gap="medium")
    with province_column, st.container(border=True, key="province-sales", height="stretch"):
        st.subheader("Peringkat Penjualan Provinsi")
        province_rank = st.radio(
            "Peringkat provinsi",
            ["5 Tertinggi", "5 Terendah"],
            horizontal=True,
            key="province_rank",
        )
        province_highest = province_rank == "5 Tertinggi"
        top_provinces = (
            province_sales.sort_values(
                ["nett_sales", "provinsi"], ascending=[not province_highest, True]
            )
            .head(5)
            .copy()
        )
        province_palette = (
            px.colors.qualitative.Bold
            + px.colors.qualitative.Vivid
            + px.colors.qualitative.Safe
        )
        province_colors = {
            province: province_palette[index % len(province_palette)]
            for index, province in enumerate(sorted(df["provinsi"].dropna().unique()))
        }
        top_provinces["value_miliar"] = top_provinces["nett_sales"] / BILLION
        figure = px.bar(
            top_provinces,
            x="value_miliar",
            y="provinsi",
            orientation="h",
            custom_data=["nett_sales", "total_transactions", "branch_coverage"],
            text=[format_compact_currency(value) for value in top_provinces["nett_sales"]],
        )
        figure.update_traces(
            marker_color=top_provinces["provinsi"].map(province_colors),
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>Penjualan Bersih: Rp%{customdata[0]:,.0f}"
                "<br>Transaksi: %{customdata[1]:,.0f}"
                "<br>Cabang tercatat: %{customdata[2]:,.0f}<extra></extra>"
            ),
        )
        figure.update_xaxes(
            title="Penjualan Bersih (Rp)",
            tickformat=".6~f",
            ticksuffix=" M",
            gridcolor="#E8EDF5",
            rangemode="tozero",
            autorangeoptions=dict(
                include=[
                    top_provinces["value_miliar"].min() * 1.28,
                    top_provinces["value_miliar"].max() * 1.28,
                ]
            ),
        )
        figure.update_yaxes(
            title=None,
            showgrid=False,
            categoryorder="array",
            categoryarray=top_provinces["provinsi"].tolist(),
            autorange="reversed",
        )
        figure.update_layout(showlegend=False, bargap=0.3)
        show_chart(figure, "province-sales-chart", height=360)

    with category_column, st.container(border=True, key="branch-category", height="stretch"):
        st.subheader("Kontribusi Penjualan per Kategori Cabang")
        figure = px.pie(
            category_sales,
            names="branch_category",
            values="nett_sales",
            hole=0.58,
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        figure.update_traces(
            textposition="inside",
            texttemplate="%{percent:.1%}",
            marker=dict(line=dict(color="#FFFFFF", width=3)),
            hovertemplate="<b>%{label}</b><br>Penjualan Bersih: Rp%{value:,.0f}<br>Kontribusi: %{percent:.2%}<extra></extra>",
        )
        figure.update_layout(
            legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center"),
            legend_title_text=None,
        )
        show_chart(figure, "branch-category-chart", height=360)

st.divider()
st.subheader("Penelusuran Kinerja Wilayah dan Cabang")
st.caption(
    "Telusuri penjualan bersama jumlah transaksi, cabang, nilai transaksi, dan rating "
    "untuk menentukan bagian yang perlu dievaluasi."
)
city_tab, yoy_tab, margin_tab = st.tabs(
    ["Peringkat Kota", "Penurunan YoY Kota", "Margin Cabang"]
)
city_sales = aggregate_city_diagnostics(filtered_df)

with city_tab, st.container(border=True, key="city-diagnostics"):
    st.markdown("**Peringkat Penjualan Bersih Kota**")
    city_rank = st.radio(
        "Peringkat kota",
        ["5 Tertinggi", "5 Terendah"],
        index=1,
        horizontal=True,
        key="city_rank",
    )
    highest = city_rank == "5 Tertinggi"
    ranked_cities = (
        city_sales.sort_values(
            ["nett_sales", "provinsi", "kota"], ascending=[not highest, True, True]
        )
        .head(5)
        .copy()
    )
    if ranked_cities.empty:
        st.info("Data kota dan provinsi yang tercatat belum tersedia untuk filter ini.")
    else:
        ranked_cities["value_miliar"] = ranked_cities["nett_sales"] / BILLION
        ranked_cities["atv_display"] = ranked_cities["average_transaction_value"].map(
            format_currency
        )
        ranked_cities["rating_display"] = ranked_cities["average_transaction_rating"].map(
            format_rating
        )
        figure = px.bar(
            ranked_cities,
            x="value_miliar",
            y="location_label",
            orientation="h",
            text=[format_compact_currency(value) for value in ranked_cities["nett_sales"]],
            custom_data=[
                "nett_sales",
                "total_transactions",
                "branch_coverage",
                "atv_display",
                "rating_display",
            ],
        )
        figure.update_traces(
            marker_color="#2563EB" if highest else "#D97706",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>Penjualan Bersih: Rp%{customdata[0]:,.0f}"
                "<br>Transaksi: %{customdata[1]:,.0f}"
                "<br>Cabang tercatat: %{customdata[2]:,.0f}"
                "<br>Rata-rata nilai transaksi: %{customdata[3]}"
                "<br>Rating transaksi: %{customdata[4]}<extra></extra>"
            ),
        )
        figure.update_xaxes(
            title="Penjualan Bersih (Rp)",
            tickformat=".6~f",
            ticksuffix=" M",
            rangemode="tozero",
            gridcolor="#E8EDF5",
            autorangeoptions=dict(
                include=[
                    ranked_cities["value_miliar"].min() * 1.28,
                    ranked_cities["value_miliar"].max() * 1.28,
                ]
            ),
        )
        figure.update_yaxes(
            title=None,
            showgrid=False,
            categoryorder="array",
            categoryarray=ranked_cities["location_label"].tolist(),
            autorange="reversed",
        )
        figure.update_layout(showlegend=False, bargap=0.3)
        show_chart(figure, "city-ranking-chart", height=370)
        st.caption(
            "Peringkat menggunakan total penjualan pada seluruh tahun dan filter yang dipilih."
        )

with yoy_tab, st.container(border=True, key="city-yoy-diagnostics"):
    st.markdown("**Peringkat Perubahan Penjualan YoY Kota**")
    yoy_rank = st.radio(
        "Peringkat perubahan YoY kota",
        ["5 Tertinggi", "5 Terendah"],
        index=1,
        horizontal=True,
        key="city_yoy_rank",
    )
    highest_yoy = yoy_rank == "5 Tertinggi"
    st.caption(
        "5 Tertinggi menampilkan perubahan YoY terbesar; "
        "5 Terendah menampilkan perubahan YoY terkecil (penurunan terbesar jika ada)."
    )
    city_yoy, current_year, previous_year = calculate_city_yoy(filtered_df, comparison_df)
    st.caption(
        f"Perbandingan {current_year} terhadap {previous_year}. "
        "YoY memakai tahun terbaru yang dipilih dan tahun kalender sebelumnya, "
        "dengan filter wilayah, kategori, dan diskon yang sama."
    )
    ranked_yoy = (
        city_yoy[city_yoy["yoy_percent"].notna()]
        .sort_values(
            ["yoy_percent", "provinsi", "kota"],
            ascending=[not highest_yoy, True, True],
        )
        .head(5)
        .copy()
    )
    if ranked_yoy.empty:
        st.info("Data YoY kota yang dapat dibandingkan belum tersedia untuk filter ini.")
    else:
        figure = px.bar(
            ranked_yoy,
            x="yoy_percent",
            y="location_label",
            orientation="h",
            text=[format_yoy(value) for value in ranked_yoy["yoy_percent"]],
            custom_data=[
                "nett_sales_current",
                "nett_sales_previous",
                "change_amount",
                "total_transactions",
                "branch_coverage",
            ],
        )
        figure.update_traces(
            marker_color=[
                "#10B981" if value >= 0 else "#DC2626" for value in ranked_yoy["yoy_percent"]
            ],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b>"
                + f"<br>Penjualan {current_year}: Rp%{{customdata[0]:,.0f}}"
                + f"<br>Penjualan {previous_year}: Rp%{{customdata[1]:,.0f}}"
                + "<br>Perubahan nominal: Rp%{customdata[2]:,.0f}"
                "<br>YoY: %{x:.2f}%"
                "<br>Transaksi tahun terpilih: %{customdata[3]:,.0f}"
                "<br>Cabang tahun terpilih: %{customdata[4]:,.0f}<extra></extra>"
            ),
        )
        figure.update_xaxes(
            title="Perubahan Penjualan YoY",
            tickformat=".2~f",
            ticksuffix="%",
            rangemode="tozero",
            gridcolor="#E8EDF5",
            autorangeoptions=dict(
                include=[
                    ranked_yoy["yoy_percent"].min() * 1.28,
                    ranked_yoy["yoy_percent"].max() * 1.28,
                ]
            ),
        )
        figure.update_yaxes(
            title=None,
            showgrid=False,
            categoryorder="array",
            categoryarray=ranked_yoy["location_label"].tolist(),
            autorange="reversed",
        )
        figure.update_layout(showlegend=False, bargap=0.3)
        show_chart(figure, "city-decline-chart", height=370)
    st.caption(
        "Persentase dihitung untuk kota dengan data pada kedua tahun dan penjualan tahun "
        "sebelumnya positif."
    )

with margin_tab, st.container(border=True, key="branch-margin-diagnostics"):
    st.markdown("**Peringkat Margin Estimasi Laba Kotor Cabang**")
    margin_rank = st.radio(
        "Peringkat margin cabang",
        ["5 Tertinggi", "5 Terendah"],
        index=1,
        horizontal=True,
        key="branch_margin_rank",
    )
    highest = margin_rank == "5 Tertinggi"
    branch_sales = aggregate_branch_performance(filtered_df)
    eligible_branches = branch_sales[branch_sales["nett_sales"].gt(0)]
    ranked_branches = (
        eligible_branches.sort_values(
            ["estimated_gross_profit_margin", "branch_id"], ascending=[not highest, True]
        )
        .head(5)
        .copy()
    )
    if ranked_branches.empty:
        st.info("Belum ada cabang dengan penjualan bersih positif untuk menghitung margin.")
    else:
        ranked_branches["margin_percent"] = (
            ranked_branches["estimated_gross_profit_margin"] * 100
        )
        ranked_branches["rating_display"] = ranked_branches["rating_branch"].map(format_rating)
        ranked_branches["branch_label"] = (
            "Cabang "
            + ranked_branches["branch_id"].astype(str)
            + " · "
            + ranked_branches["kota"].fillna("Kota belum tercatat").astype(str)
        )
        figure = px.bar(
            ranked_branches,
            x="margin_percent",
            y="branch_label",
            orientation="h",
            text=[
                format_percentage(value)
                for value in ranked_branches["estimated_gross_profit_margin"]
            ],
            custom_data=[
                "branch_name",
                "provinsi",
                "nett_sales",
                "estimated_gross_profit",
                "total_transactions",
                "rating_display",
            ],
        )
        figure.update_traces(
            marker_color="#10B981" if highest else "#D97706",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>%{y} · %{customdata[1]}"
                "<br>Margin estimasi laba kotor: %{x:.2f}%"
                "<br>Penjualan Bersih: Rp%{customdata[2]:,.0f}"
                "<br>Estimasi Laba Kotor: Rp%{customdata[3]:,.0f}"
                "<br>Transaksi: %{customdata[4]:,.0f}"
                "<br>Rating cabang: %{customdata[5]}<extra></extra>"
            ),
        )
        figure.update_xaxes(
            title="Margin Estimasi Laba Kotor",
            tickformat=".2~f",
            ticksuffix="%",
            rangemode="tozero",
            gridcolor="#E8EDF5",
            autorangeoptions=dict(
                include=[
                    ranked_branches["margin_percent"].min() * 1.28,
                    ranked_branches["margin_percent"].max() * 1.28,
                ]
            ),
        )
        figure.update_yaxes(
            title=None,
            showgrid=False,
            categoryorder="array",
            categoryarray=ranked_branches["branch_label"].tolist(),
            autorange="reversed",
        )
        figure.update_layout(showlegend=False, bargap=0.3)
        show_chart(figure, "branch-margin-chart", height=370)
    st.caption(
        "Margin dihitung dari total estimasi laba kotor dibagi total penjualan bersih "
        "pada periode terpilih, untuk cabang dengan penjualan bersih positif."
    )


st.divider()
st.subheader("Temuan Utama")
with st.container(key="key-insights"):
    insight_columns = st.columns(3, gap="medium")
    total_sales = province_sales["nett_sales"].sum()
    top_province = province_sales.iloc[0]
    province_contribution = (
        top_province["nett_sales"] / total_sales * 100 if total_sales != 0 else 0
    )
    with insight_columns[0], st.container(
        border=True, key="insight-province", height="stretch"
    ):
        st.markdown("**Provinsi dengan Penjualan Terbesar**")
        st.metric(
            str(top_province["provinsi"]), format_compact_currency(top_province["nett_sales"])
        )
        st.caption(
            f"Kontribusi terhadap total penjualan {format_number(province_contribution, 2)}%."
        )

    with insight_columns[1], st.container(border=True, key="insight-month", height="stretch"):
        st.markdown("**Bulan dengan Penjualan Tertinggi**")
        if average_monthly_sales.empty:
            st.info("Data penjualan bulanan belum tersedia.")
        else:
            best_month = average_monthly_sales.loc[
                average_monthly_sales["average_nett_sales"].idxmax()
            ]
            st.metric(
                MONTH_FULL_NAMES[int(best_month["month"]) - 1],
                format_compact_currency(best_month["average_nett_sales"]),
            )
            st.caption("Bulan dengan rata-rata penjualan tertinggi pada tahun terpilih.")

    with insight_columns[2], st.container(border=True, key="insight-growth", height="stretch"):
        st.markdown("**Pertumbuhan Penjualan Periode**")
        first_year, last_year = annual_sales.iloc[0], annual_sales.iloc[-1]
        if len(annual_sales) >= 2 and first_year["nett_sales"] != 0:
            growth = (
                (last_year["nett_sales"] - first_year["nett_sales"])
                / first_year["nett_sales"]
                * 100
            )
            st.metric(
                f"{int(first_year['year'])} hingga {int(last_year['year'])}",
                f"{growth:+.2f}%".replace(".", ","),
            )
            st.caption("Perubahan penjualan antara tahun pertama dan terakhir yang dipilih.")
        else:
            st.metric("Pertumbuhan periode", "—")
            st.caption(
                "Pilih setidaknya dua tahun dengan penjualan awal yang dapat dibandingkan."
            )

    with st.expander("Detail temuan tahunan dan kategori cabang"):
        best_column, lowest_column, leading_column = st.columns(3)
        highest_year = annual_sales.loc[annual_sales["nett_sales"].idxmax()]
        lowest_year = annual_sales.loc[annual_sales["nett_sales"].idxmin()]
        with best_column:
            st.markdown("**Tahun dengan Penjualan Tertinggi**")
            st.metric("Penjualan Tertinggi", str(int(highest_year["year"])))
            st.caption(
                f"Total penjualan bersih {format_compact_currency(highest_year['nett_sales'])}."
            )
        with lowest_column:
            st.markdown("**Tahun dengan Penjualan Terendah**")
            st.metric("Penjualan Terendah", str(int(lowest_year["year"])))
            st.caption(
                f"Total penjualan bersih {format_compact_currency(lowest_year['nett_sales'])}."
            )
        with leading_column:
            top_category = category_sales.iloc[0]
            category_total = category_sales["nett_sales"].sum()
            contribution = (
                top_category["nett_sales"] / category_total * 100 if category_total != 0 else 0
            )
            st.markdown("**Kategori Cabang Unggulan**")
            st.metric(
                str(top_category["branch_category"]),
                format_compact_currency(top_category["nett_sales"]),
            )
            st.caption(
                f"Kontribusi terhadap total penjualan {format_number(contribution, 2)}%."
            )

st.caption("Dasbor Kinerja Kimia Farma · Analisis Kinerja Bisnis 2020–2023")



