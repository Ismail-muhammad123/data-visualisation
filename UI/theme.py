from shiny import ui

# CSS styles for a premium financial UI
DARK_THEME_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@300;400;500;600;700&display=swap');

:root {
    --bg-primary: #0d1117;
    --bg-card: rgba(22, 27, 34, 0.7);
    --bg-glass: rgba(30, 41, 59, 0.45);
    --border-glass: rgba(255, 255, 255, 0.08);
    --text-primary: #f0f6fc;
    --text-secondary: #8b949e;
    --accent-gold: #f59e0b;
    --accent-blue: #38bdf8;
    --accent-emerald: #10b981;
    --accent-rose: #f43f5e;
    --font-heading: 'Outfit', sans-serif;
    --font-body: 'Inter', sans-serif;
}

body {
    background-color: var(--bg-primary);
    color: var(--text-primary);
    font-family: var(--font-body);
    margin: 0;
    padding: 0;
    min-height: 100vh;
}

/* Glassmorphism Cards */
.glass-card {
    background: var(--bg-card);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--border-glass);
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.glass-card:hover {
    transform: translateY(-4px);
    border-color: rgba(56, 189, 248, 0.3);
    box-shadow: 0 12px 40px 0 rgba(56, 189, 248, 0.1);
}

/* Typography override */
h1, h2, h3, h4, h5, h6 {
    font-family: var(--font-heading);
    color: var(--text-primary);
    font-weight: 600;
    letter-spacing: -0.02em;
}

/* Custom styled dashboard container */
.app-container {
    max-width: 1400px;
    margin: 0 auto;
    padding: 24px;
}

/* Customized Pill Tabs */
.nav-pills .nav-link {
    color: var(--text-secondary);
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: 500;
    transition: all 0.2s ease;
    border: 1px solid transparent;
    margin-right: 8px;
}

.nav-pills .nav-link.active, .nav-pills .show > .nav-link {
    color: #ffffff;
    background-color: var(--accent-blue) !important;
    box-shadow: 0 4px 14px rgba(56, 189, 248, 0.4);
}

.nav-pills .nav-link:hover:not(.active) {
    background-color: rgba(255, 255, 255, 0.05);
    color: var(--text-primary);
}

/* KPI metric cards */
.kpi-container {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
}

.kpi-card {
    border-left: 4px solid var(--accent-blue);
}

.kpi-card.kpi-gold {
    border-left-color: var(--accent-gold);
}

.kpi-card.kpi-emerald {
    border-left-color: var(--accent-emerald);
}

.kpi-card.kpi-rose {
    border-left-color: var(--accent-rose);
}

.kpi-value {
    font-family: var(--font-heading);
    font-size: 2.2rem;
    font-weight: 700;
    color: #ffffff;
    line-height: 1.2;
    margin-top: 4px;
}

.kpi-title {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-secondary);
    font-weight: 600;
}

.kpi-trend {
    font-size: 0.8rem;
    margin-top: 8px;
    display: flex;
    align-items: center;
}

.trend-up {
    color: var(--accent-emerald);
}

.trend-down {
    color: var(--accent-rose);
}

/* Shiny controls styling */
.form-control, .form-select {
    background-color: #161b22 !important;
    border: 1px solid var(--border-glass) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
    padding: 10px 14px !important;
}

.form-control:focus, .form-select:focus {
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.25) !important;
    border-color: var(--accent-blue) !important;
}

label {
    font-size: 0.9rem;
    font-weight: 500;
    color: var(--text-secondary);
    margin-bottom: 6px;
}

/* Action button premium style */
.btn-primary {
    background: linear-gradient(135deg, var(--accent-blue), #0284c7) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 10px 20px !important;
    box-shadow: 0 4px 14px rgba(56, 189, 248, 0.3) !important;
    transition: all 0.2s ease !important;
}

.btn-primary:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(56, 189, 248, 0.4) !important;
}

.btn-secondary {
    background-color: #21262d !important;
    border: 1px solid var(--border-glass) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
}

.btn-secondary:hover {
    background-color: #30363d !important;
}

/* Table customization */
.table {
    color: var(--text-primary) !important;
}

.table th {
    border-top: none !important;
    border-bottom: 2px solid var(--border-glass) !important;
    color: var(--text-secondary);
    font-weight: 600;
}

.table td {
    border-bottom: 1px solid var(--border-glass) !important;
    padding: 12px 8px !important;
}

/* Scrollbars */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: var(--bg-primary);
}

::-webkit-scrollbar-thumb {
    background: #30363d;
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: #8b949e;
}
"""

def inject_theme():
    return ui.head_content(
        ui.tags.style(DARK_THEME_CSS),
        ui.tags.title("FinData - Analytics & Data Entry"),
        # Import Inter and Outfit fonts
        ui.tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
        ui.tags.link(rel="preconnect", href="https://fonts.gstatic.com", crossorigin=""),
        ui.tags.link(href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700&display=swap", rel="stylesheet")
    )
