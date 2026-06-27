import pandas as pd
import numpy as np

def compute_kpis(df: pd.DataFrame, numeric_col: str) -> dict:
    """
    Computes key financial indicators for a given numeric column.
    """
    kpis = {
        "total": 0.0,
        "average": 0.0,
        "min": 0.0,
        "max": 0.0,
        "count": 0,
        "formatted_total": "$0.00",
        "formatted_average": "$0.00",
        "trend_message": "No trend data available."
    }

    if df.empty or numeric_col not in df.columns:
        return kpis

    # Convert to numeric
    series = pd.to_numeric(df[numeric_col], errors='coerce').dropna()
    if series.empty:
        return kpis

    total = float(series.sum())
    average = float(series.mean())
    minimum = float(series.min())
    maximum = float(series.max())
    count = int(series.count())

    kpis.update({
        "total": total,
        "average": average,
        "min": minimum,
        "max": maximum,
        "count": count,
        "formatted_total": format_currency(total),
        "formatted_average": format_currency(average)
    })

    # Try to compute trend if dates are present
    # Look for common date column names
    date_cols = [c for c in df.columns if c.lower() in ["date", "timestamp", "created_at", "month", "year"]]
    if date_cols and len(series) > 1:
        date_col = date_cols[0]
        # Sort by date and calculate MOM change
        try:
            temp_df = df[[date_col, numeric_col]].copy()
            temp_df[numeric_col] = pd.to_numeric(temp_df[numeric_col], errors='coerce')
            temp_df[date_col] = pd.to_datetime(temp_df[date_col], errors='coerce')
            temp_df = temp_df.dropna().sort_values(by=date_col)
            
            if len(temp_df) >= 2:
                # Calculate change between first half and second half, or last two entries
                last_val = temp_df.iloc[-1][numeric_col]
                prev_val = temp_df.iloc[-2][numeric_col]
                if prev_val != 0:
                    pct_change = ((last_val - prev_val) / abs(prev_val)) * 100
                    trend_dir = "increase" if pct_change >= 0 else "decrease"
                    kpis["trend_message"] = f"{pct_change:+.1f}% Mom {trend_dir} (last vs previous)"
                else:
                    kpis["trend_message"] = "Previous period was 0.00."
        except Exception:
            pass  # Fail silently if date parsing fails

    return kpis

def format_currency(value: float) -> str:
    """Formats a float as standard USD currency."""
    if value >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    elif value >= 1_000:
        return f"${value / 1_000:.1f}k"
    elif value < 0:
        return f"-${abs(value):.2f}"
    else:
        return f"${value:.2f}"
