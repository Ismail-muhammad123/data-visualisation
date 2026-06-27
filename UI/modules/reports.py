from shiny import module, ui, render, reactive
from shinywidgets import output_widget, render_widget
import pandas as pd
import os
from data.database import SessionLocal
from data.schema_manager import get_tables, get_table_by_id
from data.repository import get_entries_as_df
from server.merger import merge_tables_column_wise, merge_tables_row_wise
from server.chart_builder import build_chart
from server.kpi import compute_kpis

@module.ui
def reports_ui():
    return ui.div(
        ui.row(
            ui.column(
                3,
                ui.div(
                    ui.h3("Multi-Table Operations"),
                    ui.input_select("table_a", "Primary Table (A)", choices={"": "Select Table A..."}),
                    ui.input_select("table_b", "Secondary Table (B)", choices={"": "Select Table B..."}),
                    ui.input_select("merge_mode", "Merge Mode", choices={
                        "row": "Row-wise (Stack/Concat)",
                        "col": "Column-wise (Merge/Join)"
                    }),
                    ui.output_ui("join_key_ui"),
                    ui.input_action_button("btn_merge", "Perform Merge", class_="btn-primary w-100 mt-3"),
                    class_="glass-card mb-4"
                ),
                ui.div(
                    ui.h4("Merge Visualizer"),
                    ui.input_select("chart_type", "Chart Type", choices={
                        "bar": "Bar Chart",
                        "line": "Line Chart",
                        "scatter": "Scatter Plot"
                    }),
                    ui.input_select("x_col", "X Column", choices={"": "Perform merge first"}),
                    ui.input_select("y_col", "Y Column", choices={"": "Perform merge first"}),
                    class_="glass-card"
                ),
            ),
            ui.column(
                9,
                ui.div(
                    ui.h3("Merged Workspace"),
                    ui.output_ui("merged_kpis_ui"),
                    ui.hr(),
                    ui.output_ui("export_btn_ui"),
                    output_widget("merged_chart"),
                    ui.hr(),
                    ui.h4("Merged Data Preview"),
                    ui.output_ui("merged_preview_ui"),
                    class_="glass-card",
                    style="min-height: 550px;"
                ),
            )
        )
    )

