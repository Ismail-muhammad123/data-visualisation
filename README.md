# 💰 FinData Studio

FinData Studio is a premium financial data entry, management, and visual analytics application built using **Shiny for Python**, **Plotly**, and **SQLAlchemy** with a local SQLite database.

## Architecture

The project has exactly three main subdirectories, keeping the logic decoupled:

```
data entry app/
├── data/           # Database management (SQLite, SQLAlchemy, Excel import/export)
├── server/         # Analytics engines (aggregators, multi-table joins/concats, Plotly chart builders)
└── UI/             # Web layouts & Shiny reactive pages (schema designer, forms, data tables, visualizers)
```

---

## Features

1. **Dynamic Schema Designer**: Define custom financial tables and columns with type safety (`string`, `integer`, `float`, `boolean`). Change schemas dynamically without database migrations.
2. **Form-Based Data Entry**: Auto-generated inputs based on the table's column definitions. Live validation checks enforce correct types before record saving.
3. **Excel Import/Export**: Import multiple records from a `.xlsx` spreadsheet matching your table's schema, and export tables to Excel worksheets.
4. **Interactive Chart Visualizer**: Choose from multiple graph types (Bar, Line, Area, Scatter, Pie, Heatmap, Box, Histogram). Interactively select columns for X and Y axes, color groups, and aggregations (Sum, Average, Min, Max, Count).
5. **Multi-Table Reports**:
   - **Row-wise (Stack/Concat)**: Stack tables of matching schemas (e.g. monthly sales sheets).
   - **Column-wise (Merge/Join)**: Perform SQL-like joins between two tables matching on a shared column name.
   - Visualize and download your combined reports.

---

## Installation & Setup

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application**:
   ```bash
   python run.py
   ```
   The application will start at **`http://127.0.0.1:8000`** with live-reloading enabled.

---

## User Workflows

### 1. Creating a Table Schema
- Go to the **Schema Designer** tab.
- Enter a table name (e.g., `expenses_2026`) and click **Create Table**.
- Select the table in the dropdown.
- Add columns by specifying their name, data type, and whether they can be empty (nullable).
- *Columns will display instantly in your schema list.*

### 2. Adding Records
- Go to the **Data Entry** tab.
- Select your table. The input fields will dynamically load matching your defined column names and types.
- Enter values and click **Save Record**. The app will validate your types (e.g. throwing an error if you type a letters into a float field).
- *Alternatively, drag and drop or upload an Excel spreadsheet matching the column names to bulk import data.*

### 3. Exploring Your Data
- Go to the **Data Table Explorer** tab.
- Browse all saved records, search for entries, and delete rows.
- Click **Export to Excel** to download the clean data sheet.

### 4. Interactive Charting
- Go to the **Chart Visualizer** tab.
- Select your table, choose a chart type (e.g., Grouped Bar Chart), select X-axis and Y-axis columns, choose group parameters, and specify aggregations.
- *Hover over elements, zoom, and download the Plotly visual directly.*

### 5. Aggregating and Joining Tables
- Go to the **Reports Studio** tab.
- Select Primary Table A and Secondary Table B.
- Choose whether to merge Column-wise (by selecting a common join column) or Stack Row-wise.
- Click **Perform Merge** to preview data, view KPIs, analyze with custom charts, and download the final merged spreadsheet.
