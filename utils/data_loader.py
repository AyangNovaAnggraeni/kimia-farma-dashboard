
import streamlit as st
import pandas as pd

from config import DATA_FILE


@st.cache_data
def load_sales_data() -> pd.DataFrame:

    # 1. Check dataset availability
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_FILE}"
        )

    # 2. Load dataset
    df = pd.read_csv(DATA_FILE, compression="gzip")

    # 3. Standardize date
    df["date"] = pd.to_datetime(
        df["date"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    # Check invalid date values
    invalid_dates = int(df["date"].isna().sum())

    if invalid_dates > 0:
        raise ValueError(
            f"Ditemukan {invalid_dates:,} tanggal yang tidak valid."
        )

    # 4. Standardize branch identifier
    df["branch_id"] = df["branch_id"].astype("string")

    return df