@module.server
def reports_server(input, output, session, schema_trigger):
    
    # Reload tables dropdown when schema changes
    @reactive.Effect
    @reactive.event(schema_trigger)
    def update_table_dropdowns():
        db = SessionLocal()
        try:
            tables = get_tables(db)
            choices = {str(t.id): t.name for t in tables}
            
            sel_a = input.table_a()
            sel_b = input.table_b()
            
            ui.update_select("table_a", choices={"": "Select Table A..."} | choices, selected=sel_a)
            ui.update_select("table_b", choices={"": "Select Table B..."} | choices, selected=sel_b)
        finally:
            db.close()

    # Render join key dropdown if column-wise merge is selected
    @output
    @render.ui
    def join_key_ui():
        if input.merge_mode() != "col":
            return None
            
        t_a_id = input.table_a()
        t_b_id = input.table_b()
        
        if not t_a_id or not t_b_id or t_a_id == "" or t_b_id == "":
            return ui.p("Select Table A and B to select join key.", style="color:var(--text-secondary); font-size:0.8rem;")
            
        db = SessionLocal()
        try:
            table_a = get_table_by_id(db, int(t_a_id))
            table_b = get_table_by_id(db, int(t_b_id))
            
            # Find common column names
            cols_a = {col.name for col in table_a.columns}
            cols_b = {col.name for col in table_b.columns}
            common = list(cols_a.intersection(cols_b))
            
            if not common:
                return ui.p("No shared column names found to join on.", style="color:var(--accent-rose); font-size:0.8rem;")
                
            return ui.input_select("join_key", "Join Key Column", choices={c: c for c in common})
        finally:
            db.close()

    # Merged dataframe storage
    merged_dataframe = reactive.Value(pd.DataFrame())

    # Perform Merge Action
    @reactive.Effect
    @reactive.event(input.btn_merge)
    def handle_merge():
        t_a_id = input.table_a()
        t_b_id = input.table_b()
        mode = input.merge_mode()
        
        if not t_a_id or not t_b_id or t_a_id == "" or t_b_id == "":
            ui.notification_show("Please select both Table A and Table B.", type="warning")
            return
            
        db = SessionLocal()
        try:
            table_a = get_table_by_id(db, int(t_a_id))
            table_b = get_table_by_id(db, int(t_b_id))
            
            df_a = get_entries_as_df(db, table_a.id)
            df_b = get_entries_as_df(db, table_b.id)
            
            if mode == "row":
                res = merge_tables_row_wise([df_a, df_b], [table_a.name, table_b.name])
            else:
                join_key = input.join_key()
                if not join_key:
                    ui.notification_show("Please select a shared column to join.", type="warning")
                    return
                res = merge_tables_column_wise(df_a, df_b, join_key)
                
            merged_dataframe.set(res)
            ui.notification_show("Tables merged successfully!", type="message")
            
            # Update columns choices for the merger visualization
            cols = list(res.columns)
            ui.update_select("x_col", choices={c: c for c in cols}, selected=cols[0] if cols else "")
            ui.update_select("y_col", choices={c: c for c in cols}, selected=cols[-1] if len(cols) > 1 else (cols[0] if cols else ""))
            
        except Exception as e:
            ui.notification_show(f"Merge failed: {str(e)}", type="error")
        finally:
            db.close()

    # KPI metric highlights for merged columns
    @output
    @render.ui
    def merged_kpis_ui():
        df = merged_dataframe()
        y_col = input.y_col()
        if df.empty or not y_col or y_col not in df.columns:
            return None
            
        # Try calculating KPIs if the selected column is numeric
        try:
            kpis = compute_kpis(df, y_col)
            return ui.div(
                ui.row(
                    ui.column(
                        4,
                        ui.div(
                            ui.div("Merged Record Count", class_="kpi-title"),
                            ui.div(str(kpis["count"]), class_="kpi-value"),
                            class_="glass-card kpi-card"
                        )
                    ),
                    ui.column(
                        4,
                        ui.div(
                            ui.div(f"Merged Total ({y_col})", class_="kpi-title"),
                            ui.div(kpis["formatted_total"], class_="kpi-value"),
                            class_="glass-card kpi-card kpi-gold"
                        )
                    ),
                    ui.column(
                        4,
                        ui.div(
                            ui.div(f"Merged Avg ({y_col})", class_="kpi-title"),
                            ui.div(kpis["formatted_average"], class_="kpi-value"),
                            class_="glass-card kpi-card kpi-emerald"
                        )
                    )
                ),
                class_="mb-4"
            )
        except Exception:
            return None

    # Render Export button
    @output
    @render.ui
    def export_btn_ui():
        df = merged_dataframe()
        if df.empty:
            return None
        return ui.div(
            ui.input_action_button("btn_export_merged", "Download Merged Excel", class_="btn-secondary mb-3")
        )

    # Export merged data handler
    @reactive.Effect
    @reactive.event(input.btn_export_merged)
    def handle_export_merged():
        df = merged_dataframe()
        if df.empty:
            return
            
        try:
            export_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "exports")
            os.makedirs(export_dir, exist_ok=True)
            file_path = os.path.join(export_dir, "merged_report.xlsx")
            
            # Save merged data
            df.to_excel(file_path, index=False)
            ui.notification_show(f"Merged file saved to: {file_path}", type="message", duration=10)
        except Exception as e:
            ui.notification_show(f"Failed to export: {str(e)}", type="error")

    # Dynamic merged chart
    @render_widget
    def merged_chart():
        df = merged_dataframe()
        x_col = input.x_col()
        y_col = input.y_col()
        chart_type = input.chart_type()
        
        if df.empty or not x_col or not y_col:
            # Return empty plot
            return build_chart(pd.DataFrame(), "bar", "", [])
            
        fig = build_chart(
            df=df,
            chart_type=chart_type,
            x_col=x_col,
            y_cols=[y_col],
            agg_func="Sum" if chart_type != "scatter" else "None",
            dark_mode=True
        )
        return fig

    # Merged preview table
    @output
    @render.ui
    def merged_preview_ui():
        df = merged_dataframe()
        if df.empty:
            return ui.p("No merged data to display. Complete a merge configuration in the sidebar.", 
                        style="color: var(--text-secondary);")
            
        headers = [ui.tags.th(c) for c in df.columns]
        rows = []
        # Preview first 10 rows for page performance
        for index, row in df.head(10).iterrows():
            cells = []
            for c in df.columns:
                val = row[c]
                if isinstance(val, bool):
                    val_str = "Yes" if val else "No"
                elif val is None or pd.isna(val):
                    val_str = "-"
                else:
                    val_str = str(val)
                cells.append(ui.tags.td(val_str))
            rows.append(ui.tags.tr(*cells))
            
        return ui.div(
            ui.p(f"Showing first 10 of {len(df)} rows.", style="color: var(--text-secondary); font-size: 0.85rem;"),
            ui.tags.table(
                ui.tags.thead(ui.tags.tr(*headers)),
                ui.tags.tbody(*rows),
                class_="table table-hover table-striped"
            ),
            style="overflow-x: auto;"
        )
