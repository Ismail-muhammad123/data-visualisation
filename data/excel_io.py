import os
import pandas as pd
from sqlalchemy.orm import Session
from .models import TableDefinition, ColumnDefinition
from .repository import get_entries_as_df, add_entry
from .schema_manager import get_table_by_id, validate_record

EXPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

def export_table_to_excel(db: Session, table_id: int, file_path: str = None) -> str:
    table = get_table_by_id(db, table_id)
    if not table:
        raise ValueError("Table not found.")
        
    df = get_entries_as_df(db, table_id)
    # Drop the internal ID column for a clean user sheet
    if "_entry_id" in df.columns:
        df = df.drop(columns=["_entry_id"])
        
    if not file_path:
        file_path = os.path.join(EXPORT_DIR, f"{table.name}_export.xlsx")
        
    # Write to Excel
    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=table.name[:30], index=False) # Excel sheet names are capped at 31 chars
        
    return file_path

def import_table_from_excel(db: Session, table_id: int, file_path: str) -> dict:
    table = get_table_by_id(db, table_id)
    if not table:
        raise ValueError("Table not found.")
        
    # Read the excel file
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        raise ValueError(f"Failed to read Excel file: {str(e)}")
        
    columns = db.query(ColumnDefinition).filter(ColumnDefinition.table_id == table_id).all()
    col_names = [col.name for col in columns]
    
    # Check if all schema columns are present in the excel file
    missing_cols = [c for c in col_names if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Excel file is missing required columns: {', '.join(missing_cols)}")
        
    success_count = 0
    errors = []
    
    # Process each row
    for index, row in df.iterrows():
        # Convert pd.Series row to a clean python dictionary
        record_data = {}
        for col in columns:
            val = row[col.name]
            # pandas puts nan for empty values, which we map to None
            if pd.isna(val):
                record_data[col.name] = None
            else:
                record_data[col.name] = val
                
        try:
            add_entry(db, table_id, record_data)
            success_count += 1
        except Exception as e:
            errors.append(f"Row {index + 2}: {str(e)}")
            
    return {
        "success_count": success_count,
        "total_rows": len(df),
        "errors": errors
    }
