# Data Entry & Analytics App — Implementation Plan (v2)

A Python web application for **financial data entry** and **interactive analytics**, built with **Shiny for Python** + **Plotly**. Users can define typed column schemas, enter financial records, select any chart type, choose which columns to plot, and merge/aggregate across multiple tables.

---

## Project Structure

```
data entry app/
├── app/          # Shiny UI, server, and page modules
├── data/         # SQLite DB, ORM models, typed schema management, Excel I/O
└── analytics/    # Aggregation engine, chart builder, multi-table merge logic
```

> No authentication. No deeper nesting. Three root-level subdirectories only.

---

## Resolved Decisions

| Question | Decision |
|---|---|
| Storage | **SQLite** (local file) with full **Excel import & export** |
| Domain | **Financial data** — user-defined columns with typed schemas |
| Column types | `string`, `integer`, `float`, `boolean` |
| Auth | **None for v1** |

---

## Proposed Changes

### 1. Project Root

#### [NEW] `requirements.txt`
```
shiny>=0.9
plotly>=5.20
pandas>=2.0
sqlalchemy>=2.0
openpyxl           # Excel read/write
python-dotenv
uvicorn
```

#### [NEW] `run.py` — ASGI entry point
#### [NEW] `.env` — `DB_PATH`, `APP_TITLE`
#### [NEW] `README.md`

---

### 2. `data/` — Data & Schema Layer

```
data/
├── __init__.py
├── database.py        # SQLAlchemy engine, session, Base
├── models.py          # Table, ColumnDefinition, Entry ORM models
├── schema_manager.py  # CRUD for user-defined tables & typed columns
├── repository.py      # Entry CRUD: add, update, delete, query, filter
├── excel_io.py        # pandas-based import from / export to .xlsx
└── exports/           # Generated Excel/CSV files (gitignored)
```

#### Core ORM Design

```
Table
  id, name, description, created_at

ColumnDefinition
  id, table_id (FK), name, dtype (string|integer|float|boolean),
  is_nullable, default_value, display_order

Entry
  id, table_id (FK), data (JSON: {col_name: value}), created_at, updated_at
```

- Each **Table** is user-created with a name and description.
- Each **ColumnDefinition** defines a typed column; the schema is mutable (users can add/remove columns).
- Each **Entry** stores a JSON dict keyed by column names — no migrations needed when schema evolves.
- `schema_manager.py` validates entry data against the column type definitions before persistence.

#### `excel_io.py` — Excel Import / Export
- **Export**: Query entries → `pd.DataFrame` → `.xlsx` with column headers matching the schema.
- **Import**: Read `.xlsx` → validate column names and dtypes against schema → bulk-insert entries.
- Supports both individual-table and multi-table exports (one sheet per table).

---

### 3. `analytics/` — Analytics Engine

```
analytics/
├── __init__.py
├── aggregator.py       # Single-table groupby, pivot, summary stats
├── merger.py           # Multi-table join/concat engine (column-wise & row-wise)
├── chart_builder.py    # Plotly figure factory — all chart types, user-driven config
├── kpi.py              # Financial KPIs: sum, avg, min, max, growth rate, rolling avg
└── exporter.py         # Multi-sheet Excel report + CSV export
```

#### `merger.py` — Multi-Table Aggregation

Supports two aggregation modes the user selects in the UI:

| Mode | Operation | Use Case |
|---|---|---|
| **Column-wise (JOIN)** | `pd.merge` on a shared key column | Combine two financial tables that share an ID/date |
| **Row-wise (CONCAT)** | `pd.concat` along axis=0 | Stack tables with the same schema (e.g., monthly ledgers) |

Users pick: table A, table B, mode, join key (for column-wise), and which columns to carry forward.

#### `chart_builder.py` — Interactive Chart Factory

A single function `build_chart(config: ChartConfig) -> go.Figure` driven entirely by user selections:

```python
@dataclass
class ChartConfig:
    chart_type: str          # bar | line | area | scatter | pie | heatmap | box | histogram
    df: pd.DataFrame
    x_col: str               # column for x-axis (user-selected)
    y_cols: list[str]        # one or more columns for y-axis (user-selected)
    color_col: str | None    # optional grouping/color dimension
    agg_func: str            # none | sum | mean | count | max | min
    title: str
```

**Supported chart types:**

