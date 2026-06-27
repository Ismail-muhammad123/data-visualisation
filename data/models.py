from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, JSON, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

class TableDefinition(Base):
    __tablename__ = "table_definitions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    columns = relationship("ColumnDefinition", back_populates="table", cascade="all, delete-orphan")
    entries = relationship("DataEntry", back_populates="table", cascade="all, delete-orphan")

class ColumnDefinition(Base):
    __tablename__ = "column_definitions"

    id = Column(Integer, primary_key=True, index=True)
    table_id = Column(Integer, ForeignKey("table_definitions.id"), nullable=False)
    name = Column(String, nullable=False)
    dtype = Column(String, nullable=False)  # "string", "integer", "float", "boolean"
    is_nullable = Column(Boolean, default=True)
    default_value = Column(String, nullable=True)

    table = relationship("TableDefinition", back_populates="columns")

    # Enforce unique column name per table
    __table_args__ = (
        UniqueConstraint("table_id", "name", name="_table_column_uc"),
    )

class DataEntry(Base):
    __tablename__ = "data_entries"

    id = Column(Integer, primary_key=True, index=True)
    table_id = Column(Integer, ForeignKey("table_definitions.id"), nullable=False)
    # JSON column to store the dynamic record attributes: {col_name: value}
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    table = relationship("TableDefinition", back_populates="entries")
