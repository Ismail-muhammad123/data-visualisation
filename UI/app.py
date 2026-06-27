from shiny import App, ui, reactive
from UI.theme import inject_theme
from UI.modules.schema_designer import schema_designer_ui, schema_designer_server
from UI.modules.data_entry import data_entry_ui, data_entry_server
from UI.modules.data_table import data_table_ui, data_table_server
from UI.modules.chart_explorer import chart_explorer_ui, chart_explorer_server
from UI.modules.reports import reports_ui, reports_server
from data.database import init_db

# Initialize the database schemas on startup
init_db()

# Main Application Layout
app_ui = ui.page_navbar(
    # Custom stylesheet, fonts, and page titles
    inject_theme(),
    
    # Navigation Tabs
    ui.nav_panel("Schema Designer", schema_designer_ui("schema")),
    ui.nav_panel("Data Entry", data_entry_ui("entry")),
    ui.nav_panel("Data Table Explorer", data_table_ui("table")),
    ui.nav_panel("Chart Visualizer", chart_explorer_ui("chart")),
    ui.nav_panel("Reports Studio", reports_ui("reports")),

    
    # Custom navbar header options
    title="💰 FinData Studio",
    bg="#15181f",
    inverse=True,
    id="navbar_tabs"
)

# Application Server Wiring
def server(input, output, session):
    # Reactive triggers to coordinate state between modules
    schema_trigger = reactive.Value(0)
    data_trigger = reactive.Value(0)
    
    # Connect and run module server components
    schema_designer_server("schema", schema_trigger)
    data_entry_server("entry", schema_trigger, data_trigger)
    data_table_server("table", schema_trigger, data_trigger)
    chart_explorer_server("chart", schema_trigger, data_trigger)
    reports_server("reports", schema_trigger)

app = App(app_ui, server)
