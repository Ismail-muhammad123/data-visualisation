import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Modern theme color palette matching the UI
THEME_COLORS = [
    "#3498db",  # Primary Blue
    "#e74c3c",  # Coral Red
    "#2ecc71",  # Emerald Green
    "#f1c40f",  # Saffron Yellow
    "#9b59b6",  # Amethyst Purple
    "#1abc9c",  # Turquoise
    "#e67e22",  # Carrot Orange
    "#34495e"   # Slate Blue
]

DARK_PLOT_BG = "#1e222b"
DARK_PAPER_BG = "#15181f"
TEXT_COLOR = "#f8f9fa"
GRID_COLOR = "#2a313d"

def build_chart(
    df: pd.DataFrame, 
    chart_type: str, 
    x_col: str, 
    y_cols: list[str], 
    color_col: str = None, 
    agg_func: str = "None",
    dark_mode: bool = True
) -> go.Figure:
    """
    Builds and returns a stylized Plotly figure based on user configuration.
    """
    if df.empty:
        # Return an empty figure with a placeholder message
        fig = go.Figure()
        fig.add_annotation(
            text="No data available to plot.",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16, color="grey")
        )
        style_layout(fig, dark_mode)
        return fig

    chart_type = chart_type.lower()
    
    # Ensure x_col exists
    if x_col not in df.columns:
        x_col = df.columns[0]
        
    # Ensure y_cols exist and are filtered
    valid_y_cols = [col for col in y_cols if col in df.columns]
    if not valid_y_cols:
        # Fallback to any numeric column or count
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        # Filter out internal entry id
        numeric_cols = [c for c in numeric_cols if c != "_entry_id"]
        if numeric_cols:
            valid_y_cols = [numeric_cols[0]]
        else:
            # Fallback to first column
            valid_y_cols = [df.columns[0]]

    # Perform aggregation if requested
    plot_df = df.copy()
    if agg_func and agg_func != "None" and color_col != x_col:
        # If color_col is selected, we group by both x_col and color_col
        groupby_cols = [x_col]
        if color_col and color_col in plot_df.columns:
            groupby_cols.append(color_col)
            
        try:
            # Make sure y_cols are numeric for math aggregations
            if agg_func.lower() in ["sum", "mean", "min", "max"]:
                for col in valid_y_cols:
                    plot_df[col] = pd.to_numeric(plot_df[col], errors='coerce')
            
            # Group by
            agg_fn = agg_func.lower()
            if agg_fn == "average":
                agg_fn = "mean"
                
            plot_df = plot_df.groupby(groupby_cols)[valid_y_cols].agg(agg_fn).reset_index()
        except Exception as e:
            # Fallback to unaggregated data if aggregation fails
            pass

    # Create the base figure
    fig = go.Figure()
    
    # Check if we are plotting multiple Y columns or a single Y column with a group/color dimension
    has_color = color_col and color_col in plot_df.columns and len(valid_y_cols) == 1
    
    if chart_type == "bar":
        if has_color:
            fig = px.bar(
                plot_df, x=x_col, y=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS, barmode="group"
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Bar(
                    x=plot_df[x_col], y=plot_df[y_col], name=y_col,
                    marker_color=THEME_COLORS[i % len(THEME_COLORS)]
                ))
            fig.update_layout(barmode="group")

    elif chart_type == "line":
        if has_color:
            fig = px.line(
                plot_df, x=x_col, y=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Scatter(
                    x=plot_df[x_col], y=plot_df[y_col], name=y_col, mode="lines+markers",
                    line=dict(color=THEME_COLORS[i % len(THEME_COLORS)], width=2.5)
                ))

    elif chart_type == "area":
        if has_color:
            fig = px.area(
                plot_df, x=x_col, y=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Scatter(
                    x=plot_df[x_col], y=plot_df[y_col], name=y_col, mode="lines",
                    fill="tonexty" if i > 0 else "tozeroy",
                    line=dict(color=THEME_COLORS[i % len(THEME_COLORS)], width=2)
                ))

    elif chart_type == "scatter":
        if has_color:
            fig = px.scatter(
                plot_df, x=x_col, y=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Scatter(
                    x=plot_df[x_col], y=plot_df[y_col], name=y_col, mode="markers",
                    marker=dict(color=THEME_COLORS[i % len(THEME_COLORS)], size=8)
                ))

    elif chart_type == "pie":
        # Pie chart makes sense with a single y column and categories on x
        y_col_to_use = valid_y_cols[0]
        # Handle group column as slices if single Y
        slice_col = color_col if (color_col and color_col in plot_df.columns) else x_col
        fig = px.pie(
            plot_df, names=slice_col, values=y_col_to_use,
            color_discrete_sequence=THEME_COLORS, hole=0.4
        )
        fig.update_traces(textinfo="percent+label")

    elif chart_type == "box":
        # Box plot is best on unaggregated data
        if has_color:
            fig = px.box(
                df, x=x_col, y=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Box(
                    y=df[y_col], x=df[x_col] if x_col in df.columns else None, name=y_col,
                    marker_color=THEME_COLORS[i % len(THEME_COLORS)]
                ))

    elif chart_type == "histogram":
        if has_color:
            fig = px.histogram(
                df, x=valid_y_cols[0], color=color_col,
                color_discrete_sequence=THEME_COLORS, barmode="overlay"
            )
        else:
            for i, y_col in enumerate(valid_y_cols):
                fig.add_trace(go.Histogram(
                    x=df[y_col], name=y_col,
                    marker_color=THEME_COLORS[i % len(THEME_COLORS)],
                    opacity=0.75
                ))
            fig.update_layout(barmode="overlay")

    elif chart_type == "heatmap":
        # Let's generate a correlation matrix or a pivot heatmap if possible
        # Check if we have numeric columns
        numeric_df = df[valid_y_cols].select_dtypes(include=['number'])
        if len(valid_y_cols) > 1 and not numeric_df.empty:
            corr = numeric_df.corr()
            fig = px.imshow(
                corr, text_auto=True, 
                color_continuous_scale="RdBu",
                color_continuous_midpoint=0
            )
        else:
            # Simple 2D count/sum heatmap if x and color columns are specified
            if color_col and color_col in df.columns:
                pivot_df = df.pivot_table(
                    index=x_col, columns=color_col, values=valid_y_cols[0], 
                    aggfunc='sum' if agg_func == "Sum" else 'count', fill_value=0
                )
                fig = px.imshow(
                    pivot_df, text_auto=True,
                    color_continuous_scale="Viridis"
                )
            else:
                # Return empty/fallback annotation
                fig.add_annotation(
                    text="Heatmap requires either multiple numeric Y columns or a Group By column.",
                    xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False
                )

    style_layout(fig, dark_mode)
    return fig

def style_layout(fig: go.Figure, dark_mode: bool):
    """
    Applies custom styling to the chart layout to give it a premium finish.
    """
    bg_color = DARK_PLOT_BG if dark_mode else "#ffffff"
    paper_color = DARK_PAPER_BG if dark_mode else "#fdfdfd"
    text_color = TEXT_COLOR if dark_mode else "#212529"
    grid_color = GRID_COLOR if dark_mode else "#e9ecef"
    
    fig.update_layout(
        plot_bgcolor=bg_color,
        paper_bgcolor=paper_color,
        font=dict(family="Inter, system-ui, sans-serif", color=text_color),
        margin=dict(l=40, r=40, t=50, b=40),
        xaxis=dict(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            showgrid=True,
            linecolor=grid_color
        ),
        yaxis=dict(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            showgrid=True,
            linecolor=grid_color
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            bordercolor="rgba(0,0,0,0)",
            font=dict(color=text_color)
        ),
        hovermode="closest"
    )
