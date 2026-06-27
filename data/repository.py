import pandas as pd
from sqlalchemy.orm import Session
from .models import DataEntry, ColumnDefinition, TableDefinition
from .schema_manager import validate_record

def add_entry(db: Session, table_id: int, data: dict) -> DataEntry:
    validated_data = validate_record(db, table_id, data)
    entry = DataEntry(table_id=table_id, data=validated_data)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

def update_entry(db: Session, entry_id: int, data: dict) -> DataEntry:
    entry = db.query(DataEntry).filter(DataEntry.id == entry_id).first()
    if not entry:
        raise ValueError("Entry not found.")
    
    validated_data = validate_record(db, entry.table_id, data)
    entry.data = validated_data
    db.commit()
    db.refresh(entry)
    return entry

def delete_entry(db: Session, entry_id: int) -> bool:
    entry = db.query(DataEntry).filter(DataEntry.id == entry_id).first()
    if entry:
        db.delete(entry)
        db.commit()
        return True
    return False

def get_entries(db: Session, table_id: int):
    return db.query(DataEntry).filter(DataEntry.table_id == table_id).order_by(DataEntry.id.desc()).all()

def get_entry_by_id(db: Session, entry_id: int) -> DataEntry:
    return db.query(DataEntry).filter(DataEntry.id == entry_id).first()

def get_entries_as_df(db: Session, table_id: int) -> pd.DataFrame:
    columns = db.query(ColumnDefinition).filter(ColumnDefinition.table_id == table_id).all()
    entries = db.query(DataEntry).filter(DataEntry.table_id == table_id).order_by(DataEntry.id.asc()).all()
    
    col_names = [col.name for col in columns]
    
    # We always include the internal entry id as standard metadata, useful for updates/deletes in the UI
    data_list = []
    for entry in entries:
        row = {"_entry_id": entry.id}
        for col_name in col_names:
            row[col_name] = entry.data.get(col_name)
        data_list.append(row)
        
    df = pd.DataFrame(data_list)
    if df.empty:
        # Return empty dataframe with correct columns
        df = pd.DataFrame(columns=["_entry_id"] + col_names)
        
    return df
