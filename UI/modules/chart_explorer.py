from shiny import module, ui, render, reactive
from shinywidgets import output_widget, render_widget
import pandas as pd
from data.database import SessionLocal
from data.schema_manager import get_tables, get_table_by_id
from data.repository import get_entries_as_df
from server.chart_builder import build_chart

@module.ui
def chart_explorer_ui():
    return ui.div(
        ui.row(
            ui.column(
                3,
                ui.div(
                    ui.h3("Select Table"),
                    ui.input_select("select_table", "Choose table to plot", choices={"": "Select a table..."}),
                    ui.hr(),
                    ui.h4("Plot Settings"),
                    ui.input_select("chart_type", "Chart Type", choices={
                        "bar": "Bar Chart",
                        "line": "Line Chart",
                        "area": "Area Chart",
                        "scatter": "Scatter Plot",
                        "pie": "Pie Chart",
                        "box": "Box Plot",
                        "histogram": "Histogram",
                        "heatmap": "Heatmap (Correlation/Pivot)"
                    }),
                    ui.input_select("x_col", "X-Axis Column", choices={"": "Select X column..."}),
                    ui.input_select("y_cols", "Y-Axis Column(s)", choices={}, multiple=True),
                    ui.input_select("color_col", "Group By (Color)", choices={"": "None"}),
                    ui.input_select("agg_func", "Aggregation Function", choices={
                        "None": "None (No aggregation)",
                        "Sum": "Sum",
                        "Average": "Average / Mean",
                        "Count": "Count of Entries",
                        "Min": "Minimum",
                        "Max": "Maximum"
                    }),
                    class_="glass-card mb-4"
                ),
            ),
            ui.column(
                9,
                ui.div(
                    ui.h3("Interactive Visualizer"),
                    output_widget("plotly_chart"),
                    class_="glass-card",
                    style="min-height: 550px;"
                ),
            )
        )
    )

@module.server
def chart_explorer_server(input, output, session, schema_trigger, data_trigger):
    
    # Reload tables dropdown when schema changes
    @reactive.Effect
    @reactive.event(schema_trigger)
    def update_table_dropdown():
        db = SessionLocal()
        try:
            tables = get_tables(db)
            choices = {str(t.id): t.name for t in tables}
            current_sel = input.select_table()
            ui.update_select("select_table", choices={"": "Select a table..."} | choices, selected=current_sel)
        finally:
            db.close()

    # Load data for selected table
    current_df = reactive.Value(pd.DataFrame())

    @reactive.Effect
    @reactive.event(input.select_table, data_trigger, schema_trigger)
    def load_table_data():
        table_id = input.select_table()
        if not table_id or table_id == "":
            current_df.set(pd.DataFrame())
            return
            
        db = SessionLocal()
        try:
            df = get_entries_as_df(db, int(table_id))
            current_df.set(df)
        finally:
            db.close()

    # Dynamically update the column choice lists when table selection or schema changes
    @reactive.Effect
    @reactive.event(input.select_table, schema_trigger)
    def update_columns_selections():
        table_id = input.select_table()
        if not table_id or table_id == "":
            ui.update_select("x_col", choices={"": "Select X column..."})
            ui.update_select("y_cols", choices={})
            ui.update_select("color_col", choices={"": "None"})
            return
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            if not table:
                return
                
            cols = [col.name for col in table.columns]
            
            # Numeric column list for Y axis defaults
            num_cols = [col.name for col in table.columns if col.dtype in ["integer", "float"]]
            
            # Update selections
            ui.update_select("x_col", choices={c: c for c in cols}, selected=cols[0] if cols else "")
            ui.update_select("y_cols", choices={c: c for c in cols}, selected=num_cols if num_cols else (cols[0] if cols else ""))
            ui.update_select("color_col", choices={"": "None"} | {c: c for c in cols}, selected="")
        finally:
            db.close()

    # Render Plotly widget
    @render_widget
    def plotly_chart():
        df = current_df()
        x_col = input.x_col()
        y_cols = list(input.y_cols() or [])
        color_col = input.color_col()
        chart_type = input.chart_type()
        agg_func = input.agg_func()
        
        # Handle optional none for group-by
        if color_col == "":
            color_col = None
            
        fig = build_chart(
            df=df,
            chart_type=chart_type,
            x_col=x_col,
            y_cols=y_cols,
            color_col=color_col,
            agg_func=agg_func,
            dark_mode=True
        )
        return fig
