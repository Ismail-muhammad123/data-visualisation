import pandas as pd

def aggregate_data(df: pd.DataFrame, groupby_col: str, value_cols: list[str], agg_func: str) -> pd.DataFrame:
    """
    Aggregates specified value columns by a groupby column using a specified pandas aggregation function.
    """
    if df.empty:
        return df

    # Drop internal metadata column if present
    df_clean = df.copy()
    if "_entry_id" in df_clean.columns:
        df_clean = df_clean.drop(columns=["_entry_id"])

    # Verify columns exist
    if groupby_col not in df_clean.columns:
        return df_clean
    
    # Filter value columns to those present
    valid_val_cols = [c for c in value_cols if c in df_clean.columns]
    if not valid_val_cols:
        return df_clean

    # Standardize agg functions
    agg_func = agg_func.lower().strip()
    if agg_func not in ["sum", "mean", "count", "min", "max", "average"]:
        agg_func = "sum"
    if agg_func == "average":
        agg_func = "mean"

    # Make sure values columns are numeric for math aggregations
    if agg_func in ["sum", "mean", "min", "max"]:
        for col in valid_val_cols:
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')

    # Group by
    try:
        agg_res = df_clean.groupby(groupby_col)[valid_val_cols].agg(agg_func).reset_index()
        return agg_res
    except Exception as e:
        # Return fallback or raise
        raise ValueError(f"Aggregation failed: {str(e)}")

def get_summary_stats(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    """
    Returns simple summary statistics (sum, mean, min, max, count) for numeric columns.
    """
    if df.empty:
        return pd.DataFrame()
        
    df_clean = df.copy()
    valid_cols = [c for c in numeric_cols if c in df_clean.columns]
    if not valid_cols:
        return pd.DataFrame()
        
    for col in valid_cols:
        df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
        
    stats = df_clean[valid_cols].describe().transpose()
    # stats has count, mean, std, min, 25%, 50%, 75%, max
    # Let's add sum as well
    sums = df_clean[valid_cols].sum()
    stats["sum"] = sums
    
    stats = stats.reset_index().rename(columns={"index": "column"})
    return stats
