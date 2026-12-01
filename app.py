import streamlit as st
import pandas as pd

from config import PAGE_TITLE, PAGE_ICON, LAYOUT
from utils.data_loader import load_sales_data
from utils.data_validation import validate_dataset
from utils.data_validation import build_quality_checks
from utils.calculations import calculate_kpis
from utils.aggregations import (
    aggregate_by_period,
    aggregate_by_dimension,
    aggregate_branch_performance,
    aggregate_product_performance,
)
from utils.comparisons import calculate_yoy
from utils.formatters import (
    format_number,
    format_currency,
    format_compact_currency,
    format_percentage,
    format_yoy,
    format_rating,
)
from utils.filtering import apply_filters
from components.filters import render_filters
from components.kpi_cards import render_kpi_cards

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT,
)


# ==========================================
# 2. LOAD DATA
# ==========================================

st.title("Kimia Farma Business Intelligence")
st.caption("Dashboard Development | Data Inspection")

try:
    df = load_sales_data()
    validation = validate_dataset(df)

except Exception as e:
    st.error(f"Gagal memuat dataset: {e}")
    st.stop()


# ==========================================
# 3. DATASET OVERVIEW
# ==========================================

st.header("1. Dataset Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Rows",
    f"{validation['row_count']:,}"
)

col2.metric(
    "Total Columns",
    f"{validation['column_count']:,}"
)

col3.metric(
    "Duplicate Transaction IDs",
    f"{validation['duplicate_transaction_ids']:,}"
)

if validation["is_valid"]:
    st.success("Dataset schema validation passed.")
else:
    st.error("Dataset schema validation failed.")
    st.write("Missing columns:", validation["missing_columns"])


# ==========================================
# 4. COLUMN INFORMATION
# ==========================================

st.header("2. Column Information")

column_df = pd.DataFrame({
    "Column": df.columns,
    "Data Type": df.dtypes.astype(str).values
})

st.dataframe(
    column_df,
    use_container_width=True,
    hide_index=True
)


# ==========================================
# 5. MISSING VALUE INSPECTION
# ==========================================

st.header("3. Missing Value Inspection")

missing_df = (
    df.isna()
    .sum()
    .rename("Missing Values")
    .reset_index()
)

missing_df.columns = ["Column", "Missing Values"]

missing_count = int(missing_df["Missing Values"].sum())

if missing_count == 0:
    st.success("Tidak ditemukan missing values.")
