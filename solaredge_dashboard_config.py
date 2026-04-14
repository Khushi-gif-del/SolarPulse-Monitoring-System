#!/usr/bin/env python3
"""
SolarEdge Dashboard Configuration
Enhances the SolarPulse application with SolarEdge-specific styling and features
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import numpy as np

def apply_solaredge_theme():
    """Apply SolarEdge-specific styling to the dashboard"""
    
    st.markdown("""
    <style>
    /* SolarEdge Brand Colors */
    :root {
        --solaredge-orange: #ff8000;
        --solaredge-blue: #0066cc;
        --solaredge-dark: #0b1e33;
        --solaredge-light: #f4f6f8;
    }
    
    /* SolarEdge Header Styling */
    .solaredge-header {
        background: linear-gradient(135deg, #0b1e33, #1a2a3a);
        color: white;
        padding: 20px;
        border-radius: 12px;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        border-left: 6px solid #ff8000;
    }
    
    .solaredge-title {
        color: #ff8000 !important;
        font-weight: 800 !important;
        font-size: 2.5rem !important;
        letter-spacing: -1px !important;
    }
    
    .solaredge-subtitle {
        color: #ffffff !important;
        opacity: 0.8 !important;
        font-size: 1.1rem !important;
    }
    
    /* SolarEdge KPI Cards */
    .solaredge-kpi {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid #e1e4e8;
        height: 100%;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    
    .solaredge-kpi:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0,0,0,0.15);
    }
    
    .solaredge-kpi-value {
        font-size: 2rem;
        font-weight: 800;
        color: #0b1e33;
        margin-bottom: 5px;
    }
    
    .solaredge-kpi-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        color: #718096;
        font-weight: 700;
        letter-spacing: 1px;
    }
    
    .solaredge-kpi-subtext {
        font-size: 0.85rem;
        color: #4a5568;
        margin-top: 10px;
    }
    
    /* SolarEdge Status Indicators */
    .solaredge-status {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
    }
    
    .status-online { background: #c6f6d5; color: #22543d; }
    .status-offline { background: #fed7d7; color: #822727; }
    .status-warning { background: #fef08a; color: #744210; }
    
    /* SolarEdge Charts */
    .solaredge-chart {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid #e1e4e8;
    }
    
    /* SolarEdge Buttons */
    .solaredge-btn {
        background: #ff8000 !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        padding: 12px 24px !important;
        transition: all 0.3s ease !important;
    }
    
    .solaredge-btn:hover {
        background: #e67300 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(255, 128, 0, 0.3) !important;
    }
    
    /* SolarEdge Tables */
    .solaredge-table {
        background: white;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid #e1e4e8;
    }
    
    /* SolarEdge Alerts */
    .solaredge-alert {
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 20px;
    }
    
    .solaredge-success {
        background: #d1fae5;
        border: 1px solid #a7f3d0;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 20px;
    }
    
    .solaredge-error {
        background: #fee2e2;
        border: 1px solid #fecaca;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 20px;
    }
    
    /* SolarEdge Typography */
    .solaredge-h1 { font-size: 2.5rem; font-weight: 800; color: #0b1e33; }
    .solaredge-h2 { font-size: 2rem; font-weight: 700; color: #0b1e33; }
    .solaredge-h3 { font-size: 1.5rem; font-weight: 700; color: #0b1e33; }
    .solaredge-h4 { font-size: 1.25rem; font-weight: 700; color: #0b1e33; }
    
    /* SolarEdge Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1e33, #1a2a3a) !important;
        border-right: 1px solid #2d3748 !important;
    }
    
    [data-testid="stSidebar"] .css-1d391kg {
        color: white !important;
    }
    
    /* SolarEdge Progress Bars */
    .solaredge-progress {
        height: 8px;
        background: #e2e8f0;
        border-radius: 4px;
        overflow: hidden;
    }
    
    .solaredge-progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #ff8000, #ff6b00);
        width: 0%;
        transition: width 0.5s ease;
    }
    
    /* SolarEdge Icons */
    .solaredge-icon {
        font-size: 2rem;
        color: #ff8000;
        margin-bottom: 10px;
    }
    
    /* SolarEdge Grid Layout */
    .solaredge-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 20px;
        margin-bottom: 30px;
    }
    
    /* Hide Streamlit Elements */
    #MainMenu { display: none !important; }
    footer { display: none !important; }
    header { display: none !important; }
    
    </style>
    """, unsafe_allow_html=True)

def render_solaredge_header(site_name, site_id, capacity_kw, status="ONLINE"):
    """Render a SolarEdge-style header for site pages"""
    
    status_class = "status-online" if status == "ONLINE" else "status-offline"
    
    st.markdown(f"""
    <div class="solaredge-header">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h1 class="solaredge-title">{site_name}</h1>
                <p class="solaredge-subtitle">Site ID: {site_id} | Capacity: {capacity_kw} kWp | SolarEdge Monitoring</p>
            </div>
            <div>
                <span class="solaredge-status {status_class}">{status}</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def create_solaredge_kpi_card(label, value, subtext="", icon="📊", trend="+2%"):
    """Create a SolarEdge-style KPI card"""
    
    st.markdown(f"""
    <div class="solaredge-kpi">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
            <div class="solaredge-icon">{icon}</div>
            <div style="text-align: right;">
                <div style="font-size: 0.8rem; color: #718096; font-weight: 600;">{trend}</div>
            </div>
        </div>
        <div class="solaredge-kpi-value">{value}</div>
        <div class="solaredge-kpi-label">{label}</div>
        <div class="solaredge-kpi-subtext">{subtext}</div>
    </div>
    """, unsafe_allow_html=True)

def create_solaredge_chart_layout():
    """Create a SolarEdge-style chart layout"""
    
    st.markdown("""
    <div class="solaredge-chart">
    """, unsafe_allow_html=True)

def close_solaredge_chart_layout():
    """Close the SolarEdge chart layout"""
    
    st.markdown("""
    </div>
    """, unsafe_allow_html=True)

def render_solaredge_performance_summary(df, site_name):
    """Render a SolarEdge-style performance summary"""
    
    if df.empty:
        st.warning("No performance data available.")
        return
    
    # Calculate key metrics
    total_energy = df['actual_generation_kwh'].sum()
    avg_pr = df['performance_ratio'].mean()
    max_daily = df['actual_generation_kwh'].max()
    avg_daily = df['actual_generation_kwh'].mean()
    
    # Create SolarEdge-style KPI cards
    st.markdown('<div class="solaredge-grid">', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        create_solaredge_kpi_card("Total Energy", f"{total_energy:,.0f} kWh", "Lifetime Production", "⚡", "+5%")
    
    with col2:
        create_solaredge_kpi_card("Performance Ratio", f"{avg_pr:.1%}", "System Efficiency", "📈", "+1.2%")
    
    with col3:
        create_solaredge_kpi_card("Max Daily", f"{max_daily:.1f} kWh", "Peak Production Day", "☀️", "Today")
    
    with col4:
        create_solaredge_kpi_card("Avg Daily", f"{avg_daily:.1f} kWh", "Daily Average", "📊", "Last 30 Days")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Create SolarEdge-style charts
    st.markdown('<h3 class="solaredge-h3">📊 Production Analysis</h3>', unsafe_allow_html=True)
    
    # Daily Production Chart
    create_solaredge_chart_layout()
    fig_daily = px.bar(df.tail(30), x='date', y='actual_generation_kwh',
                       title=f"Daily Production - Last 30 Days",
                       color_discrete_sequence=['#ff8000'])
    fig_daily.update_layout(template="plotly_white", height=400,
                           xaxis_title="Date", yaxis_title="Energy (kWh)")
    st.plotly_chart(fig_daily, use_container_width=True)
    close_solaredge_chart_layout()
    
    # Performance Ratio Trend
    st.markdown('<h3 class="solaredge-h3">📈 Performance Trends</h3>', unsafe_allow_html=True)
    create_solaredge_chart_layout()
    fig_pr = px.line(df.tail(30), x='date', y='performance_ratio',
                     title="Performance Ratio Trend",
                     color_discrete_sequence=['#0066cc'])
    fig_pr.update_layout(template="plotly_white", height=400,
                        xaxis_title="Date", yaxis_title="Performance Ratio")
    st.plotly_chart(fig_pr, use_container_width=True)
    close_solaredge_chart_layout()

def render_solaredge_optimizer_dashboard(df, site_name):
    """Render a SolarEdge-style optimizer dashboard"""
    
    if df.empty:
        st.warning("No optimizer data available.")
        return
    
    st.markdown('<h3 class="solaredge-h3">🔧 Optimizer Performance</h3>', unsafe_allow_html=True)
    
    # Optimizer Summary
    total_optimizers = df['optimizer_id'].nunique()
    avg_generation = df['generation_wh'].mean()
    avg_voltage = df['voltage_v'].mean()
    
    st.markdown('<div class="solaredge-grid">', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        create_solaredge_kpi_card("Total Optimizers", f"{total_optimizers}", "String Configuration", "🔌", "Active")
    
    with col2:
        create_solaredge_kpi_card("Avg Generation", f"{avg_generation:.0f} Wh", "Per Optimizer", "⚡", "Optimal")
    
    with col3:
        create_solaredge_kpi_card("Avg Voltage", f"{avg_voltage:.1f} V", "Output Voltage", "🔋", "Stable")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Optimizer Performance Chart
    create_solaredge_chart_layout()
    optimizer_summary = df.groupby('optimizer_id')['generation_wh'].mean().reset_index()
    optimizer_summary = optimizer_summary.sort_values('generation_wh', ascending=False).head(20)
    
    fig_opt = px.bar(optimizer_summary, x='optimizer_id', y='generation_wh',
                     title="Top 20 Optimizers by Performance",
                     color_discrete_sequence=['#0066cc'])
    fig_opt.update_layout(template="plotly_white", height=400,
                         xaxis_title="Optimizer ID", yaxis_title="Average Generation (Wh)")
    st.plotly_chart(fig_opt, use_container_width=True)
    close_solaredge_chart_layout()

def render_solaredge_inverter_dashboard(df, site_name):
    """Render a SolarEdge-style inverter dashboard"""
    
    if df.empty:
        st.warning("No inverter data available.")
        return
    
    st.markdown('<h3 class="solaredge-h3">⚡ Inverter Performance</h3>', unsafe_allow_html=True)
    
    # Inverter Summary
    avg_power = df['power_kw'].mean()
    avg_voltage = df['voltage'].mean()
    avg_efficiency = df['efficiency'].mean()
    max_power = df['power_kw'].max()
    
    st.markdown('<div class="solaredge-grid">', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        create_solaredge_kpi_card("Avg Power", f"{avg_power:.1f} kW", "Continuous Output", "⚡", "Optimal")
    
    with col2:
        create_solaredge_kpi_card("Max Power", f"{max_power:.1f} kW", "Peak Output", "🔥", "Today")
    
    with col3:
        create_solaredge_kpi_card("Efficiency", f"{avg_efficiency:.1f}%", "Conversion Rate", "🔄", "Excellent")
    
    with col4:
        create_solaredge_kpi_card("Voltage", f"{avg_voltage:.0f} V", "DC Input", "🔋", "Stable")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Power Output Chart
    create_solaredge_chart_layout()
    fig_power = px.line(df.tail(168), x='date', y='power_kw',
                        title="Power Output - Last 7 Days",
                        color_discrete_sequence=['#ff8000'])
    fig_power.update_layout(template="plotly_white", height=400,
                           xaxis_title="Time", yaxis_title="Power (kW)")
    st.plotly_chart(fig_power, use_container_width=True)
    close_solaredge_chart_layout()

def render_solaredge_alerts():
    """Render SolarEdge-style alerts and notifications"""
    
    st.markdown('<h3 class="solaredge-h3">🚨 System Alerts</h3>', unsafe_allow_html=True)
    
    # Sample alerts (in real implementation, these would come from monitoring)
    alerts = [
        {"type": "success", "message": "All systems operating within optimal parameters", "time": "2 minutes ago"},
        {"type": "info", "message": "Scheduled maintenance due in 15 days", "time": "1 hour ago"},
        {"type": "warning", "message": "Minor voltage fluctuation detected on String 3", "time": "3 hours ago"},
        {"type": "info", "message": "Performance ratio improved by 2.1% this week", "time": "1 day ago"}
    ]
    
    for alert in alerts:
        if alert["type"] == "success":
            st.markdown(f"""
            <div class="solaredge-success">
                <strong>✅ {alert['message']}</strong><br>
                <small style="color: #22543d;">{alert['time']}</small>
            </div>
            """, unsafe_allow_html=True)
        elif alert["type"] == "warning":
            st.markdown(f"""
            <div class="solaredge-alert">
                <strong>⚠️ {alert['message']}</strong><br>
                <small style="color: #744210;">{alert['time']}</small>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="solaredge-alert">
                <strong>ℹ️ {alert['message']}</strong><br>
                <small style="color: #744210;">{alert['time']}</small>
            </div>
            """, unsafe_allow_html=True)

def render_solaredge_footer():
    """Render SolarEdge-style footer"""
    
    st.markdown("""
    <div style="margin-top: 50px; padding: 20px; background: #0b1e33; color: white; border-radius: 12px; text-align: center;">
        <h3 style="margin: 0; color: #ff8000;">SolarEdge Monitoring Platform</h3>
        <p style="margin: 10px 0 0 0; opacity: 0.8;">Advanced Solar Monitoring & Analytics</p>
        <p style="margin: 10px 0 0 0; font-size: 0.8rem; opacity: 0.6;">
            © 2024 SolarEdge Technologies, Inc. | All Rights Reserved
        </p>
    </div>
    """, unsafe_allow_html=True)

# SolarEdge Color Palette
SOLAREDGE_COLORS = {
    'primary': '#ff8000',
    'secondary': '#0066cc',
    'dark': '#0b1e33',
    'light': '#f4f6f8',
    'success': '#22543d',
    'warning': '#744210',
    'danger': '#822727'
}

# SolarEdge Typography Scale
SOLAREDGE_FONTS = {
    'h1': '2.5rem',
    'h2': '2rem',
    'h3': '1.5rem',
    'h4': '1.25rem',
    'body': '1rem',
    'small': '0.875rem',
    'caption': '0.75rem'
}

if __name__ == "__main__":
    st.set_page_config(page_title="SolarEdge Dashboard", page_icon="☀️", layout="wide")
    apply_solaredge_theme()
    st.title("SolarEdge Dashboard Configuration")
    st.write("This module provides SolarEdge-specific styling and components for the SolarPulse application.")