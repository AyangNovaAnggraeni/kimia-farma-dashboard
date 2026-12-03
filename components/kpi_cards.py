import pandas as pd
import streamlit as st

from utils.aggregations import aggregate_by_period
from utils.calculations import calculate_kpis
from utils.comparisons import calculate_yoy
from utils.formatters import (
    format_compact_currency,
    format_currency,
    format_number,
    format_percentage,
    format_rating,
    format_yoy,
)


def _get_yoy_delta(yoy_result: dict, metric_name: str):
    """Mengambil perubahan tahun terbaru terhadap tahun kalender sebelumnya."""
    if not yoy_result.get("available", False):
        return None

    metric_result = yoy_result["metrics"].get(metric_name)
    if metric_result is None:
        return None

    percentage_change = metric_result.get("percentage_change")
    if percentage_change is None:
        return None

    formatted = format_yoy(percentage_change)
    if percentage_change > 0:
        formatted = f"+{formatted}"
    return f"{formatted} YoY"


def render_kpi_cards(
    filtered_df: pd.DataFrame,
    comparison_df: pd.DataFrame,
    monthly_metrics: pd.DataFrame | None = None,
):
    """Menampilkan delapan KPI dan tren bulanan sesuai filter aktif."""
    st.subheader("Ringkasan Kinerja Bisnis")
    if filtered_df.empty:
        st.warning("Tidak ada data untuk kombinasi filter yang dipilih.")
        return

    kpis = calculate_kpis(filtered_df)
    yoy_result = calculate_yoy(filtered_df, comparison_df)
    if monthly_metrics is None:
        monthly_metrics = aggregate_by_period(filtered_df, "year_month")

    st.markdown(
        """
        <style>
        .st-key-performance-overview [data-testid="stMetricValue"] {
            font-size: clamp(1.3rem, 1.8vw, 1.85rem);
            letter-spacing: -0.03em;
        }
        .st-key-performance-overview [data-testid="stMetricLabel"] {
            min-height: 2.6rem;
        }
        .st-key-kpi-sales, .st-key-kpi-transactions,
        .st-key-kpi-atv, .st-key-kpi-profit {
            border-radius: 16px;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
        }
        .st-key-kpi-sales {border-top: 4px solid #2563EB; background: rgba(37,99,235,0.035);}
        .st-key-kpi-transactions {border-top: 4px solid #8B5CF6; background: rgba(139,92,246,0.035);}
        .st-key-kpi-atv {border-top: 4px solid #F59E0B; background: rgba(245,158,11,0.035);}
        .st-key-kpi-profit {border-top: 4px solid #10B981; background: rgba(16,185,129,0.035);}
        </style>
        """,
        unsafe_allow_html=True,
    )

    primary_metrics = [
        {
            "key": "sales",
            "label": "Penjualan Bersih",
            "value": format_compact_currency(kpis["nett_sales"]),
            "delta": _get_yoy_delta(yoy_result, "nett_sales"),
            "trend": "nett_sales",
            "help": "Total penjualan bersih berdasarkan filter aktif.",
        },
        {
            "key": "transactions",
            "label": "Jumlah Transaksi",
            "value": format_number(kpis["total_transactions"]),
            "delta": _get_yoy_delta(yoy_result, "transaction_id"),
            "trend": "total_transactions",
            "help": "Jumlah transaksi unik berdasarkan filter aktif.",
        },
        {
            "key": "atv",
            "label": "Rata-rata Nilai Transaksi",
            "value": format_currency(kpis["average_transaction_value"]),
            "delta": _get_yoy_delta(
                yoy_result,
                "average_transaction_value"
            ),
            "trend": "average_transaction_value",
            "help": "Penjualan bersih dibagi jumlah transaksi unik.",
        },
        {
            "key": "profit",
            "label": "Estimasi Laba Kotor",
            "value": format_compact_currency(kpis["estimated_gross_profit"]),
            "delta": _get_yoy_delta(yoy_result, "estimated_gross_profit"),
            "trend": "estimated_gross_profit",
            "help": "Estimasi laba kotor berdasarkan margin pada dataset.",
        },
    ]

    secondary_metrics = [
        (
            "Margin Estimasi Laba Kotor",
            format_percentage(kpis["estimated_gross_profit_margin"]),
            "Estimasi laba kotor dibagi penjualan bersih.",
        ),
        (
            "Rata-rata Rating Transaksi",
            format_rating(kpis["average_transaction_rating"]),
            "Rata-rata rating transaksi pada data terfilter.",
        ),
        (
            "Rata-rata Rating Cabang",
            format_rating(kpis["average_branch_rating"]),
            "Rata-rata rating unik per cabang pada data terfilter.",
        ),
        (
            "Cabang Unik Tercatat",
            format_number(kpis["branch_coverage"]),
            "Jumlah branch_id unik berdasarkan filter aktif.",
        ),
    ]

    with st.container(key="performance-overview"):
        for column, metric in zip(st.columns(4, gap="small"), primary_metrics):
            with column, st.container(
                border=True, key=f"kpi-{metric['key']}", height="stretch"
            ):
                trend_values = (
                    monthly_metrics[metric["trend"]]
                    .replace([float("inf"), -float("inf")], float("nan"))
                    .tolist()
                )
                st.metric(
                    label=metric["label"],
                    value=metric["value"],
                    delta=metric["delta"],
                    help=metric["help"],
                    chart_data=trend_values,
                    chart_type="area",
                    height="stretch",
                )

        for column, (label, value, help_text) in zip(
            st.columns(4, gap="small"), secondary_metrics
        ):
            with column:
                st.metric(label, value, help=help_text, border=True, height="stretch")

    if not monthly_metrics.empty:
        st.caption(
            "Grafik mini menunjukkan tren bulanan dari "
            f"{monthly_metrics['year_month'].iloc[0]} hingga "
            f"{monthly_metrics['year_month'].iloc[-1]}."
        )

    if yoy_result.get("available", False):
        st.caption(
            f"YoY membandingkan {yoy_result['current_year']} dengan "
            f"{yoy_result['previous_year']} menggunakan filter wilayah dan kategori yang aktif."
        )
    else:
        st.caption(f"Perbandingan YoY belum tersedia. {yoy_result.get('reason', '')}")