else:
    st.warning(
        f"Ditemukan {missing_count:,} missing values."
    )

    st.dataframe(
        missing_df[missing_df["Missing Values"] > 0],
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# 6. DATA PREVIEW
# ==========================================

st.header("4. Data Preview")

st.dataframe(
    df.head(10),
    use_container_width=True,
    hide_index=True
)


# ==========================================
# 7. NUMERICAL DATA SUMMARY
# ==========================================

st.header("5. Numerical Data Summary")

numeric_df = df.select_dtypes(include="number")

st.dataframe(
    numeric_df.describe().T,
    use_container_width=True
)


# ==========================================
# 8. DATE INSPECTION
# ==========================================

st.header("6. Date Inspection")

st.write(
    "Data type kolom date:",
    str(df["date"].dtype)
)

st.write(
    "Contoh nilai date:",
    df["date"].head(5).tolist()
)

st.write(
    "Jumlah nilai date yang tidak kosong:",
    f"{df['date'].notna().sum():,}"
)

# ==========================================
# 9. DATA QUALITY VALIDATION
# ==========================================

st.header("7. Data Quality Validation")

quality_df = build_quality_checks(df)

passed_checks = (
    quality_df["Status"] == "Passed"
).sum()

total_checks = len(quality_df)

col1, col2 = st.columns(2)

col1.metric(
    "Passed Checks",
    f"{passed_checks}/{total_checks}"
)

col2.metric(
    "Checks Requiring Review",
    f"{total_checks - passed_checks}"
)

if passed_checks == total_checks:
    st.success("All data quality checks passed.")
else:
    st.warning(
        "Terdapat pemeriksaan yang membutuhkan peninjauan."
    )

st.dataframe(
    quality_df,
    use_container_width=True,
    hide_index=True
)

# ==========================================
# 8. KPI CALCULATION TEST
# ==========================================

st.header("8. KPI Calculation Test")

kpis = calculate_kpis(df)

kpi_test_df = pd.DataFrame(
    [
        {
            "KPI": "Nett Sales",
            "Value": kpis["nett_sales"],
        },
        {
            "KPI": "Total Transactions",
            "Value": kpis["total_transactions"],
        },
        {
            "KPI": "Average Transaction Value",
            "Value": kpis["average_transaction_value"],
        },
        {
            "KPI": "Estimated Gross Profit",
            "Value": kpis["estimated_gross_profit"],
        },
        {
            "KPI": "Estimated Gross Profit Margin",
            "Value": kpis["estimated_gross_profit_margin"],
        },
        {
            "KPI": "Average Transaction Rating",
            "Value": kpis["average_transaction_rating"],
        },
        {
            "KPI": "Average Branch Rating",
            "Value": kpis["average_branch_rating"],
        },
        {
            "KPI": "Branch Coverage",
            "Value": kpis["branch_coverage"],
        },
    ]
)

st.dataframe(
    kpi_test_df,
    use_container_width=True,
    hide_index=True
)

# ==========================================
# 9. AGGREGATION TEST
# ==========================================

st.header("9. Aggregation Test")


# 1. Annual Sales
st.subheader("Annual Sales")

annual_df = aggregate_by_period(
    df,
    period_column="year"
)

st.dataframe(
    annual_df,
    use_container_width=True,
    hide_index=True
)


# 2. Monthly Sales
st.subheader("Monthly Sales")

monthly_df = aggregate_by_period(
    df,
    period_column="year_month"
)

st.dataframe(
    monthly_df,
    use_container_width=True,
    hide_index=True
)


# 3. Province Performance
st.subheader("Province Performance")

province_df = aggregate_by_dimension(
    df,
    dimension="provinsi"
)

st.dataframe(
    province_df.head(10),
    use_container_width=True,
    hide_index=True
)


# 4. Product Category Performance
st.subheader("Product Category Performance")

category_df = aggregate_by_dimension(
    df,
    dimension="product_category"
)

st.dataframe(
    category_df.head(10),
    use_container_width=True,
    hide_index=True
)


# 5. Branch Performance
st.subheader("Branch Performance")

branch_df = aggregate_branch_performance(df)

st.dataframe(
    branch_df.head(10),
    use_container_width=True,
    hide_index=True
)


# 6. Product Performance
st.subheader("Product Performance")

product_df = aggregate_product_performance(df)

st.dataframe(
    product_df.head(10),
    use_container_width=True,
    hide_index=True
)

st.header("10. Aggregation Consistency Test")

# 1. Product Price Consistency
st.subheader("Product Price Consistency")

product_price_check = (
    df.groupby("product_id")["price"]
    .nunique()
    .reset_index(name="unique_price_count")
)

inconsistent_products = product_price_check[
    product_price_check["unique_price_count"] > 1
]

st.write(
    "Total unique products:",
    df["product_id"].nunique()
)

st.write(
    "Products with multiple prices:",
    len(inconsistent_products)
)

if len(inconsistent_products) > 0:
    st.warning("Ditemukan produk dengan lebih dari satu harga.")
    st.dataframe(
        inconsistent_products.head(20),
        use_container_width=True
    )
else:
    st.success("Semua produk memiliki satu nilai harga.")


# 2. Aggregation Reconciliation
st.subheader("Aggregation Reconciliation")

original_sales = df["nett_sales"].sum()
original_profit = df["estimated_gross_profit"].sum()
original_transactions = df["transaction_id"].nunique()

annual_sales = aggregate_by_period(
    df,
    period_column="year"
)

reconciled_sales = annual_sales["nett_sales"].sum()
reconciled_profit = annual_sales["estimated_gross_profit"].sum()
reconciled_transactions = annual_sales["total_transactions"].sum()

reconciliation = pd.DataFrame({
    "Metric": [
        "Nett Sales",
        "Estimated Gross Profit",
        "Total Transactions"
    ],
    "Original Dataset": [
        original_sales,
        original_profit,
        original_transactions
    ],
    "Aggregated Result": [
        reconciled_sales,
        reconciled_profit,
        reconciled_transactions
    ]
})

reconciliation["Difference"] = (
    reconciliation["Aggregated Result"]
    - reconciliation["Original Dataset"]
)

st.dataframe(
    reconciliation,
    use_container_width=True
)

st.header("11. Year-over-Year (YoY) Test")

# Test 1: Hanya memilih tahun 2023
current_2023 = df[df["year"] == 2023]

result_2023 = calculate_yoy(
    current_df=current_2023,
    comparison_df=df
)

st.subheader("Test 1 — 2023 vs 2022")
st.write(result_2023)

if result_2023["available"]:
    st.dataframe(
        pd.DataFrame.from_dict(
            result_2023["metrics"],
            orient="index"
        ),
        use_container_width=True
    )


# Test 2: Memilih tahun 2022 dan 2023
current_2022_2023 = df[
    df["year"].isin([2022, 2023])
]

result_multi = calculate_yoy(
    current_df=current_2022_2023,
    comparison_df=df
)

st.subheader("Test 2 — Multiple Years (2022 & 2023)")
st.write(result_multi)


# Test 3: Tidak ada filter tahun
result_all = calculate_yoy(
    current_df=df,
    comparison_df=df
)

st.subheader("Test 3 — No Year Filter")
st.write(result_all)


# Test 4: Memilih tahun 2020
current_2020 = df[df["year"] == 2020]

result_2020 = calculate_yoy(
    current_df=current_2020,
    comparison_df=df
)

st.subheader("Test 4 — 2020 vs 2019")
st.write(result_2020)


# Test 5: Data periode terpilih kosong
empty_df = df[df["year"] == 2019]

result_empty = calculate_yoy(
    current_df=empty_df,
    comparison_df=df
)

st.subheader("Test 5 — Empty Selected Period")
st.write(result_empty)

st.header("12. Formatter Test")

st.subheader("Number Formatting")

st.write("672458 →", format_number(672458))
st.write("477607.806 →", format_number(477607.806, 2))


st.subheader("Currency Formatting")

st.write(
    "Full Currency:",
    format_currency(321171190319)
)

st.write(
    "Compact Currency:",
    format_compact_currency(80117292611)
)


st.subheader("Percentage Formatting")

st.write(
    "Estimated GP Margin:",
    format_percentage(0.284007)
)

st.write(
    "YoY Nett Sales:",
    format_yoy(-0.572303)
)


st.subheader("Rating Formatting")

st.write(
    "Average Branch Rating:",
    format_rating(4.448231)
)


st.subheader("Missing Value Handling")

st.write("None:", format_currency(None))
st.write("NaN:", format_number(float("nan")))


st.header("13. Filter Engine Test")


# Test 1: Tanpa filter apa pun
all_filtered, all_comparison = apply_filters(df)

st.subheader("Test 1 — No Filters")

st.write("Filtered rows:", len(all_filtered))
st.write("Comparison rows:", len(all_comparison))


# Test 2: Hanya tahun 2023
year_filtered, year_comparison = apply_filters(
    df,
    selected_years=[2023]
)

st.subheader("Test 2 — Year 2023")

st.write("Filtered years:", sorted(year_filtered["year"].unique()))
st.write("Filtered rows:", len(year_filtered))
st.write("Comparison years:", sorted(year_comparison["year"].unique()))


# Test 3: Provinsi Jawa Barat
province_filtered, province_comparison = apply_filters(
    df,
    selected_provinces=["Jawa Barat"]
)

st.subheader("Test 3 — Jawa Barat")

st.write("Provinces:", province_filtered["provinsi"].unique())
st.write("Filtered rows:", len(province_filtered))
st.write("Comparison rows:", len(province_comparison))


# Test 4: Tahun 2023 dan Jawa Barat
combined_filtered, combined_comparison = apply_filters(
    df,
    selected_years=[2023],
    selected_provinces=["Jawa Barat"]
)

st.subheader("Test 4 — 2023 and Jawa Barat")

st.write("Filtered years:", sorted(combined_filtered["year"].unique()))
st.write("Filtered provinces:", combined_filtered["provinsi"].unique())
st.write("Filtered rows:", len(combined_filtered))
st.write("Comparison years:", sorted(combined_comparison["year"].unique()))


# Test 5: Rentang diskon
discount_filtered, discount_comparison = apply_filters(
    df,
    discount_range=(0, 0.5)
)

st.subheader("Test 5 — Discount Range 0 to 0.5")

st.write(
    "Minimum discount:",
    discount_filtered["discount_percentage"].min()
)

st.write(
    "Maximum discount:",
    discount_filtered["discount_percentage"].max()
)

st.write("Filtered rows:", len(discount_filtered))


# Test 6: Filter kosong
empty_filtered, empty_comparison = apply_filters(
    df,
    selected_years=[2019]
)

st.subheader("Test 6 — Empty Year")

st.write("Filtered rows:", len(empty_filtered))
st.write("Comparison rows:", len(empty_comparison))


st.header("14. Interactive Sidebar Filter Test")

filtered_df, comparison_df, filter_state = render_filters(df)

st.subheader("Filter Selection")

st.write("Selected filters:")
st.json(filter_state)

st.subheader("Filtered Dataset")

st.write("Filtered rows:", len(filtered_df))
st.write("Comparison rows:", len(comparison_df))

if not filtered_df.empty:
    st.write(
        "Years:",
        sorted(filtered_df["year"].unique().tolist())
    )

    st.write(
        "Provinces:",
        sorted(filtered_df["provinsi"].unique().tolist())
    )

    st.dataframe(filtered_df.head(5))
else:
    st.warning("Tidak ada data untuk kombinasi filter tersebut.")



st.divider()

st.header("15. KPI Cards Test")

render_kpi_cards(
    filtered_df=filtered_df,
    comparison_df=comparison_df,
)