from shiny import module, ui, render, reactive
import os
from data.database import SessionLocal
from data.schema_manager import get_tables, get_table_by_id
from data.repository import add_entry
from data.excel_io import import_table_from_excel

@module.ui
def data_entry_ui():
    return ui.div(
        ui.row(
            ui.column(
                4,
                ui.div(
                    ui.h3("Select Table"),
                    ui.input_select("select_table", "Choose table to populate data", choices={"": "Select a table..."}),
                    class_="glass-card mb-4"
                ),
                ui.div(
                    ui.h3("Excel Import"),
                    ui.p("Import records in bulk from an Excel file (.xlsx) matching the table schema columns.", style="color: var(--text-secondary); font-size:0.85rem;"),
                    ui.input_file("excel_file", "Choose Excel File", accept=[".xlsx"], multiple=False),
                    ui.input_action_button("btn_import", "Import Excel Data", class_="btn-secondary w-100 mt-2"),
                    ui.output_ui("import_status_ui"),
                    class_="glass-card"
                ),
            ),
            ui.column(
                8,
                ui.output_ui("dynamic_entry_form_ui"),
            )
        )
    )

@module.server
def data_entry_server(input, output, session, schema_trigger, data_trigger):
    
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

    # Dynamically build the input form based on column definitions
    @output
    @render.ui
    def dynamic_entry_form_ui():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return ui.div(
                ui.h3("New Record Entry"),
                ui.p("Select a table from the sidebar to display its data entry form.", style="color: var(--text-secondary);"),
                class_="glass-card"
            )
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            if not table:
                return ui.p("Table not found.")
                
            form_fields = []
            
            if not table.columns:
                return ui.div(
                    ui.h3(f"Record Entry: {table.name}"),
                    ui.p("This table does not have any columns yet. Please define columns in the Schema tab first.", style="color: var(--accent-rose);"),
                    class_="glass-card"
                )

            for col in table.columns:
                label = f"{col.name} ({col.dtype})"
                if not col.is_nullable:
                    label += " *"
                    
                # Create input control depending on data type
                if col.dtype == "boolean":
                    control = ui.input_select(
                        f"field_{col.name}", label, 
                        choices={"None": "Select...", "True": "Yes / True", "False": "No / False"}
                    )
                elif col.dtype == "integer" or col.dtype == "float":
                    # numeric input
                    control = ui.input_text(f"field_{col.name}", label, placeholder=f"Enter {col.dtype} value")
                else:
                    # string input
                    control = ui.input_text(f"field_{col.name}", label, placeholder="Enter text value")
                    
                form_fields.append(ui.div(control, class_="mb-3"))
                
            return ui.div(
                ui.h3(f"Add Record to {table.name}"),
                ui.p(table.description or "No description", style="color: var(--text-secondary); margin-bottom: 24px;"),
                ui.div(*form_fields),
                ui.input_action_button("btn_submit_entry", "Save Record", class_="btn-primary mt-2"),
                class_="glass-card"
            )
        finally:
            db.close()

    # Submit form handler
    @reactive.Effect
    @reactive.event(input.btn_submit_entry)
    def handle_submit_entry():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            if not table:
                return
                
            # Construct entry dictionary from fields
            record_data = {}
            for col in table.columns:
                val = input[f"field_{col.name}"]()
                
                # Check for select defaults
                if col.dtype == "boolean":
                    if val == "None" or val == "":
                        record_data[col.name] = None
                    else:
                        record_data[col.name] = (val == "True")
                else:
                    if val == "":
                        record_data[col.name] = None
                    else:
                        record_data[col.name] = val
            
            # Add to DB
            add_entry(db, int(table_id), record_data)
            
            # Reset text inputs in the UI
            for col in table.columns:
                if col.dtype == "boolean":
                    ui.update_select(f"field_{col.name}", selected="None")
                else:
                    ui.update_text(f"field_{col.name}", value="")
                    
            # Increment data trigger to reload table view
            data_trigger.set(data_trigger() + 1)
            ui.notification_show("Record added successfully!", type="message")
            
        except Exception as e:
            ui.notification_show(f"Validation Error: {str(e)}", type="error")
        finally:
            db.close()

    # Import Excel handler
    import_results = reactive.Value(None)
    
    @reactive.Effect
    @reactive.event(input.btn_import)
    def handle_import():
        table_id = input.select_table()
        file_info = input.excel_file()
        
        if not table_id or table_id == "":
            ui.notification_show("Please select a target table first.", type="warning")
            return
            
        if not file_info:
            ui.notification_show("Please select an Excel file to upload.", type="warning")
            return
            
        # File info is a list of dicts. Get the first file path.
        uploaded_file_path = file_info[0]["datapath"]
        
        db = SessionLocal()
        try:
            res = import_table_from_excel(db, int(table_id), uploaded_file_path)
            import_results.set(res)
            data_trigger.set(data_trigger() + 1)
            
            if len(res["errors"]) == 0:
                ui.notification_show(f"Import complete! Added {res['success_count']} records.", type="message")
            else:
                ui.notification_show(f"Import complete with errors. Added {res['success_count']} of {res['total_rows']}.", type="warning")
        except Exception as e:
            ui.notification_show(f"Import failed: {str(e)}", type="error")
            import_results.set({"success_count": 0, "total_rows": 0, "errors": [str(e)]})
        finally:
            db.close()

    @output
    @render.ui
    def import_status_ui():
        res = import_results()
        if not res:
            return None
            
        err_ui = []
        if res["errors"]:
            err_ui.append(ui.p("Errors encountered:", style="font-weight:600; margin-top:8px; color:var(--accent-rose);"))
            err_ui.append(ui.tags.ul(
                *[ui.tags.li(e, style="font-size:0.8rem; color:var(--accent-rose);") for e in res["errors"][:5]],
                ui.tags.li("...and more" if len(res["errors"]) > 5 else "", style="list-style:none; font-size:0.8rem;") if len(res["errors"]) > 5 else None
            ))
            
        return ui.div(
            ui.hr(),
            ui.p(f"Successfully imported {res['success_count']} / {res['total_rows']} rows.", 
                 style=f"color: {'var(--accent-emerald)' if len(res['errors']) == 0 else 'var(--accent-gold)'}; font-weight:600;"),
            *err_ui,
            style="margin-top:12px;"
        )
