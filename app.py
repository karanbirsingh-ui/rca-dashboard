import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# ─── Page Config ───
st.set_page_config(
    page_title="Performance Marketing RCA Dashboard",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
    
    html, body, [class*="st-"] { font-family: 'DM Sans', sans-serif; }
    
    .kpi-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 20px;
        color: white;
        text-align: center;
        border: 1px solid rgba(255,255,255,0.08);
    }
    .kpi-value { font-size: 28px; font-weight: 700; margin: 4px 0; }
    .kpi-label { font-size: 12px; opacity: 0.7; text-transform: uppercase; letter-spacing: 1px; }
    .kpi-delta-pos { color: #00e676; font-size: 14px; font-weight: 500; }
    .kpi-delta-neg { color: #ff5252; font-size: 14px; font-weight: 500; }
    
    .breadcrumb {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 10px 16px;
        margin-bottom: 16px;
        font-size: 14px;
        color: #555;
    }
    .breadcrumb a { color: #1976d2; text-decoration: none; cursor: pointer; }
    
    div[data-testid="stMetric"] {
        background: #fafbfc;
        border: 1px solid #e8e8e8;
        border-radius: 10px;
        padding: 12px 16px;
    }
    
    .drill-hint {
        background: #e3f2fd;
        border-left: 4px solid #1976d2;
        padding: 10px 14px;
        border-radius: 0 8px 8px 0;
        margin: 8px 0 16px 0;
        font-size: 14px;
    }
</style>
""", unsafe_allow_html=True)


# ─── Data Loading ───
@st.cache_data(ttl=300)
def load_data():
    """Load data from CSV. Replace this with Google Sheets connector for live updates."""
    # OPTION 1: Local CSV (default)
    df = pd.read_csv("data.csv")
    
    # OPTION 2: Google Sheets (uncomment and replace URL)
    # SHEET_URL = "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/export?format=csv"
    # df = pd.read_csv(SHEET_URL)
    
    df["Install Period Weekly"] = pd.to_datetime(df["Install Period Weekly"])
    df["Week"] = df["Install Period Weekly"].dt.strftime("%Y-%m-%d")
    
    # Clean numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(0)
    
    return df


def weighted_avg(df, value_col, weight_col="Installs"):
    """Compute weighted average (by installs) for rate metrics."""
    total_w = df[weight_col].sum()
    if total_w == 0:
        return 0
    return (df[value_col] * df[weight_col]).sum() / total_w


def aggregate_metrics(df):
    """Aggregate key metrics from a filtered dataframe."""
    installs = df["Installs"].sum()
    cost = df["Total_Cost ($)"].sum()
    cpi = cost / installs if installs > 0 else 0
    
    # Weighted averages for rate metrics
    metrics = {
        "Installs": installs,
        "Spend ($)": cost,
        "CPI ($)": cpi,
        "Activation%": weighted_avg(df, "Activation% D7") * 100,
        "Conversion%": weighted_avg(df, "Conversion% D7") * 100,
        "ARPU ($)": weighted_avg(df, "ARPU($) D7"),
        "Listening%": weighted_avg(df, "Listening % D7") * 100,
        "LDAU%": weighted_avg(df, "LDAU % D7") * 100,
        "Bingers%": weighted_avg(df, "Bingers% D7") * 100,
        "Ads ARPU ($)": weighted_avg(df, "Ads ARPU D7"),
        "Avg Playtime (Hrs)": weighted_avg(df, "Avg Playtime (Hours) D7"),
        "FSW%": weighted_avg(df, "UID - FSW % D7") * 100,
    }
    return metrics


def compute_wow_change(current_metrics, prev_metrics):
    """Compute week-over-week % change."""
    changes = {}
    for key in current_metrics:
        curr = current_metrics[key]
        prev = prev_metrics.get(key, 0)
        if prev and prev != 0:
            changes[key] = ((curr - prev) / abs(prev)) * 100
        else:
            changes[key] = None
    return changes


def render_kpi_cards(metrics, changes, cols_per_row=6):
    """Render KPI cards with WoW deltas."""
    items = list(metrics.items())
    for i in range(0, len(items), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, col in enumerate(cols):
            idx = i + j
            if idx >= len(items):
                break
            key, value = items[idx]
            change = changes.get(key)
            
            # Format values
            if "%" in key:
                val_str = f"{value:.2f}%"
            elif "$" in key or key in ["CPI ($)", "ARPU ($)", "Ads ARPU ($)"]:
                val_str = f"${value:,.2f}"
            elif key == "Installs":
                val_str = f"{value:,.0f}"
            elif key == "Spend ($)":
                val_str = f"${value:,.0f}"
            else:
                val_str = f"{value:,.2f}"
            
            # Delta formatting — for CPI, lower is better
            lower_is_better = key in ["CPI ($)", "Spend ($)"]
            if change is not None:
                is_good = (change < 0) if lower_is_better else (change > 0)
                arrow = "▲" if change > 0 else "▼"
                delta_class = "kpi-delta-pos" if is_good else "kpi-delta-neg"
                delta_str = f'<div class="{delta_class}">{arrow} {abs(change):.1f}% WoW</div>'
            else:
                delta_str = '<div style="font-size:12px;opacity:0.5;">—</div>'
            
            with col:
                st.markdown(f"""
                <div class="kpi-card">
                    <div class="kpi-label">{key}</div>
                    <div class="kpi-value">{val_str}</div>
                    {delta_str}
                </div>
                """, unsafe_allow_html=True)


def build_breakdown_table(df, group_col, current_week, prev_week):
    """Build a comparison table grouped by a dimension."""
    curr = df[df["Week"] == current_week]
    prev = df[df["Week"] == prev_week] if prev_week else pd.DataFrame()
    
    key_metrics = [
        ("Installs", "sum", "Installs"),
        ("Total_Cost ($)", "sum", "Spend ($)"),
        ("Activation% D7", "wavg", "Activation%"),
        ("Conversion% D7", "wavg", "Conversion%"),
        ("ARPU($) D7", "wavg", "ARPU ($)"),
        ("Ads ARPU D7", "wavg", "Ads ARPU ($)"),
        ("Avg Playtime (Hours) D7", "wavg", "Avg Playtime"),
        ("Listening % D7", "wavg", "Listening%"),
    ]
    
    rows = []
    for name, grp in curr.groupby(group_col):
        row = {group_col: name}
        installs = grp["Installs"].sum()
        cost = grp["Total_Cost ($)"].sum()
        row["Installs"] = installs
        row["Spend ($)"] = cost
        row["CPI ($)"] = cost / installs if installs > 0 else 0
        
        for orig_col, agg, display_name in key_metrics:
            if agg == "wavg":
                row[display_name] = weighted_avg(grp, orig_col)
            elif agg == "sum":
                pass  # already handled
        
        # WoW change
        if not prev.empty:
            prev_grp = prev[prev[group_col] == name]
            if not prev_grp.empty:
                prev_installs = prev_grp["Installs"].sum()
                prev_cost = prev_grp["Total_Cost ($)"].sum()
                row["Installs WoW%"] = ((installs - prev_installs) / prev_installs * 100) if prev_installs else None
                row["Spend WoW%"] = ((cost - prev_cost) / prev_cost * 100) if prev_cost else None
                prev_arpu = weighted_avg(prev_grp, "ARPU($) D7")
                curr_arpu = row["ARPU ($)"]
                row["ARPU WoW%"] = ((curr_arpu - prev_arpu) / prev_arpu * 100) if prev_arpu else None
            else:
                row["Installs WoW%"] = None
                row["Spend WoW%"] = None
                row["ARPU WoW%"] = None
        
        rows.append(row)
    
    result = pd.DataFrame(rows)
    if not result.empty:
        result = result.sort_values("Spend ($)", ascending=False)
    return result


def color_wow(val):
    """Color WoW% cells red/green."""
    if pd.isna(val) or val is None:
        return ""
    color = "#00c853" if val > 0 else "#ff1744" if val < 0 else "#666"
    return f"color: {color}; font-weight: 600;"


def format_table(df_display):
    """Style the breakdown table."""
    wow_cols = [c for c in df_display.columns if "WoW%" in c]
    pct_cols = [c for c in df_display.columns if "%" in c and "WoW" not in c]
    dollar_cols = [c for c in df_display.columns if "$" in c]
    
    styler = df_display.style
    
    # Color WoW columns
    for col in wow_cols:
        styler = styler.map(color_wow, subset=[col])
    
    # Format numbers
    format_dict = {}
    for col in df_display.columns:
        if "WoW%" in col:
            format_dict[col] = "{:+.1f}%"
        elif col in ["Installs"]:
            format_dict[col] = "{:,.0f}"
        elif "$" in col:
            format_dict[col] = "${:,.2f}"
        elif "%" in col:
            format_dict[col] = "{:.2%}"
        elif col in ["Avg Playtime"]:
            format_dict[col] = "{:.2f}h"
    
    styler = styler.format(format_dict, na_rep="—")
    return styler


# ─── Trend Chart ───
def render_trend_chart(df, metric_col, display_name, group_col=None, group_val=None):
    """Render a weekly trend line chart."""
    filtered = df.copy()
    if group_col and group_val:
        filtered = filtered[filtered[group_col] == group_val]
    
    if metric_col == "CPI ($)":
        weekly = filtered.groupby("Week").apply(
            lambda x: x["Total_Cost ($)"].sum() / x["Installs"].sum() if x["Installs"].sum() > 0 else 0
        ).reset_index(name=display_name)
    elif metric_col in ["Installs", "Total_Cost ($)"]:
        weekly = filtered.groupby("Week")[metric_col].sum().reset_index(name=display_name)
    else:
        weekly = filtered.groupby("Week").apply(
            lambda x: weighted_avg(x, metric_col)
        ).reset_index(name=display_name)
    
    weekly = weekly.sort_values("Week")
    
    fig = px.line(weekly, x="Week", y=display_name, markers=True)
    fig.update_layout(
        height=300,
        margin=dict(l=0, r=0, t=30, b=0),
        xaxis_title="",
        yaxis_title=display_name,
        template="plotly_white",
        hovermode="x unified",
    )
    fig.update_traces(line_color="#1976d2", line_width=2.5, marker_size=6)
    return fig


# ═══════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════

df = load_data()
weeks = sorted(df["Week"].unique(), reverse=True)

# ─── Sidebar ───
with st.sidebar:
    st.markdown("## 🔍 RCA Controls")
    st.markdown("---")
    
    selected_week = st.selectbox("📅 Select Week", weeks, index=0)
    prev_week_idx = weeks.index(selected_week) + 1 if weeks.index(selected_week) + 1 < len(weeks) else None
    prev_week = weeks[prev_week_idx] if prev_week_idx is not None else None
    
    st.caption(f"Comparing **{selected_week}** vs **{prev_week or 'N/A'}**")
    st.markdown("---")
    
    # Metric to focus RCA on
    rca_metric = st.selectbox("🎯 RCA Focus Metric", [
        "CPI ($)", "ARPU ($)", "Conversion%", "Activation%", 
        "Installs", "Spend ($)", "Listening%", "Avg Playtime"
    ])
    
    st.markdown("---")
    
    # Filter: min installs threshold
    min_installs = st.slider("Min Installs (filter noise)", 0, 500, 50, 10)
    
    st.markdown("---")
    st.markdown("### 📖 How to Use")
    st.markdown("""
    1. **Pick a week** to analyze
    2. **Check KPIs** — spot what's off
    3. **Drill into Platform** → Media Source → Show
    4. Tables are sorted by spend — WoW changes are color-coded
    5. 🔴 Red = worse, 🟢 Green = better
    """)

# ─── Header ───
st.markdown("# 🔍 Performance Marketing RCA Dashboard")
st.markdown(f"**Week of {selected_week}** | Compared to {prev_week or 'N/A'} | Focus: `{rca_metric}`")

# ─── Overall KPIs ───
curr_df = df[df["Week"] == selected_week]
prev_df = df[df["Week"] == prev_week] if prev_week else pd.DataFrame()

curr_metrics = aggregate_metrics(curr_df)
prev_metrics = aggregate_metrics(prev_df) if not prev_df.empty else {}
wow_changes = compute_wow_change(curr_metrics, prev_metrics)

render_kpi_cards(curr_metrics, wow_changes)

st.markdown("")

# ─── Trend Charts Row ───
st.markdown("### 📈 Weekly Trends")
tc1, tc2, tc3, tc4 = st.columns(4)
with tc1:
    st.plotly_chart(render_trend_chart(df, "Installs", "Installs"), use_container_width=True)
with tc2:
    st.plotly_chart(render_trend_chart(df, "CPI ($)", "CPI ($)"), use_container_width=True)
with tc3:
    st.plotly_chart(render_trend_chart(df, "ARPU($) D7", "ARPU ($)"), use_container_width=True)
with tc4:
    st.plotly_chart(render_trend_chart(df, "Conversion% D7", "Conversion%"), use_container_width=True)

st.markdown("---")

# ═══════════════════════════════════════════
#  DRILL-DOWN LEVEL 1: PLATFORM
# ═══════════════════════════════════════════

st.markdown("### 🔽 Level 1 — Platform Breakdown")
st.markdown('<div class="drill-hint">👆 Click a row to drill into that platform\'s media sources</div>', unsafe_allow_html=True)

platform_table = build_breakdown_table(df, "Platform", selected_week, prev_week)
if not platform_table.empty:
    st.dataframe(
        format_table(platform_table),
        use_container_width=True,
        hide_index=True,
        height=140,
    )

# Platform selection for drill-down
selected_platform = st.selectbox(
    "⬇️ Drill into Platform", 
    ["All"] + sorted(curr_df["Platform"].unique().tolist()),
    key="platform_select"
)

filtered_df = df if selected_platform == "All" else df[df["Platform"] == selected_platform]
filtered_curr = curr_df if selected_platform == "All" else curr_df[curr_df["Platform"] == selected_platform]

st.markdown("---")

# ═══════════════════════════════════════════
#  DRILL-DOWN LEVEL 2: MEDIA SOURCE
# ═══════════════════════════════════════════

breadcrumb_parts = ["Overall"]
if selected_platform != "All":
    breadcrumb_parts.append(selected_platform)

st.markdown(f"### 🔽 Level 2 — Media Source Breakdown")
st.markdown(f"**Path:** {' → '.join(breadcrumb_parts)}")

media_table = build_breakdown_table(filtered_df, "Media Source", selected_week, prev_week)
if not media_table.empty:
    # Filter low-volume noise
    media_table = media_table[media_table["Installs"] >= min_installs]
    st.dataframe(
        format_table(media_table),
        use_container_width=True,
        hide_index=True,
    )

# Media Source selection
media_sources = sorted(filtered_curr["Media Source"].dropna().unique().tolist())
selected_media = st.selectbox(
    "⬇️ Drill into Media Source",
    ["All"] + media_sources,
    key="media_select"
)

if selected_media != "All":
    filtered_df = filtered_df[filtered_df["Media Source"] == selected_media]
    filtered_curr = filtered_curr[filtered_curr["Media Source"] == selected_media]
    breadcrumb_parts.append(selected_media)

st.markdown("---")

# ═══════════════════════════════════════════
#  DRILL-DOWN LEVEL 3: SHOW
# ═══════════════════════════════════════════

st.markdown(f"### 🔽 Level 3 — Show Breakdown")
st.markdown(f"**Path:** {' → '.join(breadcrumb_parts)}")

show_table = build_breakdown_table(filtered_df, "First Listening Show Title", selected_week, prev_week)
if not show_table.empty:
    show_table = show_table[show_table["Installs"] >= min_installs]
    show_table = show_table.rename(columns={"First Listening Show Title": "Show"})
    
    # Highlight top issues: sort by worst WoW change in the focus metric
    wow_col_map = {
        "CPI ($)": "Spend WoW%",  # proxy
        "ARPU ($)": "ARPU WoW%",
        "Installs": "Installs WoW%",
        "Spend ($)": "Spend WoW%",
    }
    sort_col = wow_col_map.get(rca_metric, "ARPU WoW%")
    if sort_col in show_table.columns:
        show_table = show_table.sort_values(sort_col, ascending=True, na_position="last")
    
    st.dataframe(
        format_table(show_table),
        use_container_width=True,
        hide_index=True,
    )
    
    # Show-level detail
    shows_in_view = show_table["Show"].tolist()
    if shows_in_view:
        selected_show = st.selectbox(
            "🔎 Deep-dive into Show",
            ["None"] + shows_in_view[:30],
            key="show_select"
        )
        
        if selected_show != "None":
            breadcrumb_parts.append(selected_show)
            st.markdown("---")
            st.markdown(f"### 📊 Deep Dive — {selected_show}")
            st.markdown(f"**Path:** {' → '.join(breadcrumb_parts)}")
            
            show_df = filtered_df[filtered_df["First Listening Show Title"] == selected_show]
            
            # Weekly trend for this show
            t1, t2 = st.columns(2)
            with t1:
                st.markdown("**Installs Trend**")
                weekly_installs = show_df.groupby("Week")["Installs"].sum().reset_index()
                weekly_installs = weekly_installs.sort_values("Week")
                fig = px.bar(weekly_installs, x="Week", y="Installs")
                fig.update_layout(height=280, margin=dict(l=0,r=0,t=10,b=0), template="plotly_white")
                fig.update_traces(marker_color="#1976d2")
                st.plotly_chart(fig, use_container_width=True)
            
            with t2:
                st.markdown("**ARPU Trend**")
                weekly_arpu = show_df.groupby("Week").apply(
                    lambda x: weighted_avg(x, "ARPU($) D7")
                ).reset_index(name="ARPU ($)")
                weekly_arpu = weekly_arpu.sort_values("Week")
                fig = px.line(weekly_arpu, x="Week", y="ARPU ($)", markers=True)
                fig.update_layout(height=280, margin=dict(l=0,r=0,t=10,b=0), template="plotly_white")
                fig.update_traces(line_color="#00c853", line_width=2.5)
                st.plotly_chart(fig, use_container_width=True)
            
            # Media source breakdown for this show
            st.markdown("**Media Source Performance for this Show**")
            show_media = build_breakdown_table(
                show_df, "Media Source", selected_week, prev_week
            )
            if not show_media.empty:
                show_media = show_media[show_media["Installs"] >= 1]
                st.dataframe(format_table(show_media), use_container_width=True, hide_index=True)

else:
    st.info("No data matches the current filters.")


# ─── Footer ───
st.markdown("---")
st.caption(
    f"Data: {df['Week'].min()} to {df['Week'].max()} | "
    f"{len(df):,} rows | {df['First Listening Show Title'].nunique():,} shows | "
    f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
)
