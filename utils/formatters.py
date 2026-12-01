import math


def _is_missing(value) -> bool:
    """Memeriksa None, NaN, dan nilai non-finite."""
    if value is None:
        return True

    try:
        return not math.isfinite(float(value))
    except (TypeError, ValueError):
        return True


def _format_decimal(value, decimals=2) -> str:
    """
    Mengubah angka menjadi format Indonesia.
    Contoh: 1234.56 -> 1.234,56
    """
    formatted = f"{float(value):,.{decimals}f}"

    return (
        formatted
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def format_number(value, decimals=0) -> str:
    """
    Format angka dengan pemisah ribuan.
    Contoh: 672458 -> 672.458
    """
    if _is_missing(value):
        return "N/A"

    return _format_decimal(value, decimals)


def format_currency(value, decimals=0) -> str:
    """
    Format nilai Rupiah lengkap.
    Contoh: 321171190319 -> Rp321.171.190.319
    """
    if _is_missing(value):
        return "N/A"

    return f"Rp{_format_decimal(value, decimals)}"


def format_compact_currency(value, decimals=2) -> str:
    """
    Format Rupiah dalam satuan ringkas.
    Contoh: 80.117.292.611 -> Rp80,12 miliar
    """
    if _is_missing(value):
        return "N/A"

    value = float(value)
    abs_value = abs(value)

    if abs_value >= 1_000_000_000_000:
        scaled_value = value / 1_000_000_000_000
        unit = "triliun"

    elif abs_value >= 1_000_000_000:
        scaled_value = value / 1_000_000_000
        unit = "miliar"

    elif abs_value >= 1_000_000:
        scaled_value = value / 1_000_000
        unit = "juta"

    elif abs_value >= 1_000:
        scaled_value = value / 1_000
        unit = "ribu"

    else:
        return format_currency(value, decimals)

    return (
        f"Rp{_format_decimal(scaled_value, decimals)} "
        f"{unit}"
    )


def format_percentage(value, decimals=2) -> str:
    """
    Format rasio desimal menjadi persentase.

    Contoh:
    0.284 -> 28,40%
    """
    if _is_missing(value):
        return "N/A"

    percentage = float(value) * 100

    return f"{_format_decimal(percentage, decimals)}%"


def format_yoy(value, decimals=2) -> str:
    """
    Format perubahan YoY.

    Catatan:
    Nilai input sudah dalam satuan persen,
    bukan rasio desimal.

    Contoh:
    -0.5723 -> -0,57%
    """
    if _is_missing(value):
        return "N/A"

    return f"{_format_decimal(value, decimals)}%"


def format_rating(value, decimals=2) -> str:
    """
    Format nilai rating.
    Contoh: 4.4482 -> 4,45 / 5
    """
    if _is_missing(value):
        return "N/A"

    return f"{_format_decimal(value, decimals)} / 5"