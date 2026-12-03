
from pathlib import Path

# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent

DATA_DIR = PROJECT_DIR / "data"
ASSETS_DIR = PROJECT_DIR / "assets"
DOCS_DIR = PROJECT_DIR / "docs"

DATA_FILE = DATA_DIR / "kf_analisis_penjualan_derived.csv.gz"
LOGO_FILE = ASSETS_DIR / "logo.png"
STYLE_FILE = ASSETS_DIR / "styles.css"

# ==========================================
# DASHBOARD CONFIGURATION
# ==========================================

PAGE_TITLE = "Kimia Farma Business Intelligence"
PAGE_ICON = "💊"
LAYOUT = "wide"

DASHBOARD_TITLE = "Kimia Farma Business Intelligence"
DASHBOARD_SUBTITLE = "Business Performance Analysis | 2020–2023"

# ==========================================
# DATA CONFIGURATION
# ==========================================

EXPECTED_COLUMNS = [
    "transaction_id",
    "date",
    "branch_id",
    "customer_name",
    "product_id",
    "price",
    "discount_percentage",
    "rating",
    "branch_category",
    "branch_name",
    "kota",
    "provinsi",
    "rating_branch",
    "product_name",
    "product_category",
    "nett_sales",
    "gross_profit_percentage",
    "estimated_gross_profit",
    "year",
    "month",
    "year_month",
]
