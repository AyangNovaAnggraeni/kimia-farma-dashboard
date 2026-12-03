
import pandas as pd


def calculate_yoy(
    current_df: pd.DataFrame,
    comparison_df: pd.DataFrame,
    year_column: str = "year",
) -> dict:
    """
    Membandingkan tahun terbaru yang dipilih
    dengan tahun kalender sebelumnya.

    current_df:
        Data yang sudah menerapkan seluruh filter,
        termasuk filter tahun.

    comparison_df:
        Data yang menerapkan seluruh filter kecuali tahun.
    """

    if current_df.empty:
        return {
            "available": False,
            "reason": "Tidak ada data pada periode terpilih.",
        }

    if year_column not in current_df.columns:
        raise ValueError(
            f"Kolom '{year_column}' tidak ditemukan."
        )

    if year_column not in comparison_df.columns:
        raise ValueError(
            f"Kolom '{year_column}' tidak ditemukan."
        )

    selected_years = current_df[year_column].dropna()

    if selected_years.empty:
        return {
            "available": False,
            "reason": "Tidak ada tahun yang valid.",
        }

    current_year = int(selected_years.max())
    previous_year = current_year - 1

    current_period = current_df[
        current_df[year_column] == current_year
    ]

    previous_period = comparison_df[
        comparison_df[year_column] == previous_year
    ]

    if previous_period.empty:
        return {
            "available": False,
            "current_year": current_year,
            "previous_year": previous_year,
            "reason": (
                f"Data tahun {previous_year} "
                "tidak tersedia untuk dibandingkan."
            ),
        }

    metrics = [
        "nett_sales",
        "estimated_gross_profit",
        "transaction_id",
    ]

    results = {}

    for metric in metrics:

        if metric == "transaction_id":
            current_value = (
                current_period[metric].nunique()
            )
            previous_value = (
                previous_period[metric].nunique()
            )

        else:
            current_value = current_period[metric].sum()
            previous_value = previous_period[metric].sum()

        change = current_value - previous_value

        percentage_change = (
            (change / previous_value) * 100
            if previous_value != 0
            else None
        )

        results[metric] = {
            "current": current_value,
            "previous": previous_value,
            "change": change,
            "percentage_change": percentage_change,
        }

    # 4. Calculate Average Transaction Value (ATV)
    current_atv = (
        current_period["nett_sales"].sum()
        / current_period["transaction_id"].nunique()
        if current_period["transaction_id"].nunique() > 0
        else None
    )

    previous_atv = (
        previous_period["nett_sales"].sum()
        / previous_period["transaction_id"].nunique()
        if previous_period["transaction_id"].nunique() > 0
        else None
    )

    atv_change = (
        current_atv - previous_atv
        if current_atv is not None and previous_atv is not None
        else None
    )

    atv_percentage_change = (
        (atv_change / previous_atv) * 100
        if atv_change is not None and previous_atv != 0
        else None
    )

    results["average_transaction_value"] = {
        "current": current_atv,
        "previous": previous_atv,
        "change": atv_change,
        "percentage_change": atv_percentage_change,
    }

    return {
        "available": True,
        "current_year": current_year,
        "previous_year": previous_year,
        "metrics": results,
    }