| Type | Financial Use Case |
|---|---|
| Bar / Grouped Bar | Revenue by category, budget vs. actual |
| Line / Area | Cash flow over time, running totals |
| Scatter | Correlation between two financial metrics |
| Pie / Donut | Expense breakdown by category |
| Heatmap | Spending matrix (month × category) |
| Box Plot | Distribution of transaction amounts |
| Histogram | Frequency of invoice values |

---

### 4. `app/` — Shiny Application

```
app/
├── __init__.py
├── main.py              # Top-level ui + server, App() wiring
├── theme.py             # Color palette, CSS overrides (dark financial theme)
├── modules/
│   ├── __init__.py
│   ├── schema_designer.py   # Module: create/edit tables and typed columns
│   ├── data_entry.py        # Module: form-based entry with live validation
│   ├── data_table.py        # Module: filterable, sortable, editable data grid
│   ├── chart_explorer.py    # Module: interactive chart builder UI
│   └── reports.py           # Module: multi-table aggregation + export
└── components/
    ├── kpi_card.py          # Reusable KPI summary card
    └── chart_card.py        # Chart container with controls
```

#### Navigation — 5 Tabs

```
┌──────────────────────────────────────────────────────────────────┐
│  💰 FinData   [Schema]  [Data Entry]  [Explorer]  [Charts]  [Reports] │
└──────────────────────────────────────────────────────────────────┘
```

| Tab | Module | Key Features |
|---|---|---|
| **Schema** | `schema_designer.py` | Create tables; add columns with name + type selector (string/int/float/bool); reorder; delete |
| **Data Entry** | `data_entry.py` + `data_table.py` | Auto-generated form from schema; type-validated inputs; inline edit & delete grid; Excel import |
| **Explorer** | `data_table.py` | Cross-table view, column filter, sort, search, export current view to Excel |
| **Charts** | `chart_explorer.py` | **Chart builder**: select table(s), chart type, X column, Y column(s), color grouping, aggregation function → live Plotly chart |
| **Reports** | `reports.py` | Multi-table aggregation (join/concat); KPI cards; parameterized chart; download full report as Excel |

#### Chart Builder UI (`chart_explorer.py`) — Detailed Interactions

```
┌─ Table Source ──────────────────────────────────────────────────┐
│  [Single Table ▼]   Table: [Expenses ▼]                        │
│  — or —                                                         │
│  [Multi-table merge]  Table A: [__] Table B: [__]              │
│                       Mode: [Row-wise ▼ | Column-wise ▼]       │
│                       Join key: [date ▼]   (if column-wise)    │
├─ Chart Configuration ───────────────────────────────────────────┤
│  Chart type: [Bar ▼] [Line] [Scatter] [Pie] [Heatmap] [Box]   │
│  X-axis:     [date ▼]                                          │
│  Y-axis:     [☑ amount] [☑ tax] [☐ discount]  (multi-select)  │
│  Group by:   [category ▼]  (optional color dimension)          │
│  Aggregate:  [Sum ▼]  (None | Sum | Mean | Count | Min | Max)  │
├─ Live Preview ──────────────────────────────────────────────────┤
│  [                  Plotly Chart                              ] │
└─────────────────────────────────────────────────────────────────┘
```

---

## Implementation Order

1. **`data/`** — `database.py` → `models.py` → `schema_manager.py` → `repository.py` → `excel_io.py`
2. **`analytics/`** — `aggregator.py` → `merger.py` → `chart_builder.py` → `kpi.py`
3. **`app/modules/`** — `schema_designer` → `data_entry` → `data_table` → `chart_explorer` → `reports`
4. **`app/main.py`** — wire all modules into the 5-tab nav
5. **`app/theme.py`** — dark financial theme (navy/gold palette)
6. Root files + tests

---

## Verification Plan

### Automated (`pytest`)
- `data/`: Schema creation, typed entry validation, Excel round-trip (import → export)
- `analytics/`: Column-wise and row-wise merge correctness, KPI calculations, chart config → figure type

### Manual
1. `python run.py` → app loads at `http://localhost:8000`
2. Create a table "Monthly Expenses" with columns: `date (string)`, `amount (float)`, `category (string)`, `approved (boolean)`
3. Enter 5 records → verify typed validation (reject "abc" in a float column)
4. Upload a matching `.xlsx` → confirm bulk import
5. Open **Charts** tab → select bar chart, X=date, Y=amount, Group=category → confirm Plotly chart renders
6. Switch to multi-table merge → concat two tables → confirm combined DataFrame and chart
7. Download report → confirm `.xlsx` with data + chart
