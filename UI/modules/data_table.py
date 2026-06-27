from shiny import module, ui, render, reactive
import pandas as pd
from data.database import SessionLocal
from data.schema_manager import get_tables, get_table_by_id
from data.repository import get_entries_as_df, delete_entry
from data.excel_io import export_table_to_excel

@module.ui
def data_table_ui():
    return ui.div(
        ui.row(
            ui.column(
                3,
                ui.div(
                    ui.h3("Select Data Table"),
                    ui.input_select("select_table", "Choose table to display", choices={"": "Select a table..."}),
                    ui.hr(),
                    ui.input_text("search_query", "Search records", placeholder="Type to filter..."),
                    ui.output_ui("export_btn_ui"),
                    class_="glass-card mb-4"
                ),
            ),
            ui.column(
                9,
                ui.div(
                    ui.h3("Records Explorer"),
                    ui.output_ui("entries_table_ui"),
                    class_="glass-card"
                ),
            )
        )
    )

@module.server
def data_table_server(input, output, session, schema_trigger, data_trigger):
    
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

    # Render Export button
    @output
    @render.ui
    def export_btn_ui():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return None
        return ui.div(
            ui.input_action_button("btn_export_excel", "Export to Excel", class_="btn-secondary w-100 mt-2")
        )

    # Export action handler
    @reactive.Effect
    @reactive.event(input.btn_export_excel)
    def handle_export_excel():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return
            
        db = SessionLocal()
        try:
            file_path = export_table_to_excel(db, int(table_id))
            ui.notification_show(f"Exported successfully to: {file_path}", type="message", duration=10)
        except Exception as e:
            ui.notification_show(f"Export failed: {str(e)}", type="error")
        finally:
            db.close()

    # Render data table
    @output
    @render.ui
    def entries_table_ui():
        df = current_df()
        table_id = input.select_table()
        
        if not table_id or table_id == "":
            return ui.p("Select a table to browse records.", style="color: var(--text-secondary);")
            
        if df.empty or len(df.columns) <= 1:
            # Note: '_entry_id' is always there, so if length is 1, it's empty
            return ui.p("No records found in this table.", style="color: var(--text-secondary);")
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            col_names = [col.name for col in table.columns]
        finally:
            db.close()

        # Apply search filter if specified
        search = input.search_query().strip().lower()
        filtered_df = df.copy()
        
        if search:
            # Filter rows containing search string in any of the value columns
            mask = filtered_df[col_names].astype(str).apply(lambda x: x.str.lower().str.contains(search)).any(axis=1)
            filtered_df = filtered_df[mask]
            
        if filtered_df.empty:
            return ui.p("No matching records found.", style="color: var(--text-secondary);")

        # Build table header
        headers = [ui.tags.th("Actions", style="width: 100px;")] + [ui.tags.th(col) for col in col_names]
        
        # Build table rows
        rows = []
        for index, row in filtered_df.iterrows():
            entry_id = int(row["_entry_id"])
            
            # Action cells (e.g. Delete button)
            actions_cell = ui.tags.td(
                ui.input_action_button(
                    f"btn_del_entry_{entry_id}", "Delete",
                    class_="btn-outline-danger btn-sm",
                    style="padding: 2px 8px; font-size: 0.8rem;"
                )
            )
            
            # Value cells
            val_cells = []
            for col in col_names:
                val = row[col]
                # Format boolean display
                if isinstance(val, bool):
                    val_str = "Yes" if val else "No"
                elif val is None or pd.isna(val):
                    val_str = "-"
                else:
                    val_str = str(val)
                val_cells.append(ui.tags.td(val_str))
                
            rows.append(ui.tags.tr(actions_cell, *val_cells))
            
        return ui.div(
            ui.tags.table(
                ui.tags.thead(ui.tags.tr(*headers)),
                ui.tags.tbody(*rows),
                class_="table table-hover table-striped"
            ),
            style="overflow-x: auto;"
        )

    # Dynamic row delete handler
    @reactive.Effect
    def handle_delete_entry():
        inputs = input.keys()
        del_btns = [k for k in inputs if k.startswith("btn_del_entry_")]
        
        for btn in del_btns:
            if input[btn]() > 0:
                entry_id = int(btn.replace("btn_del_entry_", ""))
                db = SessionLocal()
                try:
                    delete_entry(db, entry_id)
                    data_trigger.set(data_trigger() + 1)
                    ui.notification_show("Record deleted.", type="warning")
                except Exception as e:
                    ui.notification_show(f"Delete failed: {str(e)}", type="error")
                finally:
                    db.close()
                break # Process one click per cycle
