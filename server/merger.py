import pandas as pd

def merge_tables_column_wise(df_a: pd.DataFrame, df_b: pd.DataFrame, join_key: str, how: str = "outer", suffix_a: str = "_A", suffix_b: str = "_B") -> pd.DataFrame:
    """
    Combines two DataFrames column-wise (JOIN) on a shared key column.
    """
    if df_a.empty and df_b.empty:
        return pd.DataFrame()
    if df_a.empty:
        return df_b
    if df_b.empty:
        return df_a

    # Clean dataframes from internal ID columns
    df_a_clean = df_a.copy()
    if "_entry_id" in df_a_clean.columns:
        df_a_clean = df_a_clean.drop(columns=["_entry_id"])
        
    df_b_clean = df_b.copy()
    if "_entry_id" in df_b_clean.columns:
        df_b_clean = df_b_clean.drop(columns=["_entry_id"])

    # Ensure join key is in both DataFrames
    if join_key not in df_a_clean.columns or join_key not in df_b_clean.columns:
        raise ValueError(f"Join key '{join_key}' must exist in both tables.")

    # Perform pandas merge
    try:
        merged_df = pd.merge(df_a_clean, df_b_clean, on=join_key, how=how, suffixes=(suffix_a, suffix_b))
        return merged_df
    except Exception as e:
        raise ValueError(f"Column-wise merge failed: {str(e)}")

def merge_tables_row_wise(df_list: list[pd.DataFrame], table_names: list[str] = None) -> pd.DataFrame:
    """
    Combines multiple DataFrames row-wise (CONCAT). Optionally adds a '_source_table' column.
    """
    clean_dfs = []
    
    for i, df in enumerate(df_list):
        if df.empty:
            continue
        df_clean = df.copy()
        if "_entry_id" in df_clean.columns:
            df_clean = df_clean.drop(columns=["_entry_id"])
            
        if table_names and i < len(table_names):
            df_clean["_source_table"] = table_names[i]
        else:
            df_clean["_source_table"] = f"Table_{i+1}"
            
        clean_dfs.append(df_clean)
        
    if not clean_dfs:
        return pd.DataFrame()
        
    try:
        # pd.concat handles mismatched columns by placing NaN for missing values
        concat_df = pd.concat(clean_dfs, axis=0, ignore_index=True)
        return concat_df
    except Exception as e:
        raise ValueError(f"Row-wise concatenation failed: {str(e)}")
