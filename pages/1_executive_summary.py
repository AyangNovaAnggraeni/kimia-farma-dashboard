import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.filters import render_filters
from components.kpi_cards import render_kpi_cards
from utils.aggregations import aggregate_by_dimension, aggregate_by_period
from utils.data_loader import load_sales_data
from utils.formatters import format_compact_currency, format_number

BILLION = 1_000_000_000
MONTH_NAMES = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]
MONTH_FULL_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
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
    page_title="Executive Summary | Kimia Farma BI",
    page_icon="💊",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1480px; padding-top: 2rem; padding-bottom: 2rem;}
    .st-key-annual-sales, .st-key-annual-profit,
    .st-key-monthly-sales, .st-key-sales-heatmap,
    .st-key-province-sales, .st-key-branch-category {
        border-radius: 18px;
        box-shadow: 0 4px 18px rgba(15,23,42,0.04);
    }
    .st-key-insight-province {border-top: 3px solid #F59E0B; border-radius: 16px;}
    .st-key-insight-month {border-top: 3px solid #8B5CF6; border-radius: 16px;}
    .st-key-insight-growth {border-top: 3px solid #10B981; border-radius: 16px;}
    .st-key-key-insights [data-testid="stMetricValue"] {
        font-size: clamp(1.35rem, 2vw, 1.9rem);
    }
    @media (max-width: 768px) {
        .block-container {padding-top: 1.2rem;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Kimia Farma Business Intelligence")
st.markdown("**Executive Summary**")
st.caption("Ringkasan penjualan, estimasi laba, dan performa wilayah berdasarkan filter aktif.")

df = load_sales_data()
filtered_df, comparison_df, filter_state = render_filters(df)

selected_years = filter_state["selected_years"] or sorted(df["year"].dropna().unique())
province_scope = ", ".join(filter_state["selected_provinces"]) or "Semua provinsi"
city_scope = ", ".join(filter_state["selected_cities"]) or "Semua kota"
st.caption(
    "Tahun "
    + ", ".join(str(int(year)) for year in selected_years)
    + " · "
    + province_scope
    + " · "
    + city_scope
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
st.subheader("Annual Business Performance")
st.caption(
    "Label persen membandingkan titik tahun yang berurutan pada grafik. M berarti miliar rupiah."
)
sales_column, profit_column = st.columns(2, gap="medium")
with sales_column, st.container(border=True, key="annual-sales"):
    st.markdown("**Annual Nett Sales**")
    show_chart(
        annual_chart(annual_sales, "nett_sales", "Nett Sales", "#2563EB"),
        "annual-sales-chart",
    )
with profit_column, st.container(border=True, key="annual-profit"):
    st.markdown("**Annual Estimated Gross Profit**")
    show_chart(
        annual_chart(
            annual_sales, "estimated_gross_profit", "Estimated Gross Profit", "#10B981"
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
    st.subheader("Average Monthly Nett Sales")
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
        figure = px.bar(
            average_monthly_sales,
            x="month_name",
            y="value_miliar",
            custom_data=["average_nett_sales"],
            text=[
                format_compact_currency(value)
                for value in average_monthly_sales["average_nett_sales"]
            ],
        )
        figure.update_traces(
            marker_color=[
                MONTH_COLORS[int(month) - 1] for month in average_monthly_sales["month"]
            ],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>Average Nett Sales: Rp%{customdata[0]:,.0f}<extra></extra>",
        )
        figure.update_xaxes(
            title="Bulan", showgrid=False, categoryorder="array", categoryarray=MONTH_NAMES
        )
        figure.update_yaxes(
            title="Average Nett Sales (Rp)",
            tickformat=".6~f",
            ticksuffix=" M",
            gridcolor="#E8EDF5",
        )
        figure.update_layout(showlegend=False, bargap=0.25)
        show_chart(figure, "monthly-sales-chart", height=360)

with st.container(border=True, key="sales-heatmap"):
    st.subheader("Monthly Sales Heatmap")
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
            hovertemplate="<b>%{x} %{y}</b><br>Nett Sales: Rp%{customdata:,.0f}<extra></extra>",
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
province_column, category_column = st.columns([3, 2], gap="medium")
with province_column, st.container(border=True, key="province-sales"):
    st.subheader("Top 5 Provinces by Nett Sales")
    top_provinces = province_sales.head(5).sort_values("nett_sales", ascending=True).copy()
    province_palette = px.colors.qualitative.Dark24 + px.colors.qualitative.Light24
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
        custom_data=["nett_sales"],
        text=[format_compact_currency(value) for value in top_provinces["nett_sales"]],
    )
    figure.update_traces(
        marker_color=top_provinces["provinsi"].map(province_colors),
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Nett Sales: Rp%{customdata[0]:,.0f}<extra></extra>",
    )
    figure.update_xaxes(
        title="Nett Sales (Rp)",
        tickformat=".6~f",
        ticksuffix=" M",
        gridcolor="#E8EDF5",
        rangemode="tozero",
        autorangeoptions=dict(include=top_provinces["value_miliar"].max() * 1.28),
    )
    figure.update_yaxes(title=None, showgrid=False, categoryorder="total ascending")
    figure.update_layout(showlegend=False, bargap=0.3)
    show_chart(figure, "province-sales-chart", height=360)

with category_column, st.container(border=True, key="branch-category"):
    st.subheader("Sales Contribution by Branch Category")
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
        hovertemplate="<b>%{label}</b><br>Nett Sales: Rp%{value:,.0f}<br>Contribution: %{percent:.2%}<extra></extra>",
    )
    figure.update_layout(
        legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center"), legend_title_text=None
    )
    show_chart(figure, "branch-category-chart", height=360)

st.divider()
st.subheader("Key Business Insights")
with st.container(key="key-insights"):
    insight_columns = st.columns(3, gap="medium")
    total_sales = province_sales["nett_sales"].sum()
    top_province = province_sales.iloc[0]
    province_contribution = (
        top_province["nett_sales"] / total_sales * 100 if total_sales != 0 else 0
    )
    with insight_columns[0], st.container(border=True, key="insight-province"):
        st.markdown("**Top Performing Province**")
        st.metric(
            str(top_province["provinsi"]), format_compact_currency(top_province["nett_sales"])
        )
        st.caption(
            f"Kontribusi terhadap total penjualan {format_number(province_contribution, 2)}%."
        )

    with insight_columns[1], st.container(border=True, key="insight-month"):
        st.markdown("**Best Performing Month**")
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

    with insight_columns[2], st.container(border=True, key="insight-growth"):
        st.markdown("**Overall Sales Growth**")
        first_year, last_year = annual_sales.iloc[0], annual_sales.iloc[-1]
        if len(annual_sales) >= 2 and first_year["nett_sales"] != 0:
            growth = (
                (last_year["nett_sales"] - first_year["nett_sales"])
                / first_year["nett_sales"]
                * 100
            )
            st.metric(
                f"{int(first_year['year'])} to {int(last_year['year'])}", f"{growth:+.2f}%"
            )
            st.caption("Perubahan penjualan antara tahun pertama dan terakhir yang dipilih.")
        else:
            st.metric("Pertumbuhan periode", "—")
            st.caption(
                "Pilih setidaknya dua tahun dengan penjualan awal yang dapat dibandingkan."
            )

    with st.expander("Detail insight tahunan dan kategori cabang"):
        best_column, lowest_column, leading_column = st.columns(3)
        highest_year = annual_sales.loc[annual_sales["nett_sales"].idxmax()]
        lowest_year = annual_sales.loc[annual_sales["nett_sales"].idxmin()]
        with best_column:
            st.markdown("**Best Performing Year**")
            st.metric("Highest Nett Sales", str(int(highest_year["year"])))
            st.caption(
                f"Total nett sales {format_compact_currency(highest_year['nett_sales'])}."
            )
        with lowest_column:
            st.markdown("**Lowest Performing Year**")
            st.metric("Lowest Nett Sales", str(int(lowest_year["year"])))
            st.caption(
                f"Total nett sales {format_compact_currency(lowest_year['nett_sales'])}."
            )
        with leading_column:
            top_category = category_sales.iloc[0]
            category_total = category_sales["nett_sales"].sum()
            contribution = (
                top_category["nett_sales"] / category_total * 100 if category_total != 0 else 0
            )
            st.markdown("**Leading Branch Category**")
            st.metric(
                str(top_category["branch_category"]),
                format_compact_currency(top_category["nett_sales"]),
            )
            st.caption(f"Kontribusi terhadap total penjualan {contribution:.2f}%.")

st.caption("Kimia Farma Business Intelligence · Business Performance Analysis 2020–2023")