from shiny import module, ui, render, reactive
from data.database import SessionLocal
from data.schema_manager import create_table, delete_table, get_tables, add_column, remove_column, get_table_by_id
from data.models import ColumnDefinition

@module.ui
def schema_designer_ui():
    return ui.div(
        ui.row(
            ui.column(
                4,
                ui.div(
                    ui.h3("Create New Table"),
                    ui.input_text("new_table_name", "Table Name", placeholder="e.g. Sales_2026"),
                    ui.input_text("new_table_desc", "Description (Optional)", placeholder="Monthly sales transactions"),
                    ui.input_action_button("btn_create_table", "Create Table", class_="btn-primary w-100 mt-2"),
                    ui.output_text("table_create_status"),
                    class_="glass-card mb-4"
                ),
                ui.div(
                    ui.h3("Custom Tables"),
                    ui.input_select("select_table", "Select Table to Edit Schema", choices={"": "Select a table..."}),
                    ui.output_ui("table_delete_btn_ui"),
                    class_="glass-card"
                ),
            ),
            ui.column(
                8,
                ui.output_ui("columns_editor_ui"),
            )
        )
    )

@module.server
def schema_designer_server(input, output, session, schema_trigger):
    
    # Track the current tables in a reactive value to populate choices
    available_tables = reactive.Value([])

    # Refresh table list on schema triggers or load
    @reactive.Effect
    @reactive.event(schema_trigger, input.select_table)
    def update_table_list():
        db = SessionLocal()
        try:
            tables = get_tables(db)
            available_tables.set(tables)
            
            choices = {str(t.id): f"{t.name} ({t.description or 'No desc'})" for t in tables}
            current_sel = input.select_table()
            
            # Re-update the select inputs
            ui.update_select("select_table", choices={"": "Select a table..."} | choices, selected=current_sel)
        finally:
            db.close()

    @reactive.Effect
    @reactive.event(input.btn_create_table)
    def handle_create_table():
        name = input.new_table_name().strip()
        desc = input.new_table_desc().strip()
        if not name:
            return
            
        db = SessionLocal()
        try:
            create_table(db, name, desc)
            ui.update_text("new_table_name", value="")
            ui.update_text("new_table_desc", value="")
            # Increment trigger to refresh all drop downs
            schema_trigger.set(schema_trigger() + 1)
            
            # Send notification
            ui.notification_show(f"Table '{name}' created successfully!", type="message")
        except Exception as e:
            ui.notification_show(f"Error: {str(e)}", type="error")
        finally:
            db.close()

    @output
    @render.ui
    def table_delete_btn_ui():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return None
        return ui.div(
            ui.hr(),
            ui.input_action_button("btn_delete_table", "Delete Entire Table", class_="btn-danger btn-sm w-100", 
                                   style="background-color: #ef4444; border: none; color: white;")
        )

    @reactive.Effect
    @reactive.event(input.btn_delete_table)
    def handle_delete_table():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            if table:
                name = table.name
                delete_table(db, int(table_id))
                ui.update_select("select_table", selected="")
                schema_trigger.set(schema_trigger() + 1)
                ui.notification_show(f"Table '{name}' and all its entries deleted.", type="warning")
        except Exception as e:
            ui.notification_show(f"Error: {str(e)}", type="error")
        finally:
            db.close()

    @output
    @render.ui
    def columns_editor_ui():
        table_id = input.select_table()
        if not table_id or table_id == "":
            return ui.div(
                ui.h3("Column Configurations"),
                ui.p("Select a table from the sidebar to configure its columns.", style="color: var(--text-secondary);"),
                class_="glass-card"
            )
            
        db = SessionLocal()
        try:
            table = get_table_by_id(db, int(table_id))
            if not table:
                return ui.p("Table not found.")
                
            cols_ui = []
            for col in table.columns:
                cols_ui.append(
                    ui.div(
                        ui.row(
                            ui.column(4, ui.p(col.name, style="font-weight: 600; margin: 0;")),
                            ui.column(2, ui.tags.span(col.dtype.upper(), class_=f"badge bg-secondary")),
                            ui.column(3, ui.p("Nullable" if col.is_nullable else "Required", style="margin:0; font-size:0.85rem; color:var(--text-secondary);")),
                            ui.column(3, 
                                ui.input_action_button(
                                    f"btn_del_col_{col.id}", "Remove", 
                                    class_="btn-outline-danger btn-sm float-end",
                                    style="padding: 2px 8px; font-size: 0.8rem;"
                                )
                            ),
                            class_="align-items-center"
                        ),
                        ui.hr(),
                        style="padding: 4px 0;"
                    )
                )
                
            # Render a dynamic action handler for each column's delete button
            # Since IDs are dynamic, we handle clicks Reactively in the effect below.
            
            return ui.div(
                ui.h3(f"Columns for: {table.name}"),
                ui.p(table.description or "No description provided.", style="color: var(--text-secondary); margin-bottom: 24px;"),
                
                ui.div(
                    ui.h4("Add Typed Column"),
                    ui.row(
                        ui.column(4, ui.input_text("new_col_name", "Column Name", placeholder="e.g. total_amount")),
                        ui.column(4, ui.input_select("new_col_type", "Data Type", choices={
                            "string": "String / Text",
                            "integer": "Integer / Whole Number",
                            "float": "Float / Decimal",
                            "boolean": "Boolean (Yes/No)"
                        })),
                        ui.column(4, ui.div(
                            ui.input_checkbox("new_col_nullable", "Allow empty (Nullable)", value=True),
                            style="margin-top: 32px;"
                        ))
                    ),
                    ui.input_action_button("btn_add_column", "Add Column", class_="btn-primary mt-2 mb-4"),
                ),
                
                ui.h4("Current Columns"),
                ui.hr(),
                ui.div(*cols_ui) if cols_ui else ui.p("No custom columns defined yet.", style="color: var(--text-secondary);"),
                class_="glass-card"
            )
        finally:
            db.close()

    @reactive.Effect
    @reactive.event(input.btn_add_column)
    def handle_add_column():
        table_id = input.select_table()
        name = input.new_col_name().strip()
        dtype = input.new_col_type()
        is_nullable = input.new_col_nullable()
        
        if not table_id or not name:
            return
            
        db = SessionLocal()
        try:
            add_column(db, int(table_id), name, dtype, is_nullable)
            ui.update_text("new_col_name", value="")
            schema_trigger.set(schema_trigger() + 1)
            ui.notification_show(f"Column '{name}' added successfully!", type="message")
        except Exception as e:
            ui.notification_show(f"Error: {str(e)}", type="error")
        finally:
            db.close()

    # Dynamic Column Deletion Effect
    @reactive.Effect
    def handle_delete_column():
        # Monitor all input changes for delete button events
        inputs = input.keys()
        del_btns = [k for k in inputs if k.startswith("btn_del_col_")]
        
        for btn in del_btns:
            # Check if button was clicked
            if input[btn]() > 0:
                col_id = int(btn.replace("btn_del_col_", ""))
                db = SessionLocal()
                try:
                    remove_column(db, col_id)
                    schema_trigger.set(schema_trigger() + 1)
                    ui.notification_show("Column removed.", type="warning")
                except Exception as e:
                    ui.notification_show(f"Error: {str(e)}", type="error")
                finally:
                    db.close()
                break # Process one click per cycle
