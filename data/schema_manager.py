from sqlalchemy.orm import Session
from .models import TableDefinition, ColumnDefinition
import re

def create_table(db: Session, name: str, description: str = "") -> TableDefinition:
    # Clean the name to be database-safe / identifier-safe
    safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', name.strip())
    if not safe_name:
        raise ValueError("Table name must contain alphanumeric characters or underscores.")
    
    table = TableDefinition(name=safe_name, description=description)
    db.add(table)
    db.commit()
    db.refresh(table)
    return table

def delete_table(db: Session, table_id: int):
    table = db.query(TableDefinition).filter(TableDefinition.id == table_id).first()
    if table:
        db.delete(table)
        db.commit()
        return True
    return False

def get_tables(db: Session):
    return db.query(TableDefinition).all()

def get_table_by_id(db: Session, table_id: int) -> TableDefinition:
    return db.query(TableDefinition).filter(TableDefinition.id == table_id).first()

def get_table_by_name(db: Session, name: str) -> TableDefinition:
    return db.query(TableDefinition).filter(TableDefinition.name == name).first()

def add_column(db: Session, table_id: int, name: str, dtype: str, is_nullable: bool = True, default_value: str = None) -> ColumnDefinition:
    safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', name.strip())
    if not safe_name:
        raise ValueError("Column name must contain alphanumeric characters or underscores.")
    
    # Check if table exists
    table = get_table_by_id(db, table_id)
    if not table:
        raise ValueError("Table does not exist.")
    
    # Check if column name already exists for this table
    existing = db.query(ColumnDefinition).filter(
        ColumnDefinition.table_id == table_id,
        ColumnDefinition.name == safe_name
    ).first()
    if existing:
        raise ValueError(f"Column '{safe_name}' already exists in table '{table.name}'.")

    if dtype not in ["string", "integer", "float", "boolean"]:
        raise ValueError(f"Unsupported data type: {dtype}")

    col = ColumnDefinition(
        table_id=table_id,
        name=safe_name,
        dtype=dtype,
        is_nullable=is_nullable,
        default_value=default_value
    )
    db.add(col)
    db.commit()
    db.refresh(col)
    return col

def remove_column(db: Session, column_id: int):
    col = db.query(ColumnDefinition).filter(ColumnDefinition.id == column_id).first()
    if col:
        db.delete(col)
        db.commit()
        return True
    return False

def validate_and_cast(val, dtype: str, is_nullable: bool, default_val: str = None):
    # Handle nulls
    if val is None or val == "" or str(val).strip().lower() == "none" or str(val).strip().lower() == "null":
        if is_nullable:
            if default_val is not None and default_val != "":
                val = default_val
            else:
                return None
        else:
            if default_val is not None and default_val != "":
                val = default_val
            else:
                raise ValueError("Value is required and cannot be null/empty.")

    # Cast depending on dtype
    if dtype == "string":
        return str(val)
    elif dtype == "integer":
        try:
            return int(float(val))  # Handles float strings like "10.0" -> 10
        except (ValueError, TypeError):
            raise ValueError(f"Value '{val}' cannot be converted to an integer.")
    elif dtype == "float":
        try:
            return float(val)
        except (ValueError, TypeError):
            raise ValueError(f"Value '{val}' cannot be converted to a float.")
    elif dtype == "boolean":
        if isinstance(val, bool):
            return val
        s = str(val).strip().lower()
        if s in ["true", "1", "yes", "t", "y"]:
            return True
        elif s in ["false", "0", "no", "f", "n"]:
            return False
        else:
            raise ValueError(f"Value '{val}' cannot be converted to a boolean.")
    else:
        raise ValueError(f"Invalid dtype schema: {dtype}")

def validate_record(db: Session, table_id: int, record: dict) -> dict:
    columns = db.query(ColumnDefinition).filter(ColumnDefinition.table_id == table_id).all()
    validated = {}
    
    # Check that columns in record are valid, and fill in defaults for missing columns
    col_map = {col.name: col for col in columns}
    
    for col_name, col in col_map.items():
        val = record.get(col_name)
        try:
            casted_val = validate_and_cast(val, col.dtype, col.is_nullable, col.default_value)
            validated[col_name] = casted_val
        except ValueError as e:
            raise ValueError(f"Column '{col_name}': {str(e)}")
            
    # Remove any keys in record that are not defined in the schema
    # (or raise error, but removing is safer for dynamic entries)
    return validated
