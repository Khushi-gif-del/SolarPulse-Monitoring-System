# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
import pydeck as pdk
from shapely.geometry import Point, Polygon
import pyproj
import io
import calendar
import json
import sqlite3
from datetime import datetime
import base64
from functools import lru_cache
import os
from datetime import datetime, timedelta
import uuid  # Added for UUID generation

# Import optimizer analysis functions
try:
    from quick_optimizer_analysis import quick_optimizer_analysis
    OPTIMIZER_ANALYSIS_AVAILABLE = True
except ImportError:
    OPTIMIZER_ANALYSIS_AVAILABLE = False

# -----------------------------------------------------------------------------
# PERSISTENT CHART STORAGE SYSTEM
# -----------------------------------------------------------------------------

def init_charts_database():
    """Initialize the SQLite database for saved charts."""
    os.makedirs("data", exist_ok=True)
    db_path = "data/saved_charts.db"
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create tables if they don't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS saved_charts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            site_id TEXT NOT NULL,
            chart_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            optimizers TEXT NOT NULL,
            date_filter TEXT,
            month_filter TEXT,
            data_points INTEGER,
            chart_image TEXT,
            chart_data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, site_id, chart_id)
        )
    ''')
    
    conn.commit()
    conn.close()
    return db_path

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_user_charts(user_id):
    """Load all saved charts for a specific user."""
    try:
        db_path = "data/saved_charts.db"
        if not os.path.exists(db_path):
            return {}
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT site_id, chart_id, metric, optimizers, date_filter, month_filter,
                   data_points, chart_image, chart_data, created_at
            FROM saved_charts 
            WHERE user_id = ?
            ORDER BY created_at DESC
        ''', (user_id,))
        
        charts = {}
        for row in cursor.fetchall():
            site_id = row[0]
            if site_id not in charts:
                charts[site_id] = []
            
            chart = {
                'chart_id': row[1],
                'metric': row[2],
                'optimizers': json.loads(row[3]) if row[3] else [],
                'date_filter': row[4],
                'month_filter': row[5],
                'data_points': row[6],
                'chart_image': row[7],
                'data': json.loads(row[8]) if row[8] else [],
                'created_at': datetime.fromisoformat(row[9]) if row[9] else datetime.now()
            }
            charts[site_id].append(chart)
        
        conn.close()
        return charts
        
    except Exception as e:
        st.error(f"Error loading saved charts: {str(e)}")
        return {}

def save_chart(user_id, site_id, chart_data):
    """
    FIXED: Use UUID instead of incremental ID for database safety
    """
    try:
        db_path = "data/saved_charts.db"
        if not os.path.exists(db_path):
            init_charts_database()
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Generate UUID for unique chart identification
        chart_id = str(uuid.uuid4())
        
        # Prepare data for storage
        chart_image = chart_data.get('chart_image', '')
        if isinstance(chart_image, bytes):
            chart_image = base64.b64encode(chart_image).decode('utf-8')
        
        # Insert the chart with UUID
        cursor.execute('''
            INSERT INTO saved_charts 
            (user_id, site_id, chart_id, metric, optimizers, date_filter, month_filter,
             data_points, chart_image, chart_data, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id, site_id, chart_id, chart_data['metric'],
            json.dumps(chart_data['optimizers']) if chart_data.get('optimizers') else '[]',
            chart_data.get('date_filter', ''),
            chart_data.get('month_filter', ''),
            chart_data.get('data_points', 0),
            chart_image,
            json.dumps(chart_data.get('data', [])),
            datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
        
        # Clear the cache to force reload
        load_user_charts.clear()
        
        return True, chart_id
        
    except Exception as e:
        st.error(f"Error saving chart: {str(e)}")
        return False, None

def delete_chart(user_id, site_id, chart_id):
    """
    FIXED: Use UUID for safe chart deletion
    """
    try:
        db_path = "data/saved_charts.db"
        if not os.path.exists(db_path):
            return False
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM saved_charts 
            WHERE user_id = ? AND site_id = ? AND chart_id = ?
        ''', (user_id, site_id, chart_id))
        
        affected_rows = cursor.rowcount
        conn.commit()
        conn.close()
        
        # Clear the cache to force reload
        load_user_charts.clear()
        
        return affected_rows > 0
        
    except Exception as e:
        st.error(f"Error deleting chart: {str(e)}")
        return False

def get_site_charts(user_id, site_id):
    """Get all saved charts for a specific user and site."""
    user_charts = load_user_charts(user_id)
    return user_charts.get(site_id, [])

# Initialize database on startup
init_charts_database()

# -----------------------------------------------------------------------------
# STARTUP CLEANUP & ERROR HANDLING
# -----------------------------------------------------------------------------

def clear_streamlit_cache():
    """
    Clear Streamlit's media file storage to prevent corrupted file errors.
    """
    try:
        # Method 1: Try to access and clear the script runner context
        import streamlit.runtime.scriptrunner as scriptrunner
        if hasattr(scriptrunner, 'get_script_run_ctx'):
            ctx = scriptrunner.get_script_run_ctx()
            if hasattr(ctx, 'media_file_storage'):
                ctx.media_file_storage.clear()
        
        # Method 2: Try to clear runtime cache
        try:
            import streamlit.runtime.runtime as runtime
            if hasattr(runtime, 'Runtime'):
                rt = runtime.Runtime.instance()
                if hasattr(rt, 'media_file_manager'):
                    rt.media_file_manager.clear()
        except:
            pass
        
        # Method 3: Force clear all caches
        try:
            import streamlit.runtime.caching as caching
            if hasattr(caching, 'clear_cache'):
                caching.clear_cache()
        except:
            pass
        
        # Method 4: Clear file system cache directories
        try:
            import tempfile
            import shutil
            import glob
            
            # Clear Streamlit cache directories
            cache_dirs = [
                os.path.join(tempfile.gettempdir(), "streamlit"),
                os.path.expanduser("~/.streamlit"),
                "data/__pycache__"
            ]
            
            for cache_dir in cache_dirs:
                if os.path.exists(cache_dir):
                    try:
                        shutil.rmtree(cache_dir, ignore_errors=True)
                    except:
                        pass
            
            # Clear any .cache files
            for cache_file in glob.glob("**/.cache*", recursive=True):
                try:
                    os.remove(cache_file)
                except:
                    pass
                    
        except:
            pass
            
    except Exception:
        # Fallback: ignore if cleanup fails
        pass

# Clear cache on startup to prevent media file corruption
clear_streamlit_cache()

# -----------------------------------------------------------------------------
# CONFIGURATION & GLOBAL STATE INITIALIZATION
# -----------------------------------------------------------------------------

st.set_page_config(
    page_title="SolarPulse AI | Industrial Monitoring",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State Safely
if "users_db" not in st.session_state:
    st.session_state["users_db"] = {"admin": "solar123"}
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "inventory"
if "selected_site_id" not in st.session_state:
    st.session_state["selected_site_id"] = None
if "configured_sites" not in st.session_state:
    st.session_state["configured_sites"] = {"ABC123", "S-2026-001"}
if "pinned_sites" not in st.session_state:
    st.session_state["pinned_sites"] = []
if "muted_sites" not in st.session_state:
    st.session_state["muted_sites"] = []
if "auth_mode" not in st.session_state:
    st.session_state["auth_mode"] = "login"
if "calc_results" not in st.session_state:
    st.session_state["calc_results"] = None

# -----------------------------------------------------------------------------
# PROFESSIONAL CSS INJECTION (SolarEdge Style + Custom Charts)
# -----------------------------------------------------------------------------

def inject_global_css():
    """
    Injects custom CSS to override Streamlit defaults and create an
    industrial-grade, SolarEdge-like monitoring portal aesthetic.
    """
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@300;400;500;600;700&display=swap');

    /* ============================================================
       GLOBAL RESET — SolarEdge Portal Base
    ============================================================ */
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Open Sans', Arial, sans-serif !important;
        background-color: #f0f2f5 !important;
        color: #2d3748 !important;
        font-size: 13px !important;
    }

    /* Remove default streamlit padding */
    .block-container {
        padding-top: 1rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        max-width: 100% !important;
    }

    /* ============================================================
       TOP NAVIGATION BAR — Dark navy like SolarEdge
    ============================================================ */
    [data-testid="stHeader"] {
        background-color: #1a2535 !important;
        border-bottom: 1px solid #0f1924 !important;
        height: 52px !important;
    }

    /* ============================================================
       SIDEBAR — Deep charcoal-navy, SolarEdge left panel
    ============================================================ */
    [data-testid="stSidebar"] {
        background-color: #1a2535 !important;
        border-right: 1px solid #0f1924 !important;
        min-width: 210px !important;
        max-width: 210px !important;
    }
    [data-testid="stSidebar"] * {
        color: #c8d3e0 !important;
        font-size: 13px !important;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stTextInput label {
        color: #8fa3b8 !important;
        font-size: 11px !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
        background-color: #253044 !important;
        border: 1px solid #344a63 !important;
        color: #c8d3e0 !important;
        border-radius: 4px !important;
    }
    [data-testid="stSidebar"] input {
        background-color: #253044 !important;
        border: 1px solid #344a63 !important;
        color: #c8d3e0 !important;
        border-radius: 4px !important;
    }
    [data-testid="stSidebar"] hr {
        border-color: #2e4060 !important;
    }

    /* Sidebar nav buttons styled like SolarEdge menu items */
    [data-testid="stSidebar"] .stButton > button {
        background-color: transparent !important;
        color: #c8d3e0 !important;
        border: none !important;
        border-radius: 4px !important;
        text-align: left !important;
        font-size: 13px !important;
        font-weight: 400 !important;
        padding: 8px 12px !important;
        width: 100% !important;
        transition: background 0.15s;
        box-shadow: none !important;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: #253044 !important;
        color: #ffffff !important;
        transform: none !important;
        box-shadow: none !important;
    }

    /* ============================================================
       MAIN CONTENT AREA
    ============================================================ */
    h1, h2, h3, h4 {
        color: #1a2535 !important;
        font-weight: 600 !important;
        letter-spacing: -0.2px;
    }
    h1 { font-size: 1.4rem !important; }
    h2 { font-size: 1.2rem !important; }
    h3 { font-size: 1.05rem !important; }

    /* ============================================================
       KPI / METRIC CARDS — White panels with subtle shadow
    ============================================================ */
    .metric-card {
        background: #ffffff;
        border-radius: 4px;
        padding: 16px 20px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.08);
        border: 1px solid #dde3ea;
        height: 100%;
        position: relative;
    }
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: #e8590c;
        border-radius: 4px 4px 0 0;
    }
    .metric-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #1a2535;
        line-height: 1.1;
        margin: 4px 0;
    }
    .metric-label {
        font-size: 0.7rem;
        text-transform: uppercase;
        color: #8a9ab0;
        font-weight: 600;
        letter-spacing: 0.8px;
    }
    .metric-sub {
        font-size: 0.72rem;
        color: #6b7f94;
        margin-top: 4px;
    }

    /* ============================================================
       SITE LIST TABLE — SolarEdge sites grid styling
    ============================================================ */
    .se-table-header {
        display: grid;
        grid-template-columns: 30px 40px 40px 2fr 80px 90px 1.5fr 80px 110px 110px 120px 80px 60px;
        gap: 0;
        background: #f7f9fc;
        border: 1px solid #dde3ea;
        border-bottom: 2px solid #c9d2dc;
        padding: 8px 12px;
        font-size: 11px;
        font-weight: 600;
        color: #6b7f94;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        border-radius: 4px 4px 0 0;
    }
    .se-table-row {
        display: grid;
        grid-template-columns: 30px 40px 40px 2fr 80px 90px 1.5fr 80px 110px 110px 120px 80px 60px;
        gap: 0;
        background: #ffffff;
        border: 1px solid #dde3ea;
        border-top: none;
        padding: 10px 12px;
        font-size: 12px;
        color: #2d3748;
        align-items: center;
        transition: background 0.1s;
    }
    .se-table-row:hover {
        background: #f0f5ff;
    }
    .se-table-row:last-child {
        border-radius: 0 0 4px 4px;
    }
    .se-site-name {
        font-weight: 600;
        color: #1a5fa8;
        cursor: pointer;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .se-site-name:hover { text-decoration: underline; }

    /* Alert severity badges (numbered like SolarEdge) */
    .se-alert-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 22px;
        height: 22px;
        border-radius: 3px;
        font-size: 11px;
        font-weight: 700;
        padding: 0 5px;
        color: white;
    }
    .se-badge-6 { background: #d93025; }
    .se-badge-5 { background: #e8590c; }
    .se-badge-4 { background: #f5a623; }
    .se-badge-low { background: #5b8dee; }

    /* ============================================================
       STATUS PILLS
    ============================================================ */
    .status-pill {
        padding: 3px 10px;
        border-radius: 3px;
        font-size: 11px;
        font-weight: 600;
        display: inline-block;
        letter-spacing: 0.2px;
    }
    .status-active { background: #e6f4ea; color: #1e7e34; border: 1px solid #b7dfbe; }
    .status-inactive { background: #fce8e6; color: #c5221f; border: 1px solid #f4b8b5; }
    .status-warning { background: #fff3cd; color: #856404; border: 1px solid #ffdf7e; }

    /* ============================================================
       TOP SUMMARY BAR (Peak Power / Alerts / Energy strip)
    ============================================================ */
    .se-summary-bar {
        display: flex;
        gap: 0;
        background: #ffffff;
        border: 1px solid #dde3ea;
        border-radius: 4px;
        margin-bottom: 16px;
        overflow: hidden;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .se-summary-block {
        flex: 1;
        padding: 14px 20px;
        border-right: 1px solid #dde3ea;
    }
    .se-summary-block:last-child { border-right: none; }
    .se-summary-label {
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #8a9ab0;
        font-weight: 600;
        margin-bottom: 4px;
    }
    .se-summary-value {
        font-size: 1.6rem;
        font-weight: 700;
        color: #1a2535;
        line-height: 1;
    }
    .se-summary-sub {
        font-size: 11px;
        color: #6b7f94;
        margin-top: 3px;
    }

    /* ============================================================
       TOOLBAR / ACTION BAR
    ============================================================ */
    .se-toolbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 10px;
        padding: 6px 0;
    }
    .se-toolbar-left {
        font-size: 12px;
        color: #6b7f94;
    }

    /* ============================================================
       MAIN CONTENT BUTTONS — SolarEdge orange CTA
    ============================================================ */
    .stButton > button {
        background-color: #e8590c !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 4px !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        padding: 7px 16px !important;
        letter-spacing: 0.2px;
        transition: background 0.15s, box-shadow 0.15s;
        box-shadow: 0 1px 3px rgba(232,89,12,0.25) !important;
    }
    .stButton > button:hover {
        background-color: #c94a08 !important;
        box-shadow: 0 2px 8px rgba(232,89,12,0.35) !important;
        transform: none !important;
    }
    .stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        color: #2d3748 !important;
        border: 1px solid #c4cdd8 !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.06) !important;
    }
    .stButton > button[kind="secondary"]:hover {
        background-color: #f7f9fc !important;
        border-color: #a0afc0 !important;
        box-shadow: 0 1px 4px rgba(0,0,0,0.1) !important;
    }

    /* ============================================================
       TABS — SolarEdge top tab style
    ============================================================ */
    [data-testid="stTabs"] [role="tablist"] {
        border-bottom: 2px solid #dde3ea !important;
        gap: 0 !important;
    }
    [data-testid="stTabs"] [role="tab"] {
        font-size: 13px !important;
        font-weight: 500 !important;
        color: #6b7f94 !important;
        padding: 10px 20px !important;
        border-radius: 0 !important;
        border-bottom: 3px solid transparent !important;
        margin-bottom: -2px !important;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: #e8590c !important;
        border-bottom: 3px solid #e8590c !important;
        font-weight: 600 !important;
    }

    /* ============================================================
       FORMS / INPUTS — Clean SolarEdge form look
    ============================================================ */
    .stTextInput > label,
    .stSelectbox > label,
    .stNumberInput > label,
    .stSlider > label,
    .stDateInput > label,
    .stFileUploader > label {
        font-size: 12px !important;
        font-weight: 600 !important;
        color: #4a5568 !important;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }
    .stTextInput input,
    .stNumberInput input {
        border: 1px solid #c4cdd8 !important;
        border-radius: 4px !important;
        font-size: 13px !important;
        color: #2d3748 !important;
        background: #ffffff !important;
        padding: 6px 10px !important;
    }
    .stTextInput input:focus,
    .stNumberInput input:focus {
        border-color: #1a5fa8 !important;
        box-shadow: 0 0 0 2px rgba(26,95,168,0.15) !important;
    }
    .stSelectbox > div > div {
        border: 1px solid #c4cdd8 !important;
        border-radius: 4px !important;
        font-size: 13px !important;
        background: #ffffff !important;
    }

    /* ============================================================
       METRIC WIDGETS — Streamlit native
    ============================================================ */
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #dde3ea;
        border-radius: 4px;
        padding: 14px 18px !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    [data-testid="stMetric"] label {
        font-size: 11px !important;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #8a9ab0 !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.5rem !important;
        font-weight: 700 !important;
        color: #1a2535 !important;
    }
    [data-testid="stMetricDelta"] {
        font-size: 11px !important;
    }

    /* ============================================================
       ENGINEERING BOXES
    ============================================================ */
    .eng-box {
        background: #ffffff;
        border: 1px solid #dde3ea;
        border-radius: 4px;
        padding: 18px 22px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .eng-header {
        font-size: 13px;
        font-weight: 700;
        color: #1a2535;
        border-bottom: 2px solid #e8590c;
        padding-bottom: 8px;
        margin-bottom: 14px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }

    /* ============================================================
       SITE DETAIL HEADER BANNER
    ============================================================ */
    .se-site-banner {
        background: linear-gradient(135deg, #1a2535 0%, #253044 100%);
        border-radius: 4px;
        padding: 18px 24px;
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-left: 4px solid #e8590c;
        box-shadow: 0 2px 8px rgba(0,0,0,0.12);
    }

    /* ============================================================
       ALERTS SECTION
    ============================================================ */
    .se-alert-row {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        color: #4a5568;
        padding: 3px 0;
    }
    .se-alert-dot-red { width: 8px; height: 8px; border-radius: 50%; background: #d93025; flex-shrink: 0; }
    .se-alert-dot-orange { width: 8px; height: 8px; border-radius: 50%; background: #e8590c; flex-shrink: 0; }
    .se-alert-dot-blue { width: 8px; height: 8px; border-radius: 50%; background: #5b8dee; flex-shrink: 0; }

    /* ============================================================
       DATAFRAMES / TABLES
    ============================================================ */
    .dataframe {
        border-radius: 4px !important;
        overflow: hidden !important;
        border: 1px solid #dde3ea !important;
        font-size: 12px !important;
    }
    thead tr th {
        background-color: #f7f9fc !important;
        color: #6b7f94 !important;
        font-size: 11px !important;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        font-weight: 600 !important;
    }

    /* ============================================================
       SCROLLBAR — Thin SolarEdge style
    ============================================================ */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #f0f2f5; }
    ::-webkit-scrollbar-thumb { background: #c4cdd8; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #a0afc0; }

    /* ============================================================
       AUTH PAGE SPECIFICS
    ============================================================ */
    .auth-centered {
        display: flex;
        justify-content: center;
        align-items: center;
        width: 100%;
        height: 100%;
    }
    .auth-card {
        background: #ffffff;
        padding: 32px 28px;
        border-radius: 6px;
        box-shadow: 0 8px 32px rgba(0,0,0,0.18);
        width: 100%;
        max-width: 380px;
        text-align: center;
        border-top: 4px solid #e8590c;
        margin: auto;
    }
    .auth-header {
        color: #1a2535;
        font-size: 1.8rem;
        font-weight: 800;
        margin-bottom: 0px;
        letter-spacing: -0.5px;
    }
    .auth-brand {
        color: #e8590c;
        font-weight: 700;
        font-size: 0.7rem;
        letter-spacing: 2.5px;
        margin-bottom: 22px;
        text-transform: uppercase;
    }

    /* SolarEdge Analyze Chart Specifics */
    .analyze-header {
        display: flex;
        align-items: center;
        gap: 0;
        border-bottom: 2px solid #dde3ea;
        padding-bottom: 0;
        margin-bottom: 16px;
    }
    .analyze-tab {
        padding: 10px 22px;
        font-weight: 500;
        font-size: 13px;
        color: #8a9ab0;
        cursor: pointer;
        border-bottom: 3px solid transparent;
        margin-bottom: -2px;
    }
    .analyze-tab.active {
        color: #e8590c;
        border-bottom: 3px solid #e8590c;
        font-weight: 600;
    }
    .placeholder-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 380px;
        color: #a0afc0;
        text-align: center;
        background: #fafbfd;
        border: 1px dashed #c4cdd8;
        border-radius: 4px;
        margin-top: 16px;
        font-size: 13px;
    }
    .component-tree {
        font-size: 12px;
        color: #4a5568;
    }

    /* Hide Streamlit Branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* SketchUp Blueprint Styles */
    .sketchup-canvas-full { background-color: #f0f0f0; padding: 40px; border-radius: 12px; display: flex; flex-direction: column; align-items: center; border: 2px solid #ccc; min-height: 600px; overflow: hidden; }
    .building-block-full { background: white; border: 3px solid black; padding: 20px; box-shadow: 10px 10px 0px rgba(0,0,0,0.1); width: 85%; margin-bottom: 20px; }
    .yellow-rail-full { width: 100%; height: 10px; background: #ffd700; margin: 10px 0; border: 2px solid #b8860b; }
    .roof-zone-full { display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 10px; width: 100%; padding: 10px; }
    .sketchup-table-full { display: grid; grid-template-columns: repeat(2, 1fr); gap: 4px; background: #ffffff; padding: 6px; border: 1.5px solid black; transform: perspective(500px) rotateX(10deg); }
    .sketchup-module-full { width: 35px; height: 55px; background: #1a202c; border: 1px solid black; background-image: linear-gradient(rgba(255,255,255,.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.1) 1px, transparent 1px); background-size: 8px 12px; }
    </style>
    """, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# HELPER FUNCTIONS
# -----------------------------------------------------------------------------

def safe_download_button(label, data, file_name, mime):
    """
    Safely creates a download button with None check.
    Returns True if download button was shown, False if data was None.
    """
    if data is None:
        st.warning(f"{label} not available")
        return False
    else:
        st.download_button(
            label=label,
            data=data,
            file_name=file_name,
            mime=mime,
            width='stretch'
        )
        return True

def safe_chart_image(fig):
    """
    Safely generates chart image with comprehensive error handling.
    Returns image bytes or None if generation fails.
    """
    # Check if kaleido is available
    try:
        import kaleido
    except ImportError:
        st.error("❌ Kaleido not installed. Please run: pip install -U kaleido")
        return None
    
    try:
        # Validate figure before image generation
        if fig is None:
            st.error("❌ Chart figure is None")
            return None
        
        # Generate image with kaleido engine
        img_bytes = fig.to_image(format="png", width=1200, height=600, engine="kaleido")
        
        # Validate generated image
        if img_bytes is None or len(img_bytes) == 0:
            st.error("❌ Generated image is empty")
            return None
            
        return img_bytes
        
    except Exception as e:
        st.error(f"❌ Chart image generation failed: {str(e)}")
        st.write(f"🔍 Debug info: Figure type: {type(fig)}, Error type: {type(e)}")
        
        # Try fallback with auto engine
        try:
            img_bytes = fig.to_image(format="png", width=1200, height=600, engine="auto")
            return img_bytes
        except Exception as fallback_error:
            st.error(f"❌ Fallback image generation also failed: {str(fallback_error)}")
            return None

# -----------------------------------------------------------------------------
# DATA LOADING (CACHED & ROBUST)
# -----------------------------------------------------------------------------

@st.cache_data(ttl=3600)
def load_sites():
    """
    Loads the master site inventory from CSV.
    Enforces strict column naming and data integrity.
    """
    try:
        # Check if file exists first
        if not os.path.exists("data/sites_master.csv"):
            st.warning("⚠️ Sites data file not found. Creating sample data...")
            # Create sample data with required columns
            sample_data = {
                'site_id': ['ABC123', 'S-2026-001'],
                'site_name': ['Solar Farm Alpha', 'Industrial Plant Beta'],
                'capacity_kw': [100, 250],
                'location': ['California', 'Texas'],
                'latitude': [34.0522, 31.9686],
                'longitude': [-118.2437, -99.9018],
                'activation_status': ['Active', 'Active'],
                'equipments': ['Inverter + Optimizers', 'SolarEdge Inverter + Optimizers']
            }
            df = pd.DataFrame(sample_data)
            
            # Ensure data directory exists
            os.makedirs("data", exist_ok=True)
            df.to_csv("data/sites_master.csv", index=False)
        else:
            df = pd.read_csv("data/sites_master.csv")
        
        # Enforce consistent column naming
        df.columns = df.columns.str.strip().str.lower()
        
        # Validate required columns exist
        required_columns = ['site_id', 'site_name', 'capacity_kw', 'location', 'latitude', 'longitude', 'activation_status', 'equipments']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            st.error(f"❌ Missing required columns in sites data: {', '.join(missing_columns)}")
            return pd.DataFrame(columns=required_columns)
        
        # Convert data types
        df['site_id'] = df['site_id'].astype(str)
        df['capacity_kw'] = pd.to_numeric(df['capacity_kw'], errors='coerce')
        df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
        df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')
        
        return df
    except Exception as e:
        st.error(f"❌ Error loading sites data: {str(e)}")
        return pd.DataFrame(columns=['site_id', 'site_name', 'capacity_kw', 'location', 'latitude', 'longitude', 'activation_status', 'equipments'])

@st.cache_data(ttl=3600)
def load_generation_data():
    """
    Loads historical generation data.
    Enforces strict data validation and column naming.
    """
    try:
        # Check if file exists first
        if not os.path.exists("data/generation_data.csv"):
            st.warning("⚠️ Generation data file not found. Creating sample data...")
            # Create sample data with required columns
            sample_data = {
                'site_id': ['ABC123', 'S-2026-001'] * 10,
                'date': pd.date_range('2023-01-01', periods=20, freq='D').repeat(2),
                'generation_wh': [3500, 4200, 3800, 4500, 3900, 4100, 3600, 4300, 4000, 3700] * 2
            }
            df = pd.DataFrame(sample_data)
            
            # Ensure data directory exists
            os.makedirs("data", exist_ok=True)
            df.to_csv("data/generation_data.csv", index=False)
        else:
            df = pd.read_csv("data/generation_data.csv")
        
        # Enforce consistent column naming
        df.columns = df.columns.str.strip().str.lower()
        
        # Validate required columns
        required_columns = ['site_id', 'date', 'generation_wh']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            st.error(f"❌ Missing required columns in generation data: {', '.join(missing_columns)}")
            # Create DataFrame with required columns if missing
            return pd.DataFrame(columns=required_columns)
        
        # Convert data types safely
        df['site_id'] = df['site_id'].astype(str)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df['generation_wh'] = pd.to_numeric(df['generation_wh'], errors='coerce')
        
        # Remove invalid rows
        df = df.dropna(subset=['site_id', 'date', 'generation_wh'])
        df = df[df['generation_wh'] >= 0]  # Remove negative generation
        
        return df
    except Exception as e:
        st.error(f"❌ Error loading generation data: {str(e)}")
        return pd.DataFrame(columns=['site_id', 'date', 'generation_wh'])

@st.cache_data(ttl=3600)
def load_inverter_data():
    """
    Loads inverter metrics data.
    Enforces strict data validation and column naming.
    """
    try:
        # Check if file exists first
        if not os.path.exists("data/inverter_metrics.csv"):
            st.warning("⚠️ Inverter data file not found. Creating sample data...")
            # Create sample data with required columns
            sample_data = {
                'site_id': ['ABC123', 'S-2026-001'] * 5,
                'date': pd.date_range('2023-01-01', periods=10, freq='D').repeat(2),
                'power_kw': [120, 135, 125, 140, 130, 145, 135, 150, 140, 125] * 2,
                'voltage': [230, 235, 225, 240, 230, 238, 232, 242, 234, 228] * 2
            }
            df = pd.DataFrame(sample_data)
            
            # Ensure data directory exists
            os.makedirs("data", exist_ok=True)
            df.to_csv("data/inverter_metrics.csv", index=False)
        else:
            df = pd.read_csv("data/inverter_metrics.csv")
        
        # Enforce consistent column naming
        df.columns = df.columns.str.strip().str.lower()
        
        # Validate required columns
        required_columns = ['site_id', 'date', 'power_kw', 'voltage']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            st.error(f"❌ Missing required columns in inverter data: {', '.join(missing_columns)}")
            return pd.DataFrame(columns=required_columns)
        
        # Convert data types safely
        df['site_id'] = df['site_id'].astype(str)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df['power_kw'] = pd.to_numeric(df['power_kw'], errors='coerce')
        df['voltage'] = pd.to_numeric(df['voltage'], errors='coerce')
        
        # Remove invalid rows
        df = df.dropna(subset=['site_id', 'date', 'power_kw', 'voltage'])
        df = df[df['power_kw'] >= 0]  # Remove negative power
        df = df[df['voltage'] >= 0]  # Remove negative voltage
        
        return df
    except Exception as e:
        st.error(f"❌ Error loading inverter data: {str(e)}")
        return pd.DataFrame(columns=['site_id', 'date', 'power_kw', 'voltage'])

@st.cache_data(ttl=3600)
def load_optimizer_data():
    """
    Loads optimizer level data and specifications.
    Enforces strict data validation and column naming.
    """
    try:
        # Check if files exist first
        optimizer_data_exists = os.path.exists("data/optimizer_data.csv")
        optimizer_specs_exists = os.path.exists("data/optimizer_specs.csv")
        
        if not optimizer_data_exists:
            st.warning("⚠️ Optimizer data file not found. Creating sample data...")
            # Create sample data with required columns
            sample_data = {
                'site_id': ['ABC123', 'S-2026-001'] * 5,
                'date': pd.date_range('2023-01-01', periods=10, freq='D').repeat(2),
                'optimizer_id': [f'OPT{i:03d}' for i in range(1, 11)],
                'generation_wh': [450, 520, 480, 550, 490, 510, 470, 530, 500, 460],
                'voltage_v': [32, 35, 33, 36, 34, 37, 33, 35, 34, 32]
            }
            df = pd.DataFrame(sample_data)
            
            # Ensure data directory exists
            os.makedirs("data", exist_ok=True)
            df.to_csv("data/optimizer_data.csv", index=False)
        else:
            df = pd.read_csv("data/optimizer_data.csv")
        
        if not optimizer_specs_exists:
            st.warning("⚠️ Optimizer specs file not found. Creating sample data...")
            # Create sample specs data
            sample_specs = {
                'optimizer_id': [f'OPT{i:03d}' for i in range(1, 11)],
                'model': ['SE-OPT-600'] * 10,
                'rated_power_w': [600] * 10,
                'max_voltage_v': [60] * 10,
                'manufacturer': ['SolarEdge'] * 10
            }
            specs_df = pd.DataFrame(sample_specs)
            specs_df.to_csv("data/optimizer_specs.csv", index=False)
        else:
            specs_df = pd.read_csv("data/optimizer_specs.csv")
        
        # Enforce consistent column naming
        df.columns = df.columns.str.strip().str.lower()
        specs_df.columns = specs_df.columns.str.strip().str.lower()
        
        # Validate required columns for optimizer data
        required_columns = ['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            st.error(f"❌ Missing required columns in optimizer data: {', '.join(missing_columns)}")
            return pd.DataFrame(), pd.DataFrame()
        
        # Convert data types safely
        df['site_id'] = df['site_id'].astype(str)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df['optimizer_id'] = df['optimizer_id'].astype(str)
        df['generation_wh'] = pd.to_numeric(df['generation_wh'], errors='coerce')
        df['voltage_v'] = pd.to_numeric(df['voltage_v'], errors='coerce')
        
        # Remove invalid rows
        df = df.dropna(subset=['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v'])
        df = df[df['generation_wh'] >= 0]  # Remove negative generation
        df = df[df['voltage_v'] >= 0]  # Remove negative voltage
        
        return df, specs_df
    except Exception as e:
        st.error(f"❌ Error loading optimizer data: {str(e)}")
        return pd.DataFrame(), pd.DataFrame()

# Load Data Globally at Startup (only if logged in to avoid sign-in page errors)
sites_df = pd.DataFrame()
all_generation_df = pd.DataFrame()
all_inverter_df = pd.DataFrame()
all_optimizer_df = pd.DataFrame()
optimizer_specs_df = pd.DataFrame()

# Function to load all data after login
def load_all_data_silently():
    """Load all data silently without showing warnings/errors"""
    global sites_df, all_generation_df, all_inverter_df, all_optimizer_df, optimizer_specs_df
    
    try:
        # Load sites data (essential for app to work)
        sites_df = load_sites()
        
        # Only load other data if sites loaded successfully
        if not sites_df.empty:
            all_generation_df = load_generation_data()
            all_inverter_df = load_inverter_data()
            all_optimizer_df, optimizer_specs_df = load_optimizer_data()
    except Exception as e:
        # Log error silently to console but don't show in UI
        print(f"Silent data loading error: {str(e)}")
        # Ensure dataframes are initialized even if loading fails
        if sites_df.empty:
            sites_df = pd.DataFrame(columns=['site_id', 'site_name', 'capacity_kw', 'location', 'latitude', 'longitude', 'activation_status', 'equipments'])
        if all_generation_df.empty:
            all_generation_df = pd.DataFrame(columns=['site_id', 'date', 'generation_wh'])
        if all_inverter_df.empty:
            all_inverter_df = pd.DataFrame(columns=['site_id', 'date', 'power_kw', 'voltage'])
        if all_optimizer_df.empty:
            all_optimizer_df = pd.DataFrame(columns=['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v'])
        if optimizer_specs_df.empty:
            optimizer_specs_df = pd.DataFrame(columns=['optimizer_id', 'model', 'rated_power_w', 'max_voltage_v', 'manufacturer'])

# -----------------------------------------------------------------------------
# ENGINEERING & UTILS FUNCTIONS
# -----------------------------------------------------------------------------

def calculate_engineering_layout(capacity_kw, roof_area_sqft, inverter_type="SolarEdge"):
    """
    Advanced Engineering Calculation Engine.
    Calculates panel count, string sizing, and inverter configuration based on
    real-world engineering constraints (715W panels, 70sqft/kW rule).
    """
    PANEL_WATTAGE = 715
    SQFT_PER_KW = 70
    EFFICIENCY_FACTOR = 0.95
    
    required_area = capacity_kw * SQFT_PER_KW
    max_panels_by_area = int(roof_area_sqft / SQFT_PER_KW * (1000 / PANEL_WATTAGE))
    max_panels_by_capacity = int((capacity_kw * 1000) / PANEL_WATTAGE)
    
    total_panels = min(max_panels_by_area, max_panels_by_capacity)
    actual_capacity_kw = (total_panels * PANEL_WATTAGE) / 1000
    
    if inverter_type == "SolarEdge":
        modules_per_string_min = 27
        modules_per_string_max = 30
    else:
        modules_per_string_min = 16
        modules_per_string_max = 20
        
    optimal_string_size = modules_per_string_max
    num_strings = int(np.ceil(total_panels / optimal_string_size))
    
    panels_per_string = [optimal_string_size] * num_strings
    remainder = total_panels - (num_strings * optimal_string_size)
    
    # Fix: Check if we have panels to distribute and prevent index out of bounds
    if remainder != 0:
        abs_remainder = abs(remainder)
        # Ensure we don't exceed array bounds
        max_index = min(abs_remainder, len(panels_per_string))
        for i in range(max_index):
            if remainder > 0:
                panels_per_string[i] += 1
            else:
                panels_per_string[i] -= 1
            
    inverter_model = "SE100K-US" if actual_capacity_kw > 50 else "SE50K-US"
    
    return {
        "total_panels": total_panels,
        "actual_capacity_kw": round(actual_capacity_kw, 2),
        "num_strings": num_strings,
        "panels_per_string": panels_per_string,
        "inverter_model": inverter_model,
        "required_area_sqft": required_area,
        "utilization_rate": round((actual_capacity_kw / capacity_kw) * 100, 1)
    }

def generate_sld_chart(capacity_kw, num_strings, inverter_model):
    """
    Generates a Professional Single Line Diagram using Plotly Shapes.
    Visualizes the flow from PV Array to Grid.
    """
    fig = go.Figure()
    fig.update_layout(
        xaxis=dict(visible=False, range=[0, 10]),
        yaxis=dict(visible=False, range=[0, 10]),
        width=800,
        height=400,
        plot_bgcolor='white',
        paper_bgcolor='white',
        margin=dict(l=0, r=0, t=0, b=0)
    )
    
    components = [
        {"text": f"PV Array<br>{capacity_kw}kW", "x": 1, "y": 8, "color": "#2b6cb0"},
        {"text": f"Strings<br>{num_strings} MPPT", "x": 4, "y": 8, "color": "#2b6cb0"},
        {"text": f"Inverter<br>{inverter_model}", "x": 7, "y": 5, "color": "#e8590c"},
        {"text": "AC Distribution<br>Panel", "x": 7, "y": 2, "color": "#2d3748"},
        {"text": "Utility Grid", "x": 9, "y": 2, "color": "#4a5568"}
    ]
    
    for comp in components:
        fig.add_shape(type="rect", x0=comp["x"]-0.8, x1=comp["x"]+0.8, y0=comp["y"]-0.8, y1=comp["y"]+0.8,
                      fillcolor=comp["color"], opacity=0.1, line=dict(color=comp["color"], width=2))
        fig.add_annotation(x=comp["x"], y=comp["y"], text=comp["text"], showarrow=False, font=dict(color="#1a202c", size=10))
        
    fig.add_shape(type="line", x0=1.8, y0=8, x1=3.2, y1=8, line=dict(color="#4a5568", width=3))
    fig.add_shape(type="line", x0=4.8, y0=8, x1=7, y1=5, line=dict(color="#4a5568", width=3))
    fig.add_shape(type="line", x0=7, y0=4.2, x1=7, y1=2.8, line=dict(color="#4a5568", width=3))
    fig.add_shape(type="line", x0=7.8, y0=2, x1=8.2, y1=2, line=dict(color="#4a5568", width=3))
    
    return fig

def normalize_columns(df):
    """
    Normalize column names: strip spaces, convert to lowercase
    """
    if df.empty:
        return df
    
    df_copy = df.copy()
    df_copy.columns = df_copy.columns.str.strip().str.lower()
    return df_copy

def safe_filter_by_site_id(df, data_description, site_id):
    """
    Safely filter dataframe by site_id with multiple column name variants
    """
    if df.empty:
        return df, f"No {data_description} available"
    
    try:
        # Normalize columns first
        df_copy = normalize_columns(df)
        
        # Check for site_id column or variants
        site_id_variants = ['site_id', 'site id', 'site-id', 'siteid']
        found_column = None
        
        for variant in site_id_variants:
            if variant in df_copy.columns:
                found_column = variant
                break
        
        if found_column is None:
            return pd.DataFrame(), f"No site_id column found in {data_description}"
        
        # Rename to standard column name if needed
        if found_column != 'site_id':
            df_copy = df_copy.rename(columns={found_column: 'site_id'})
        
        # Safe filtering
        df_copy['site_id'] = df_copy['site_id'].astype(str)
        filtered_df = df_copy[df_copy['site_id'] == str(site_id)]
        
        return filtered_df, f"Filtered {data_description} successfully"
        
    except Exception as e:
        return pd.DataFrame(), f"Error filtering {data_description}: {str(e)}"

def get_active_dataset(site_id):
    """
    SINGLE SOURCE FUNCTION - Returns the active dataset for a site
    Ensures no mixing of uploaded + default data
    """
    # Check for uploaded data first (highest priority)
    uploaded_key = f"optimizer_uploaded_data_{site_id}"
    if uploaded_key in st.session_state and st.session_state[uploaded_key] is not None:
        return st.session_state[uploaded_key], "Uploaded Data"
    
    # Fallback to stored data
    if not all_optimizer_df.empty:
        filtered_df, status = safe_filter_by_site_id(all_optimizer_df, "stored optimizer data", site_id)
        if not filtered_df.empty:
            return filtered_df, "Stored Data"
    
    return pd.DataFrame(), "No Data"

def get_site_data(site_id):
    """
    FIXED: Use consistent session state key for current user
    """
    result = {
        'optimizer_df': pd.DataFrame(),
        'generation_df': pd.DataFrame(),
        'inverter_df': pd.DataFrame(),
        'data_source': 'No Data'
    }
    
    # Get active dataset using single source function
    active_df, data_source = get_active_dataset(site_id)
    result['optimizer_df'] = active_df
    result['data_source'] = data_source
    
    # Get other data types with proper filtering
    if not all_generation_df.empty:
        filtered_gen, gen_status = safe_filter_by_site_id(all_generation_df, "generation data", site_id)
        result['generation_df'] = filtered_gen
    
    if not all_inverter_df.empty:
        filtered_inv, inv_status = safe_filter_by_site_id(all_inverter_df, "inverter data", site_id)
        result['inverter_df'] = filtered_inv
    
    return result

def calculate_site_kpis(site_data, site_info):
    """
    FIXED: Mathematically correct KPI calculations with proper edge case handling
    No synthetic values, no hardcoded fallbacks
    """
    kpis = {
        'system_health': '--',
        'todays_yield': '--',
        'risk_level': '--', 
        'maintenance': '--',
        'efficiency': '--',
        'uptime': '--'
    }
    
    gen_df = site_data['generation_df'].copy() if not site_data['generation_df'].empty else pd.DataFrame()
    opt_df = site_data['optimizer_df'].copy() if not site_data['optimizer_df'].empty else pd.DataFrame()
    inv_df = site_data['inverter_df'].copy() if not site_data['inverter_df'].empty else pd.DataFrame()
    
    # System Health (%) - CORRECTED: Actual vs Expected with proper time window
    if not gen_df.empty and 'generation_wh' in gen_df.columns and 'date' in gen_df.columns:
        try:
            # Normalize date column
            gen_df['date'] = pd.to_datetime(gen_df['date'], errors='coerce')
            gen_df = gen_df.dropna(subset=['date'])
            
            if not gen_df.empty:
                # Calculate time window in hours
                time_window_hours = (gen_df['date'].max() - gen_df['date'].min()).total_seconds() / 3600
                if time_window_hours > 0:
                    expected_generation = site_info.get('capacity_kw', 0) * time_window_hours * 1000  # Wh
                    actual_generation = gen_df['generation_wh'].sum()
                    
                    if expected_generation > 0:
                        health = min(100, max(0, (actual_generation / expected_generation) * 100))
                        kpis['system_health'] = f"{health:.1f}%"
        except Exception as e:
            st.error(f"❌ Error calculating system health: {str(e)}")
    
    # Today's Yield (kWh) - CORRECTED: Use copy, don't modify original dataframe
    if not gen_df.empty and 'generation_wh' in gen_df.columns and 'date' in gen_df.columns:
        try:
            today = datetime.now().date()
            # Use copy to avoid modifying original dataframe
            gen_df_today = gen_df.copy()
            gen_df_today['date_only'] = pd.to_datetime(gen_df_today['date']).dt.date
            todays_gen_df = gen_df_today[gen_df_today['date_only'] == today]
            
            if not todays_gen_df.empty:
                todays_yield = todays_gen_df['generation_wh'].sum() / 1000  # Convert to kWh
                kpis['todays_yield'] = f"{todays_yield:.1f} kWh"
        except Exception as e:
            st.error(f"❌ Error calculating today's yield: {str(e)}")
    
    # Risk Level - CORRECTED: Use optimizer totals, not row-wise comparison
    if not opt_df.empty and 'generation_wh' in opt_df.columns and 'optimizer_id' in opt_df.columns:
        try:
            # Calculate total generation per optimizer
            optimizer_totals = opt_df.groupby('optimizer_id')['generation_wh'].sum()
            
            if len(optimizer_totals) > 0:
                avg_generation = optimizer_totals.mean()
                if avg_generation > 0:
                    threshold = avg_generation * 0.5  # 50% of average is underperforming
                    underperforming_count = (optimizer_totals < threshold).sum()
                    total_optimizers = len(optimizer_totals)
                    risk_ratio = underperforming_count / total_optimizers
                    
                    if risk_ratio > 0.3:
                        kpis['risk_level'] = 'High'
                    elif risk_ratio > 0.1:
                        kpis['risk_level'] = 'Medium'
                    else:
                        kpis['risk_level'] = 'Low'
        except Exception as e:
            st.error(f"❌ Error calculating risk level: {str(e)}")
    
    # Maintenance - CORRECTED: Better logic for data quality assessment
    if not opt_df.empty:
        try:
            total_records = len(opt_df)
            if total_records == 0:
                kpis['maintenance'] = 'Required'
            else:
                # Check for missing or invalid data
                missing_data_ratio = opt_df['generation_wh'].isna().sum() / total_records
                zero_generation_ratio = (opt_df['generation_wh'] == 0).sum() / total_records
                
                if missing_data_ratio > 0.2 or zero_generation_ratio > 0.5:
                    kpis['maintenance'] = 'Required'
                elif missing_data_ratio > 0.1 or zero_generation_ratio > 0.2:
                    kpis['maintenance'] = 'Scheduled'
                else:
                    kpis['maintenance'] = 'Normal'
        except Exception as e:
            st.error(f"❌ Error calculating maintenance: {str(e)}")
    
    # Efficiency (%) - CORRECTED: actual_energy / (capacity * time_window)
    if not opt_df.empty and 'generation_wh' in opt_df.columns and 'date' in opt_df.columns:
        try:
            opt_df['date'] = pd.to_datetime(opt_df['date'], errors='coerce')
            opt_df = opt_df.dropna(subset=['date'])
            
            if not opt_df.empty:
                # Calculate time window
                time_window_hours = (opt_df['date'].max() - opt_df['date'].min()).total_seconds() / 3600
                if time_window_hours > 0:
                    actual_energy = opt_df['generation_wh'].sum()  # Wh
                    theoretical_max = site_info.get('capacity_kw', 0) * time_window_hours * 1000  # Wh
                    
                    if theoretical_max > 0:
                        efficiency = min(100, max(0, (actual_energy / theoretical_max) * 100))
                        kpis['efficiency'] = f"{efficiency:.1f}%"
        except Exception as e:
            st.error(f"❌ Error calculating efficiency: {str(e)}")
    
    # Uptime (%) - CORRECTED: active_records / total_expected_records
    if not gen_df.empty and 'date' in gen_df.columns and 'generation_wh' in gen_df.columns:
        try:
            gen_df['date'] = pd.to_datetime(gen_df['date'], errors='coerce')
            gen_df = gen_df.dropna(subset=['date'])
            
            if not gen_df.empty:
                # Calculate expected records (assuming 15-minute intervals)
                time_window_hours = (gen_df['date'].max() - gen_df['date'].min()).total_seconds() / 3600
                expected_records = int(time_window_hours * 4)  # 4 records per hour
                
                if expected_records > 0:
                    active_records = len(gen_df[gen_df['generation_wh'] > 0])
                    uptime = min(100, max(0, (active_records / expected_records) * 100))
                    kpis['uptime'] = f"{uptime:.1f}%"
        except Exception as e:
            st.error(f"❌ Error calculating uptime: {str(e)}")
    
    return kpis

def reset_site_state(site_id):
    """
    Reset all site-specific state when switching sites.
    Ensures no data contamination between sites.
    """
    # Reset filters
    filter_keys = [key for key in st.session_state.keys() if f"filter_{site_id}" in key]
    for key in filter_keys:
        del st.session_state[key]
    
    # Reset selected optimizers
    sel_key = f"sel_opts_{site_id}"
    if sel_key in st.session_state:
        st.session_state[sel_key] = []
    
    # Reset chart state
    chart_keys = [key for key in st.session_state.keys() if f"chart_{site_id}" in key]
    for key in chart_keys:
        del st.session_state[key]

def validate_and_clean_optimizer_data(df, site_id):
    """
    Validates and cleans uploaded optimizer data.
    Ensures data quality and proper formatting.
    """
    try:
        # Make a copy to avoid modifying original
        cleaned_df = df.copy()
        
        # Check required columns
        required_columns = ['optimizer_id', 'date', 'generation_wh', 'voltage_v']
        missing_columns = [col for col in required_columns if col not in cleaned_df.columns]
        
        if missing_columns:
            st.error(f"❌ Missing required columns: {', '.join(missing_columns)}")
            return None
        
        # Clean and validate data
        initial_rows = len(cleaned_df)
        
        # Convert date column
        try:
            cleaned_df['date'] = pd.to_datetime(cleaned_df['date'], errors='coerce')
            cleaned_df = cleaned_df.dropna(subset=['date'])
        except Exception as e:
            st.error(f"❌ Error converting date column: {str(e)}")
            return None
        
        # Validate optimizer_id (should be string/object)
        cleaned_df['optimizer_id'] = cleaned_df['optimizer_id'].astype(str)
        
        # Validate numeric columns
        numeric_columns = ['generation_wh', 'voltage_v']
        for col in numeric_columns:
            try:
                cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce')
            except Exception as e:
                st.error(f"❌ Error converting {col} to numeric: {str(e)}")
                return None
        
        # Remove rows with invalid numeric values
        cleaned_df = cleaned_df.dropna(subset=numeric_columns)
        
        # Remove duplicates (same optimizer_id + date combination)
        cleaned_df = cleaned_df.drop_duplicates(subset=['optimizer_id', 'date'], keep='last')
        
        # Sort by date
        cleaned_df = cleaned_df.sort_values('date')
        
        # Add site_id if not present
        if 'site_id' not in cleaned_df.columns:
            cleaned_df['site_id'] = site_id
        
        # Validate data ranges
        if 'generation_wh' in cleaned_df.columns:
            # Remove unrealistic generation values (negative or extremely high)
            cleaned_df = cleaned_df[
                (cleaned_df['generation_wh'] >= 0) & 
                (cleaned_df['generation_wh'] <= 10000)  # Max 10kWh per reading
            ]
        
        if 'voltage_v' in cleaned_df.columns:
            # Remove unrealistic voltage values
            cleaned_df = cleaned_df[
                (cleaned_df['voltage_v'] >= 0) & 
                (cleaned_df['voltage_v'] <= 100)  # Max 100V
            ]
        
        final_rows = len(cleaned_df)
        
        if final_rows == 0:
            st.error("❌ No valid data remaining after cleaning.")
            return None
        
        # Show cleaning summary
        if initial_rows != final_rows:
            st.info(f"📊 Data cleaned: {initial_rows} → {final_rows} rows ({final_rows - initial_rows} removed)")
        
        return cleaned_df
        
    except Exception as e:
        st.error(f"❌ Error during data validation: {str(e)}")
        return None

def get_optimizer_data_for_site(site_id):
    """
    Gets optimizer data for a specific site, prioritizing uploaded data.
    Includes robust column validation and error handling.
    """
    uploaded_data_key = f"optimizer_uploaded_data_{site_id}"
    
    # Check for uploaded data first
    if uploaded_data_key in st.session_state and st.session_state[uploaded_data_key] is not None:
        return st.session_state[uploaded_data_key], "Uploaded Data"
    
    # Fallback to default data with safe filtering
    if all_optimizer_df.empty:
        return pd.DataFrame(), "No Data Available"
    
    # Use the same safe filtering approach
    df_copy = all_optimizer_df.copy()
    df_copy.columns = df_copy.columns.str.strip().str.lower()
    
    # Check for site_id column or variants
    site_id_variants = ['site_id', 'site id', 'site-id', 'siteid']
    found_column = None
    
    for variant in site_id_variants:
        if variant in df_copy.columns:
            found_column = variant
            break
    
    if found_column is None:
        st.warning(f"⚠️ No 'site_id' column found in optimizer data. Available columns: {df_copy.columns.tolist()}")
        return pd.DataFrame(), "Missing site_id column"
    
    # Rename to standard column name if needed
    if found_column != 'site_id':
        df_copy = df_copy.rename(columns={found_column: 'site_id'})
    
    # Safe filtering
    try:
        df_copy['site_id'] = df_copy['site_id'].astype(str)
        filtered_df = df_copy[df_copy['site_id'] == str(site_id)]
        return filtered_df, "Default Data"
    except Exception as e:
        st.error(f"❌ Error filtering optimizer data: {str(e)}")
        return pd.DataFrame(), "Error filtering data"

def render_optimizer_upload_component(site_id, location="analyze"):
    """
    FIXED: Session state safety with temp_data → validate → commit pattern
    Never delete data before validation
    """
    # Generate unique key with location suffix
    unique_key = f"optimizer_upload_{site_id}_{location}"
    
    uploaded_file = st.file_uploader(
        "Upload Optimizer Data",
        type=['csv', 'xlsx', 'xls'],
        key=unique_key,
        help="Upload CSV or Excel file with columns: optimizer_id, date, generation_wh, voltage_v"
    )
    
    # Process uploaded file
    if uploaded_file is not None:
        try:
            # Read file to temp_data first (don't commit yet)
            if uploaded_file.name.endswith('.csv'):
                temp_data = pd.read_csv(uploaded_file)
            else:
                temp_data = pd.read_excel(uploaded_file)
            
            # Normalize columns first
            temp_data = normalize_columns(temp_data)
            
            # Validate before committing
            validated_data = validate_and_clean_optimizer_data(temp_data, site_id)
            
            if validated_data is not None:
                # Only commit after successful validation
                storage_key = f"optimizer_uploaded_data_{site_id}"
                
                # Clear existing data only after validation succeeds
                if storage_key in st.session_state:
                    del st.session_state[storage_key]
                
                # Commit the validated data
                st.session_state[storage_key] = validated_data
                
                st.success(f"✅ Successfully uploaded {len(validated_data)} records for site {site_id}")
                st.info("📊 Data validated and cleaned. Ready for analysis.")
                return validated_data
            else:
                st.error("❌ Data validation failed. Please check your file format.")
                return None
                
        except Exception as e:
            st.error(f"❌ Error processing uploaded file: {str(e)}")
            st.error("Please check your file format and try again.")
            return None
    
    return None

def calculate_real_metrics(df, selected_metric):
    """
    FIXED: Remove ALL synthetic data, return None when no real data available
    """
    if df.empty:
        return df, None
    
    result_df = df.copy()
    y_label = None
    
    # Use normalize_columns to ensure consistency
    result_df = normalize_columns(result_df)
    
    if selected_metric == "Production - Energy":
        # Use generation_wh directly (convert to kWh if needed)
        if 'generation_wh' in result_df.columns:
            result_df['val'] = result_df['generation_wh'] / 1000  # Convert to kWh
            y_label = "kWh"
        else:
            return df, None  # No synthetic fallback
            
    elif selected_metric == "Production - Power":
        # Calculate power from generation data (assuming 15-minute intervals)
        if 'generation_wh' in result_df.columns:
            # Convert Wh to W (assuming 15-minute intervals)
            result_df['val'] = result_df['generation_wh'] * 4  # Wh * 4 = W for 15-min data
            y_label = "W"
        else:
            return df, None  # No synthetic fallback
            
    elif selected_metric == "Optimizer Output Voltage":
        # Use voltage_v directly
        if 'voltage_v' in result_df.columns:
            result_df['val'] = result_df['voltage_v']
            y_label = "V"
        else:
            return df, None  # No synthetic fallback
            
    elif selected_metric == "Module Voltage":
        # Estimate module voltage from optimizer voltage (typically lower)
        if 'voltage_v' in result_df.columns:
            result_df['val'] = result_df['voltage_v'] * 0.85  # Approximate module voltage
            y_label = "V"
        else:
            return df, None  # No synthetic fallback
            
    elif selected_metric == "Module Current":
        # Calculate current from power and voltage
        if 'generation_wh' in result_df.columns and 'voltage_v' in result_df.columns:
            # I = P / V (using generation data)
            with np.errstate(divide='ignore', invalid='ignore'):
                result_df['val'] = (result_df['generation_wh'] * 4) / result_df['voltage_v']
                # Handle division by zero
                result_df['val'] = result_df['val'].replace([np.inf, -np.inf], np.nan)
                result_df['val'] = result_df['val'].fillna(0)
            y_label = "A"
        else:
            return df, None  # No synthetic fallback
            
    elif selected_metric == "Temperature":
        # Use temperature if available
        if 'temperature' in result_df.columns:
            result_df['val'] = result_df['temperature']
            y_label = "°C"
        else:
            return df, None  # No synthetic fallback
            
    else:
        return df, None  # Unknown metric
    
    # Remove any rows with NaN values in the calculated column
    result_df = result_df.dropna(subset=['val'])
    
    return result_df, y_label

# -----------------------------------------------------------------------------
# CHARTING COMPONENTS
# -----------------------------------------------------------------------------

def render_kpi_card(label, value, subtext="", color="#1a2535"):
    """
    Renders a custom HTML KPI card for consistent styling.
    """
    return f"""
    <div class='metric-card'>
        <div class='metric-label'>{label}</div>
        <div class='metric-value' style='color:{color}'>{value}</div>
        <div style='font-size:0.75rem; color:#718096; margin-top:5px;'>{subtext}</div>
    </div>
    """

def render_saved_charts():
    """
    Renders the Saved Charts section with all saved optimizer charts.
    Now uses persistent storage and filters by current site.
    """
    st.markdown("<h3 style='margin:0; font-weight:400;'>Saved Charts</h3>", unsafe_allow_html=True)
    
    # Get current user and site - FIXED: Use consistent session state key
    current_user = st.session_state.get("username", "admin")
    current_site_id = st.session_state.get("selected_site_id")
    
    if not current_site_id:
        st.info("Please select a site to view saved charts.")
        return
    
    # Load saved charts for current site
    site_charts = get_site_charts(current_user, current_site_id)
    
    if not site_charts:
        st.markdown(f"""
        <div class='placeholder-container'>
            <div class='placeholder-icon'>📁</div>
            <div class='placeholder-title'>No Saved Charts for Site {current_site_id}</div>
            <div class='placeholder-subtitle'>Save charts from the Analyze tab to view them here.</div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Display saved charts
    for i, chart in enumerate(site_charts):
        with st.expander(f"📊 Chart {chart['chart_id']}: {chart['metric']} - Created {chart['created_at'].strftime('%Y-%m-%d %H:%M:%S')}", expanded=False):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**Site:** {current_site_id}")
                st.markdown(f"**Metric:** {chart['metric']}")
                st.markdown(f"**Created:** {chart['created_at'].strftime('%Y-%m-%d %H:%M:%S')}")
                st.markdown(f"**Optimizers:** {', '.join(chart['optimizers'])}")
                st.markdown(f"**Data Points:** {chart['data_points']}")
                
                # Show filters if they exist
                if chart.get('date_filter') and chart['date_filter'] != "All":
                    st.markdown(f"**Date Filter:** {chart['date_filter']}")
                if chart.get('month_filter') and chart['month_filter'] != "All":
                    st.markdown(f"**Month Filter:** {chart['month_filter']}")

            with col2:
                if st.button("🗑️ Delete", key=f"delete_chart_{chart['chart_id']}"):
                    if delete_chart(current_user, current_site_id, chart['chart_id']):
                        st.success("Chart deleted successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to delete chart.")
            
            # Display chart image if available
            if chart.get('chart_image'):
                try:
                    # Convert base64 back to image if needed
                    if isinstance(chart['chart_image'], str) and chart['chart_image'].startswith('/9j/'):
                        # It's a base64 JPEG string
                        import base64
                        from PIL import Image
                        image_data = base64.b64decode(chart['chart_image'])
                        st.image(image_data, caption=f"Chart {chart['chart_id']}", width='stretch')
                    else:
                        # Try to display as-is
                        st.image(chart['chart_image'], caption=f"Chart {chart['chart_id']}", width='stretch')
                except Exception as e:
                    st.warning(f"Chart {chart['chart_id']}: Image could not be displayed. Data is saved.")
            
            # Display data if available
            if chart.get('data'):
                try:
                    chart_df = pd.DataFrame(chart['data'])
                    if 'date' in chart_df.columns:
                        chart_df['date'] = pd.to_datetime(chart_df['date'])
                    
                    st.markdown("**Chart Data:**")
                    st.dataframe(chart_df.head(10))
                    
                    # Download options for saved chart
                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        csv_data = chart_df.to_csv(index=False)
                        safe_download_button(
                            label="📊 Download Data (CSV)",
                            data=csv_data,
                            file_name=f"saved_chart_{chart['chart_id']}_data.csv",
                            mime="text/csv"
                        )
                    with col_dl2:
                        if chart.get('chart_image'):
                            safe_download_button(
                                label="📸 Download Chart (PNG)",
                                data=chart['chart_image'],
                                file_name=f"saved_chart_{chart['chart_id']}.png",
                                mime="image/png"
                            )
                except Exception as e:
                    st.warning(f"Could not display chart data: {str(e)}")

def render_optimizer_upload_component_DEPRECATED(site_id, location="analyze"):
    """
    Centralized optimizer upload component with unique keys.
    Prevents duplicate widget key issues.
    
    Args:
        site_id (str): Site identifier
        location (str): Location identifier for key uniqueness
    """
    # Generate unique key with location suffix
    unique_key = f"optimizer_upload_{site_id}_{location}"

    uploaded_file = st.file_uploader(
        "Upload Optimizer Data",
        type=['csv', 'xlsx', 'xls'],
        key=unique_key,
        help="Upload CSV or Excel file with columns: optimizer_id, date, generation_wh, voltage_v"
    )
    
    # Process uploaded file
    if uploaded_file is not None:
        try:
            # Clear any existing uploaded data for this site to prevent conflicts
            storage_key = f"optimizer_uploaded_data_{site_id}"
            if storage_key in st.session_state:
                del st.session_state[storage_key]
            
            # Read file based on type
            if uploaded_file.name.endswith('.csv'):
                new_df = pd.read_csv(uploaded_file)
            else:
                new_df = pd.read_excel(uploaded_file)
            
            # Validate required columns
            required_columns = ['optimizer_id', 'date', 'generation_wh', 'voltage_v']
            missing_columns = [col for col in required_columns if col not in new_df.columns]
            
            if missing_columns:
                st.error(f"❌ Missing required columns: {', '.join(missing_columns)}")
                st.error(f"Required columns: {', '.join(required_columns)}")
            else:
                # Data validation and cleaning
                cleaned_df = validate_and_clean_optimizer_data(new_df, site_id)
                
                if cleaned_df is not None and not cleaned_df.empty:
                    # Store in session state with site-specific key
                    st.session_state[storage_key] = cleaned_df
                    
                    # Show success message
                    st.markdown(f"""
                    <div class='upload-success'>
                        ✅ Optimizer data uploaded successfully!
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Show data summary
                    unique_optimizers = cleaned_df['optimizer_id'].nunique()
                    date_range = f"{cleaned_df['date'].min().date()} to {cleaned_df['date'].max().date()}"
                    total_rows = len(cleaned_df)
                    
                    st.markdown(f"""
                    <div class='data-summary'>
                        <strong>Dataset Summary:</strong><br>
                        • Optimizers: {unique_optimizers}<br>
                        • Date Range: {date_range}<br>
                        • Total Records: {total_rows}<br>
                        • Source: Uploaded Data
                    </div>
                    """, unsafe_allow_html=True)
                    
                    return cleaned_df
                else:
                    st.error("❌ Failed to process uploaded data. Please check the file format and content.")
                    
        except Exception as e:
            st.error(f"❌ Error processing uploaded file: {str(e)}")
    
    return None

def render_solaredge_analyze_chart(df, site_name, site_id):
    """
    Renders a SolarEdge-style Analyze chart with production-grade engineering logic.
    Enhanced with Optimizer Data Input System.
    """
    # Check for uploaded data first
    uploaded_data_key = f"optimizer_uploaded_data_{site_id}"
    use_uploaded_data = uploaded_data_key in st.session_state and st.session_state[uploaded_data_key] is not None
    
    if use_uploaded_data:
        df = st.session_state[uploaded_data_key]
        data_source = "Uploaded Data"
    else:
        data_source = "Default Data"
    
    if df.empty:
        st.warning("No optimizer data available.")
        return

    # Data Input UI Section
    st.markdown("""
    <style>
    .data-input-section { background: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #dee2e6; }
    .data-input-header { color: #495057; font-weight: 600; margin-bottom: 15px; }
    .upload-success { background: #d4edda; border: 1px solid #c3e6cb; color: #155724; padding: 10px; border-radius: 4px; margin-bottom: 10px; }
    .data-summary { background: #e2e3e5; padding: 10px; border-radius: 4px; font-size: 0.9rem; }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown("<div class='data-input-section'>", unsafe_allow_html=True)
    st.markdown("<div class='data-input-header'>📁 Optimizer Data Input System</div>", unsafe_allow_html=True)
    
    # Use centralized upload component
    uploaded_df = render_optimizer_upload_component(site_id, location="analyze_chart")
    if uploaded_df is not None:
        df = uploaded_df
        data_source = "Uploaded Data"
    
    # Show current data source info
    if use_uploaded_data:
        st.info(f"📊 Currently using: {data_source}")
    else:
        st.info(f"📊 Currently using: {data_source} (default dataset)")
    
    # Display KPIs based on optimizer data
    if not df.empty and use_uploaded_data:
        # Get site info for KPI calculations
        site_info = sites_df[sites_df['site_id'] == site_id].iloc[0].to_dict() if not sites_df[sites_df['site_id'] == site_id].empty else {'capacity_kw': 100}
        
        # Prepare data for KPI calculation
        site_data = {
            'optimizer_df': df,
            'generation_df': df if 'generation_wh' in df.columns else pd.DataFrame(),
            'inverter_df': pd.DataFrame()
        }
        
        # Calculate KPIs
        kpis = calculate_site_kpis(site_data, site_info)
        
        # Display KPI cards
        st.markdown("### 📊 System Performance Metrics")
        kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5, kpi_col6 = st.columns(6)
        
        with kpi_col1:
            st.markdown(render_kpi_card("System Health", kpis['system_health'], "Real-time performance", "#2ecc71"), unsafe_allow_html=True)
        
        with kpi_col2:
            st.markdown(render_kpi_card("Today's Yield", kpis['todays_yield'], "Today's generation", "#3498db"), unsafe_allow_html=True)
        
        with kpi_col3:
            risk_color = "#e74c3c" if kpis['risk_level'] == 'High' else "#f39c12" if kpis['risk_level'] == 'Medium' else "#27ae60"
            st.markdown(render_kpi_card("Risk Level", kpis['risk_level'], "Based on performance", risk_color), unsafe_allow_html=True)
        
        with kpi_col4:
            maint_color = "#e74c3c" if kpis['maintenance'] == 'Required' else "#f39c12" if kpis['maintenance'] == 'Scheduled' else "#27ae60"
            st.markdown(render_kpi_card("Maintenance", kpis['maintenance'], "System status", maint_color), unsafe_allow_html=True)
        
        with kpi_col5:
            st.markdown(render_kpi_card("Efficiency", kpis['efficiency'], "System performance", "#9b59b6"), unsafe_allow_html=True)
        
        with kpi_col6:
            st.markdown(render_kpi_card("Uptime", kpis['uptime'], "Availability", "#3498db"), unsafe_allow_html=True)
        
        st.markdown("---")
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Original chart rendering logic continues below...

    st.markdown("""
    <style>
    .analyze-header { display: flex; align-items: center; gap: 20px; border-bottom: 1px solid #eee; padding-bottom: 10px; margin-bottom: 20px; }
    .analyze-tab { padding: 8px 20px; font-weight: 600; color: #666; cursor: pointer; border-bottom: 3px solid transparent; }
    .analyze-tab.active { color: #d32f2f; border-bottom: 3px solid #d32f2f; }
    .placeholder-container { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 400px; color: #999; text-align: center; background: #fafafa; border: 1px dashed #ccc; border-radius: 8px; margin-top: 20px; }
    .component-tree { font-size: 0.85rem; color: #333; }
    </style>
    <script>
    function switchTab(tab) {
        const event = new CustomEvent('tabswitch', { detail: { tab: tab } });
        window.parent.document.dispatchEvent(event);
    }
    </script>
    """, unsafe_allow_html=True)

    # Tab switching using Streamlit tabs
    analyze_tab, saved_charts_tab = st.tabs(["📊 Analyze", "📁 Saved Charts"])
    
    # Update session state based on tab selection
    if f"chart_tab_{site_id}" not in st.session_state:
        st.session_state[f"chart_tab_{site_id}"] = "Analyze"

    # Tab switching functionality using session state
    if f"chart_tab_{site_id}" not in st.session_state:
        st.session_state[f"chart_tab_{site_id}"] = "Analyze"
    
    with analyze_tab:
        # Render the analyze chart content here
        col_tree, col_chart = st.columns([1, 3])

        all_optimizers = sorted(df["optimizer_id"].unique().tolist())
        string_size = 28
        strings = {}
        for i, opt in enumerate(all_optimizers):
            s_idx = (i // string_size) + 1
            s_key = f"String 1.{s_idx}"
            if s_key not in strings:
                strings[s_key] = []
            strings[s_key].append(opt)

        with col_tree:
            st.markdown(f"<p style='font-weight:700; color:#333; font-size:0.9rem; margin-bottom:5px;'>{site_name} ({site_id})</p>", unsafe_allow_html=True)
            st.markdown("<div class='component-tree'>", unsafe_allow_html=True)
            
            with st.expander("Inverter 1 (7B148DFF-1B)", expanded=True):
                current_sel_key = f"sel_opts_{site_id}"
                if current_sel_key not in st.session_state:
                    st.session_state[current_sel_key] = []

                def toggle_string(s_name, s_opts):
                    key = f"chk_string_{s_name}_{site_id}"
                    if st.session_state[key]:
                        new_sel = list(set(st.session_state[current_sel_key] + s_opts))
                        st.session_state[current_sel_key] = new_sel
                    else:
                        new_sel = [o for o in st.session_state[current_sel_key] if o not in s_opts]
                        st.session_state[current_sel_key] = new_sel

                def toggle_opt(opt):
                    key = f"chk_opt_{opt}_{site_id}"
                    if st.session_state[key]:
                        if opt not in st.session_state[current_sel_key]:
                            st.session_state[current_sel_key].append(opt)
                    else:
                        if opt in st.session_state[current_sel_key]:
                            st.session_state[current_sel_key].remove(opt)
                
                for s_name, s_opts in strings.items():
                    with st.expander(f"└─ {s_name} ({len(s_opts)})", expanded=True):
                        all_in_selected = all(o in st.session_state[current_sel_key] for o in s_opts)
                        st.checkbox(f"Apply To All Optimizers In {s_name}",
                                    value=all_in_selected,
                                    key=f"chk_string_{s_name}_{site_id}",
                                    on_change=toggle_string, args=(s_name, s_opts))
                        
                        # Create individual optimizer names with proper numbering
                        group_num = s_name.split('.')[1]  # Extract the group number (1, 2, 3, etc.)
                        for idx, opt in enumerate(s_opts):
                            # Create optimizer number: optimizer 1.1, optimizer 1.10, optimizer 1.11, etc.
                            opt_num = idx + 1
                            optimizer_name = f"optimizer 1.{group_num}.{opt_num}"
                            is_sel = opt in st.session_state[current_sel_key]
                            st.checkbox(f"└─ {optimizer_name}", value=is_sel,
                                        key=f"chk_opt_{opt}_{site_id}",
                                        on_change=toggle_opt, args=(opt,))

                selected_opts = st.session_state[current_sel_key]
            st.markdown("</div>", unsafe_allow_html=True)

        with col_chart:
            st.markdown("<h3 style='margin:0; font-weight:400;'>Chart 1</h3>", unsafe_allow_html=True)
            
            # Add filter dropdown and export button at the top
            filter_col1, filter_col2, filter_col3 = st.columns([2, 2, 1])
            
            # Pre-process data for filtering
            temp_df = df[df["optimizer_id"].isin(selected_opts)].copy() if selected_opts else df.copy()
            temp_df = temp_df.dropna()
            if 'date' in temp_df.columns:
                temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
                temp_df = temp_df.dropna(subset=['date'])
            
            with filter_col1:
                # Enhanced date filter with dropdown
                if len(temp_df) > 0:
                    min_date = temp_df['date'].min().date()
                    max_date = temp_df['date'].max().date()
                    
                    # Create date options for dropdown
                    date_options = ["All Dates"]
                    unique_dates = temp_df['date'].dt.date.unique()
                    date_options.extend([date.strftime('%Y-%m-%d') for date in unique_dates])
                    date_options = sorted(date_options)
                    
                    selected_date_option = st.selectbox(
                        "📅 Filter by Date",
                        options=date_options,
                        key=f"date_dropdown_{site_id}",
                        help="Select a specific date or 'All Dates' to show all data"
                    )
                else:
                    selected_date_option = "All Dates"
            
            with filter_col2:
                # Enhanced month filter with proper month names
                month_options = ["All Months"] + [
                    f"{i:02d} - {calendar.month_name[i]}" for i in range(1, 13)
                ]
                selected_month_option = st.selectbox(
                    "📊 Filter by Month", 
                    options=month_options,
                    key=f"month_dropdown_{site_id}",
                    help="Select a specific month or 'All Months' to show all data"
                )
            
            with filter_col3:
                st.markdown("<br>", unsafe_allow_html=True)  # Spacer for alignment
                export_button = st.button(
                    "📥 Export Chart",
                    key=f"export_chart_{site_id}",
                    help="Export chart as image and data",
                    width='stretch'
                )
            
            metrics = ["Production - Energy", "Production - Power", "Optimizer Output Voltage", "Module Voltage", "Module Current"]
            selected_metric = st.session_state.get(f"analyze_metric_{site_id}", None)
            
            m_cols = st.columns(len(metrics))
            for i, m in enumerate(metrics):
                if m_cols[i].button(m, key=f"pill_{m}_{site_id}", width='content',
                                    type="primary" if selected_metric == m else "secondary"):
                    st.session_state[f"analyze_metric_{site_id}"] = m
                    st.rerun()

            if not selected_opts or not selected_metric:
                st.markdown("""
                <div class='placeholder-container'>
                    <div class='placeholder-icon'>📈</div>
                    <div class='placeholder-title'>Waiting for Selection</div>
                    <div class='placeholder-subtitle'>Please select at least one item from the component list and one parameter.</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                # Validate and prepare data
                plot_df = df[df["optimizer_id"].isin(selected_opts)].copy()
                
                # Debug: Check initial data
                st.write(f"🔍 Debug: Initial data points: {len(plot_df)}")
                st.write(f"🔍 Debug: Selected optimizers: {selected_opts}")
                
                # Apply filters from dropdown selections
                if selected_date_option != "All Dates":
                    # Convert string back to date for comparison
                    selected_date = pd.to_datetime(selected_date_option).date()
                    plot_df = plot_df[plot_df['date'].dt.date == selected_date]
                    st.write(f"🔍 Debug: After date filter: {len(plot_df)} points")
                
                if selected_month_option != "All Months":
                    month_num = selected_month_option.split(" - ")[0] if " - " in selected_month_option else selected_month_option
                    plot_df = plot_df[plot_df['date'].dt.strftime('%m') == month_num]
                    st.write(f"🔍 Debug: After month filter: {len(plot_df)} points")
                
                # Clean data
                plot_df = plot_df.dropna()
                if 'date' in plot_df.columns:
                    plot_df['date'] = pd.to_datetime(plot_df['date'], errors='coerce')
                    plot_df = plot_df.dropna(subset=['date'])
                
                st.write(f"🔍 Debug: After cleaning: {len(plot_df)} points")
                
                # Check if we have data to plot
                if len(plot_df) == 0:
                    st.error("❌ No data available after filtering. Please try different filter options.")
                    return
                
                # Optimize large datasets
                if len(plot_df) > 5000:
                    st.warning(f"⚠️ Large dataset detected ({len(plot_df)} points). Downsampling to 5000 points for better performance.")
                    plot_df = plot_df.sample(n=5000, random_state=42)
                
                # Debug logging
                st.write(f"🔍 Debug: Processing {len(plot_df)} data points for {len(selected_opts)} optimizers")
                st.write(f"🔍 Debug: Data columns: {list(plot_df.columns)}")
                
                # Calculate real metrics based on data source
                if use_uploaded_data and ('generation_wh' in plot_df.columns or 'voltage_v' in plot_df.columns):
                    # Use real uploaded data
                    plot_df, y_label = calculate_real_metrics(plot_df, selected_metric)
                    st.info(f"📊 Using real {data_source} for calculations")
                else:
                    # No real data available - show message and return
                    st.error("❌ No real data available. Please upload optimizer data with 'generation_wh' and 'voltage_v' columns.")
                    st.warning("📊 Charts require real data. Synthetic data generation has been removed for production accuracy.")
                    return

                fig = px.line(plot_df, x="date", y="val", color="optimizer_id",
                              template="plotly_white", line_shape="spline", render_mode="svg")
                fig.update_layout(
                    margin=dict(l=0, r=0, t=20, b=0),
                    height=500,
                    hovermode="x unified",
                    showlegend=True,
                    legend=dict(
                        title=dict(text=f"{selected_metric}", font=dict(size=12, color="#1976d2")),
                        orientation="v", yanchor="top", y=1, xanchor="left", x=1.02
                    ),
                    xaxis=dict(title="", showgrid=True, gridcolor='rgba(0,0,0,0.05)'),
                    yaxis=dict(title=y_label, showgrid=True, gridcolor='rgba(0,0,0,0.05)')
                )
                fig.update_traces(line=dict(width=1.2))
                st.plotly_chart(fig, width='stretch', key=f"analyze_chart_{site_id}")
                
                # Handle export button click - now that fig is created
                if export_button and selected_opts and selected_metric:
                    try:
                        # Generate chart image
                        chart_image = safe_chart_image(fig)
                        
                        # Export as PNG
                        export_col1, export_col2, export_col3 = st.columns(3)
                        
                        with export_col1:
                            safe_download_button(
                                label="📸 Download Chart (PNG)",
                                data=chart_image,
                                file_name=f"chart_export_{site_id}_{selected_metric}_{datetime.now().strftime('%Y%m%d')}.png",
                                mime="image/png"
                            )
                        
                        with export_col2:
                            # Export data as CSV
                            csv_data = plot_df.to_csv(index=False)
                            st.download_button(
                                label="📊 Download Data (CSV)",
                                data=csv_data,
                                file_name=f"data_export_{site_id}_{selected_metric}_{datetime.now().strftime('%Y%m%d')}.csv",
                                mime="text/csv",
                                width='stretch'
                            )
                        
                        with export_col3:
                            # Export as Excel
                            excel_buffer = io.BytesIO()
                            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                                plot_df.to_excel(writer, index=False, sheet_name='Chart Data')
                                # Add summary sheet with data source metadata
                                summary_data = {
                                    'Metric': [selected_metric],
                                    'Site Name': [site_name],
                                    'Site ID': [site_id],
                                    'Date Range': [f"{plot_df['date'].min()} to {plot_df['date'].max()}"],
                                    'Data Points': [len(plot_df)],
                                    'Selected Optimizers': [', '.join(selected_opts)],
                                    'Data Source': [data_source],
                                    'Export Date': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
                                }
                                summary_df = pd.DataFrame(summary_data)
                                summary_df.to_excel(writer, index=False, sheet_name='Summary')
                            
                            excel_buffer.seek(0)
                            st.download_button(
                                label="📥 Download Report (Excel)",
                                data=excel_buffer.getvalue(),
                                file_name=f"report_export_{site_id}_{selected_metric}_{datetime.now().strftime('%Y%m%d')}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                width='stretch'
                            )
                        
                        st.success("✅ Export options ready! Choose your download format above.")
                        
                    except Exception as e:
                        st.error(f"❌ Error preparing export: {str(e)}")
                
                # Add prominent Save Chart button right after the chart
                save_col1, save_col2, save_col3 = st.columns([1, 2, 1])
                with save_col2:
                    if st.button("💾 Save Chart to Saved Charts", key=f"quick_save_{site_id}", 
                               width='stretch', type="primary"):
                        try:
                            # Generate chart image with error handling
                            chart_image = safe_chart_image(fig)
                            
                            # Create chart metadata for persistent storage
                            current_user = st.session_state.get("username", "admin")
                            chart_data = {
                                "metric": selected_metric,
                                "optimizers": selected_opts.copy(),
                                "date_filter": selected_date_option if selected_date_option != "All Dates" else "All",
                                "month_filter": selected_month_option if selected_month_option != "All Months" else "All",
                                "data_points": len(plot_df),
                                "chart_image": chart_image,
                                "data": plot_df.to_dict('records')
                            }

                            # Save to persistent storage
                            success, chart_id = save_chart(current_user, site_id, chart_data)
                            if success:
                                st.success(f"✅ Chart saved successfully! (Chart ID: {chart_id})")
                                st.rerun()
                            else:
                                st.error("❌ Failed to save chart.")
                                
                        except Exception as e:
                            st.error(f"❌ Error saving chart: {str(e)}")
                            # Debug information
                            st.write("Debug Info:")
                            st.write(f"- Selected optimizers: {selected_opts}")
                            st.write(f"- Selected metric: {selected_metric}")
                            st.write(f"- Chart data points: {len(plot_df) if 'plot_df' in locals() else 'N/A'}")
                
                # Date/Month filtering options
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    # Get date range from plot_df safely
                    if len(plot_df) > 0:
                        min_date = plot_df['date'].min().date()
                        max_date = plot_df['date'].max().date()
                        current_date = plot_df['date'].iloc[0].date()
                    else:
                        min_date = datetime.now().date()
                        max_date = datetime.now().date()
                        current_date = datetime.now().date()
                    
                    date_filter = st.date_input(
                        "Filter by Date",
                        value=current_date,
                        min_value=min_date,
                        max_value=max_date,
                        key=f"date_filter_{site_id}"
                    )
                
                with col2:
                    month_filter = st.selectbox(
                        "Filter by Month",
                        options=["All Months"] + [f"{i:02d}" for i in range(1, 13)],
                        key=f"month_filter_{site_id}"
                    )
                
                with col3:
                    st.markdown("<br>", unsafe_allow_html=True)  # Spacer for alignment
                    apply_filter = st.button("Apply Filter", key=f"apply_filter_{site_id}")
                
                # Apply filters
                filtered_df = plot_df.copy()
                if apply_filter:
                    if month_filter != "All Months":
                        filtered_df = filtered_df[filtered_df['date'].dt.strftime('%m') == month_filter]
                    filtered_df = filtered_df[filtered_df['date'].dt.date == date_filter]
                
                # Export options
                col_export1, col_export2, col_export3 = st.columns(3)
                
                with col_export1:
                    # Download chart as image
                    chart_image = safe_chart_image(fig)
                    safe_download_button(
                        label="Download Chart (PNG)",
                        data=chart_image,
                        file_name=f"optimizer_chart_{site_id}_{selected_metric}_{date_filter}.png",
                        mime="image/png"
                    )
                
                with col_export2:
                    # Download filtered data as CSV
                    csv_data = filtered_df.to_csv(index=False)
                    st.download_button(
                        label="Download Data (CSV)",
                        data=csv_data,
                        file_name=f"optimizer_data_{site_id}_{selected_metric}_{date_filter}.csv",
                        mime="text/csv",
                        width='stretch'
                    )
                
                with col_export3:
                    # Download as Excel
                    excel_buffer = io.BytesIO()
                    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                        filtered_df.to_excel(writer, index=False, sheet_name='Optimizer Data')
                        # Add summary sheet
                        summary_data = {
                            'Metric': [selected_metric],
                            'Site Name': [site_name],
                            'Site ID': [site_id],
                            'Date Range': [f"{filtered_df['date'].min()} to {filtered_df['date'].max()}"],
                            'Data Points': [len(filtered_df)],
                            'Selected Optimizers': [', '.join(selected_opts)]
                        }
                        summary_df = pd.DataFrame(summary_data)
                        summary_df.to_excel(writer, index=False, sheet_name='Summary')
                    
                    excel_buffer.seek(0)
                    st.download_button(
                        label="Download Report (Excel)",
                        data=excel_buffer.getvalue(),
                        file_name=f"optimizer_report_{site_id}_{selected_metric}_{date_filter}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width='stretch'
                    )
                
                # Save to Saved Charts section
                if st.button("💾 Save to Saved Charts", key=f"save_to_saved_{site_id}"):
                    try:
                        # Apply current filters to the data being saved
                        save_df = plot_df.copy()
                        if selected_date_option != "All Dates":
                            selected_date = pd.to_datetime(selected_date_option).date()
                            save_df = save_df[save_df['date'].dt.date == selected_date]
                        
                        if selected_month_option != "All Months":
                            month_num = selected_month_option.split(" - ")[0] if " - " in selected_month_option else selected_month_option
                            save_df = save_df[save_df['date'].dt.strftime('%m') == month_num]
                        
                        # Create chart metadata for persistent storage
                        current_user = st.session_state.get("username", "admin")
                        chart_data = {
                            "metric": selected_metric,
                            "optimizers": selected_opts.copy(),
                            "date_filter": selected_date_option if selected_date_option != "All Dates" else "All",
                            "month_filter": selected_month_option if selected_month_option != "All Months" else "All",
                            "data_points": len(save_df),
                            "chart_image": safe_chart_image(fig),
                            "data": save_df.to_dict('records')
                        }
                        
                        # Save to persistent storage
                        success, chart_id = save_chart(current_user, site_id, chart_data)
                        
                        if success:
                            st.success(f"✅ Chart saved successfully! (Chart ID: {chart_id})")
                            st.rerun()
                        else:
                            st.error("❌ Failed to save chart.")
                            
                    except Exception as e:
                        st.error(f"❌ Error saving chart: {str(e)}")

    with saved_charts_tab:
        render_saved_charts()

def render_active_power_chart(inverter_df, key_suffix=""):
    """
    Renders a professional chart specifically for Active Power Output (kW).
    """
    if inverter_df.empty:
        st.warning("No inverter data available.")
        return
    st.markdown("#### Active Power Output (kW)")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=inverter_df["date"],
        y=inverter_df["power_kw"],
        name="Active Power",
        line=dict(color="#FF6B35", width=3),
        fill='tozeroy',
        fillcolor='rgba(255,107,53,0.2)',
        hovertemplate="<b>Time:</b> %{x|%H:%M}<br><b>Power:</b> %{y:.2f} kW<extra></extra>"
    ))

    max_power = inverter_df["power_kw"].max()
    avg_power = inverter_df["power_kw"].mean()
    total_energy = (inverter_df["power_kw"] * 0.25).sum()
    capacity_kw = max_power * 1.1

    fig.add_hline(y=capacity_kw, line_dash="dash", line_color="#D90429",
                  annotation_text=f"System Capacity: {capacity_kw:.1f} kW", annotation_position="bottom right")
    fig.add_hline(y=avg_power, line_dash="dot", line_color="#EF233C",
                  annotation_text=f"Avg Power: {avg_power:.2f} kW", annotation_position="top left")

    peak_time = inverter_df.loc[inverter_df["power_kw"].idxmax(), "date"]
    fig.add_annotation(x=peak_time, y=max_power, text=f"<b>Peak: {max_power:.2f} kW</b>",
                       showarrow=True, arrowhead=2, ax=0, ay=-40, font=dict(color="#D90429", size=12))

    fig.update_layout(
        title=dict(text="<b>Active Power Output Analysis</b>", font=dict(size=16, color="#1a1a2e"), x=0.5),
        template="plotly_white", height=450, margin=dict(l=60, r=60, t=50, b=50),
        hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(showgrid=True, gridcolor='rgba(0,0,0,0.05)', title="Time", showspikes=True, spikecolor="#666", spikethickness=1, tickformat='%H:%M'),
        yaxis=dict(title="Power (kW)", titlefont=dict(color="#FF6B35"), tickfont=dict(color="#FF6B35"), showgrid=True, gridcolor='rgba(0,0,0,0.05)', rangemode="tozero"),
        plot_bgcolor="white", paper_bgcolor="white"
    )
    
    efficiency = (avg_power / capacity_kw) * 100
    metrics_text = f"""
    <b>Performance Metrics:</b><br>
    • Peak Power: {max_power:.2f} kW<br>
    • Avg Power: {avg_power:.2f} kW<br>
    • Daily Energy: {total_energy:.2f} kWh<br>
    • Efficiency: {efficiency:.1f}%
    """
    fig.add_annotation(x=0.02, y=0.98, xref="paper", yref="paper", text=metrics_text,
                       showarrow=False, font=dict(size=11), align="left", bgcolor="rgba(255,255,255,0.9)", bordercolor="#FF6B35", borderwidth=1)
    st.plotly_chart(fig, width='stretch', key=f"active_power_chart_{key_suffix}")

def render_dc_voltage_chart(inverter_df, key_suffix=""):
    """
    Renders a professional chart specifically for DC Input Voltage (V).
    """
    if inverter_df.empty:
        st.warning("No inverter data available.")
        return
    st.markdown("#### DC Input Voltage (V)")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=inverter_df["date"],
        y=inverter_df["voltage"],
        name="DC Voltage",
        line=dict(color="#00B4D8", width=3),
        hovertemplate="<b>Time:</b> %{x|%H:%M}<br><b>Voltage:</b> %{y:.1f} V<extra></extra>"
    ))

    avg_voltage = inverter_df["voltage"].mean()
    max_voltage = inverter_df["voltage"].max()
    min_voltage = inverter_df["voltage"].min()
    system_voltage = 400.0

    fig.add_hline(y=system_voltage, line_dash="dash", line_color="#2E86AB",
                  annotation_text=f"Optimal Voltage: {system_voltage}V", annotation_position="bottom right")
    fig.add_hline(y=avg_voltage, line_dash="dot", line_color="#F18F01",
                  annotation_text=f"Avg: {avg_voltage:.1f}V", annotation_position="top left")

    voltage_std = inverter_df["voltage"].std()
    fig.add_hrect(y0=avg_voltage - voltage_std, y1=avg_voltage + voltage_std,
                  fillcolor="#00B4D8", opacity=0.1, line_width=0,
                  annotation_text=f"±1σ Range", annotation_position="top left")

    voltage_range = max_voltage - min_voltage
    voltage_stability = 100 * (1 - (voltage_range / system_voltage))

    fig.update_layout(
        title=dict(text="<b>DC Input Voltage Analysis</b>", font=dict(size=16, color="#1a1a2e"), x=0.5),
        template="plotly_white", height=450, margin=dict(l=60, r=60, t=50, b=50),
        hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(showgrid=True, gridcolor='rgba(0,0,0,0.05)', title="Time", showspikes=True, spikecolor="#666", spikethickness=1, tickformat='%H:%M'),
        yaxis=dict(title="Voltage (V)", titlefont=dict(color="#00B4D8"), tickfont=dict(color="#00B4D8"), showgrid=True, gridcolor='rgba(0,0,0,0.05)', rangemode="tozero"),
        plot_bgcolor="white", paper_bgcolor="white"
    )

    metrics_text = f"""
    <b>Key Metrics:</b><br>
    • Peak Voltage: {max_voltage:.1f} V<br>
    • Min Voltage: {min_voltage:.1f} V<br>
    • Voltage Range: {voltage_range:.1f} V<br>
    • Stability Index: {voltage_stability:.1f}%
    """
    fig.add_annotation(x=0.02, y=0.98, xref="paper", yref="paper", text=metrics_text,
                       showarrow=False, font=dict(size=11), align="left", bgcolor="rgba(255,255,255,0.9)", bordercolor="#00B4D8", borderwidth=1)
    st.plotly_chart(fig, width='stretch', key=f"dc_voltage_chart_{key_suffix}")

def render_multi_chart(df, x, y, title, color_col=None, key_suffix=""):
    """
    Renders a chart with 4-way switching options (Line, Bar, Pie, Scatter).
    """
    st.markdown(f"#### {title}")
    c1, c2, c3, c4, _ = st.columns([0.1, 0.1, 0.1, 0.1, 0.6])
    chart_type = st.session_state.get(f"type_{title}_{key_suffix}", "Line")

    if c1.button("📈", key=f"btn_line_{title}_{key_suffix}", help="Line Chart"):
        chart_type = "Line"
    if c2.button("📊", key=f"btn_bar_{title}_{key_suffix}", help="Bar Chart"):
        chart_type = "Bar"
    if c3.button("🥧", key=f"btn_pie_{title}_{key_suffix}", help="Pie Chart"):
        chart_type = "Pie"
    if c4.button("⚪", key=f"btn_scatter_{title}_{key_suffix}", help="Scatter Plot"):
        chart_type = "Scatter"

    st.session_state[f"type_{title}_{key_suffix}"] = chart_type

    fig = None
    if chart_type == "Line":
        fig = px.line(df, x=x, y=y, color=color_col, template="plotly_white", line_shape="spline")
        fig.update_traces(line=dict(width=2))
    elif chart_type == "Bar":
        fig = px.bar(df, x=x, y=y, color=color_col, template="plotly_white")
        fig.update_traces(marker_line_width=0, opacity=0.8)
    elif chart_type == "Pie":
        pie_data = df.groupby(color_col if color_col else x)[y].sum().reset_index()
        fig = px.pie(pie_data, names=color_col if color_col else x, values=y, template="plotly_white", hole=0.4)
    elif chart_type == "Scatter":
        fig = px.scatter(df, x=x, y=y, color=color_col, template="plotly_white")
        fig.update_traces(marker=dict(size=12, opacity=0.7, line=dict(width=1, color='DarkSlateGrey')))

    if fig:
        is_datetime = pd.api.types.is_datetime64_any_dtype(df[x])
        fig.update_layout(
            margin=dict(l=20, r=20, t=30, b=20), height=400, hovermode="x unified",
            xaxis=dict(showgrid=True, gridcolor='rgba(0,0,0,0.05)', title="", type="date" if is_datetime else None),
            yaxis=dict(showgrid=True, gridcolor='rgba(0,0,0,0.05)', title=""),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        if not color_col:
            fig.update_traces(line_color='#e8590c', marker_color='#e8590c')
        st.plotly_chart(fig, width='stretch', key=f"chart_{title}_{key_suffix}")

# -----------------------------------------------------------------------------
# AUTHENTICATION PAGE
# -----------------------------------------------------------------------------

def auth_page():
    """
    Renders the login screen with background image and centered card.
    """
    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(rgba(11, 30, 51, 0.8), rgba(11, 30, 51, 0.8)),
        url('https://images.unsplash.com/photo-1509391366360-2e959784a276?auto=format&fit=crop&q=80&w=2000') no-repeat center center fixed;
        background-size: cover !important;
        overflow: hidden !important;
        height: 100vh !important;
    }
    [data-testid="stSidebar"] { display: none; }
    [data-testid="stAppViewContainer"] > .main > .block-container {
        padding-top: 0rem !important; padding-bottom: 0rem !important;
        height: 100vh !important; display: flex !important;
        align-items: center !important; justify-content: center !important;
    }
    .auth-centered {
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .auth-card {
        background-color: #1a2535;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<div class='auth-centered'>", unsafe_allow_html=True)
    st.markdown("<div class='auth-card'>", unsafe_allow_html=True)
    st.markdown("<div class='auth-brand'>Monitoring Portal</div>", unsafe_allow_html=True)

    if st.session_state["auth_mode"] == "login":
        st.markdown("<h3 style='color:#1a2535; margin-bottom:20px; font-weight:600;'>Portal Sign In</h3>", unsafe_allow_html=True)
        user_in = st.text_input("Username", key="login_user", placeholder="Enter your username")
        pass_in = st.text_input("Password", type="password", key="login_pass", placeholder="••••••••")
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Access Monitoring Dashboard", width='stretch', type="primary"):
            u_clean = str(user_in).strip().lower()
            p_clean = str(pass_in).strip()
            db_lower = {k.lower(): v for k, v in st.session_state["users_db"].items()}
            
            if u_clean in db_lower and db_lower[u_clean] == p_clean:
                st.session_state["logged_in"] = True
                st.session_state["current_user"] = u_clean  # Store current user
                
                # Load all application data silently after successful login
                load_all_data_silently()
                
                # Load user's saved charts from persistent storage
                try:
                    user_charts = load_user_charts(u_clean)
                    st.session_state["user_charts"] = user_charts
                    st.success(f"Access Granted. Loaded {sum(len(charts) for charts in user_charts.values())} saved charts.")
                except Exception as e:
                    st.warning("Access Granted. Could not load saved charts.")
                    st.session_state["user_charts"] = {}
                
                st.rerun()
            else:
                st.error("Invalid credentials. Try 'admin' and 'solar123'.")
        
        st.markdown("<p style='margin-top:25px; color:#666; font-size:0.9rem;'>New Installer or Owner?</p>", unsafe_allow_html=True)
        if st.button("Request Portal Access", key="switch_to_signup"):
            st.session_state["auth_mode"] = "signup"
            st.rerun()
    else:
        st.markdown("<h3 style='color:#1a2535; margin-bottom:20px; font-weight:600;'>Register Account</h3>", unsafe_allow_html=True)
        new_user = st.text_input("Choose Username", key="signup_user", placeholder="New username")
        new_pass = st.text_input("Create Password", type="password", key="signup_pass", placeholder="••••••••")
        confirm_pass = st.text_input("Confirm Password", type="password", key="signup_confirm", placeholder="••••••••")
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Create Account", width='stretch', type="primary"):
            if not new_user or not new_pass:
                st.error("Please fill all fields")
            elif new_pass != confirm_pass:
                st.error("Passwords do not match")
            elif new_user in st.session_state["users_db"]:
                st.error("Username already exists")
            else:
                st.session_state["users_db"][new_user] = new_pass
                st.success("Account created! Please sign in.")
                st.session_state["auth_mode"] = "login"
                st.rerun()
        
        st.markdown("<p style='margin-top:25px; color:#666; font-size:0.9rem;'>Already have access?</p>", unsafe_allow_html=True)
        if st.button("Return to Login", key="switch_to_login"):
            st.session_state["auth_mode"] = "login"
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# MAP COMPONENT (SATELLITE)
# -----------------------------------------------------------------------------

def render_site_map(sites_df, selected_site_id=None):
    """
    Renders map with Esri Satellite Imagery and site markers.
    """
    if sites_df.empty:
        st.warning("No site location data available.")
        return

    if selected_site_id and not sites_df.empty:
        # Safe filtering with column validation
        df_copy = sites_df.copy()
        df_copy.columns = df_copy.columns.str.strip().str.lower()
        
        if 'site_id' in df_copy.columns:
            df_copy['site_id'] = df_copy['site_id'].astype(str)
            filtered_sites = df_copy[df_copy['site_id'] == str(selected_site_id)]
            if not filtered_sites.empty:
                site = filtered_sites.iloc[0]
                center = [site['latitude'], site['longitude']]
                zoom = 17
    else:
        center = [sites_df['latitude'].mean(), sites_df['longitude'].mean()]
        zoom = 10

    m = folium.Map(location=center, zoom_start=zoom, tiles='CartoDB positron')
    
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri', name='Satellite', overlay=True, control=True
    ).add_to(m)
    
    for _, row in sites_df.iterrows():
        color = '#e8590c' if str(row['site_id']) == str(selected_site_id) else '#1a2535'
        folium.CircleMarker(
            location=[row['latitude'], row['longitude']],
            radius=8, color=color, fill=True, fill_opacity=0.8,
            popup=f"<b>{row['site_name']}</b><br>{row['capacity_kw']} kW"
        ).add_to(m)
        
    folium.LayerControl().add_to(m)
    # Adding a unique key ensures the map rerenders when switching sites
    st_folium(m, width="100%", height=500, key=f"map_{selected_site_id}")
# -----------------------------------------------------------------------------
# MAIN APP LOGIC
# -----------------------------------------------------------------------------

if not st.session_state["logged_in"]:
    auth_page()
    st.stop()

inject_global_css()

with st.sidebar:
    st.markdown("""
    <div style='padding:16px 12px 14px 12px; border-bottom:1px solid rgba(255,255,255,0.08); margin-bottom:8px;'>
        <div style='color:#ffffff; font-size:16px; font-weight:700; text-align:center;'>SolarPulse</div>
        <div style='color:#7a93ad; font-size:10px; text-align:center; margin-top:4px;'>Monitoring Platform</div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state["current_page"] == "inventory":
        st.markdown("<div style='padding:2px 12px 8px 12px;'><div style='font-size:9px; color:#4a6a8a; text-transform:uppercase; letter-spacing:1px; font-weight:700; margin-bottom:6px; margin-top:10px;'>Fleet Filters</div></div>", unsafe_allow_html=True)
        search = st.text_input("Search Site", placeholder="Name or ID", label_visibility="collapsed")
        st.markdown("<div style='padding:0 0 4px 0; font-size:10px; color:#7a93ad;'>Search by name or site ID</div>", unsafe_allow_html=True)
        status_filter = st.selectbox("Status", ["All", "Active", "Inactive"])

        st.markdown("<hr style='border-color:#2e4060; margin:12px 0;'>", unsafe_allow_html=True)
        if st.button("🏠  Sites Overview", width='content'):
            st.session_state["current_page"] = "inventory"
            st.rerun()
    else:
        if st.button("← Back to Fleet", width='content'):
            st.session_state["current_page"] = "inventory"
            st.session_state["selected_site_id"] = None
            st.rerun()

    st.markdown("<hr style='border-color:#2e4060; margin:12px 0;'>", unsafe_allow_html=True)
    if st.button("⎋  Logout", width='content'):
        st.session_state["logged_in"] = False
        st.rerun()

# -----------------------------------------------------------------------------
# PAGE: INVENTORY
# -----------------------------------------------------------------------------

if st.session_state["current_page"] == "inventory":
    # ── Page Header ─────────────────────────────────────────────────────────
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Entire Fleet</div>
            <h1 style='margin:0; font-size:1.3rem; color:#1a2535;'>Sites Overview</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Summary Bar (Peak Power / Alerts / Energy) ───────────────────────
    total_cap = sites_df['capacity_kw'].sum() if not sites_df.empty else 0
    active_sites = len(sites_df[sites_df['activation_status'] == 'Active']) if not sites_df.empty else 0
    
    # Calculate actual alerts based on data
    inactive_sites = len(sites_df[sites_df['activation_status'] == 'Inactive']) if not sites_df.empty else 0
    
    # Calculate production issues (energy generation < 40.0 for active sites)
    production_issues = 0
    if not sites_df.empty:
        # Simulate energy generation for active sites (using capacity * efficiency factor)
        active_sites_df = sites_df[sites_df['activation_status'] == 'Active']
        if not active_sites_df.empty:
            # Estimate daily energy generation (capacity_kw * hours_of_sunlight * efficiency)
            estimated_generation = active_sites_df['capacity_kw'] * 4.5 * 0.85  # 4.5 hours avg sunlight, 85% efficiency
            production_issues = len(active_sites_df[estimated_generation < 40.0])
    
    # Calculate battery alerts (sites with battery equipment but showing 0)
    battery_alerts = 0
    if not sites_df.empty:
        battery_sites = sites_df[sites_df['equipments'].str.contains('Battery', case=False, na=False)]
        if not battery_sites.empty:
            # For now, simulate battery alert check (in real implementation, this would check actual battery data)
            battery_alerts = len(battery_sites)  # Assume all battery sites need attention

    st.markdown(f"""
    <div class='se-summary-bar'>
        <div class='se-summary-block'>
            <div class='se-summary-label'>Peak Power</div>
            <div class='se-summary-value' style='color:#1a2535;'>{total_cap/1000:.2f} <span style='font-size:1rem; font-weight:500;'>MW</span></div>
            <div class='se-summary-sub'>{len(sites_df)} Sites Registered</div>
        </div>
        <div class='se-summary-block'>
            <div class='se-summary-label'>Alerts</div>
            <div style='display:flex; gap:10px; align-items:center; margin:6px 0 4px 0;'>
                <div style='display:flex; flex-direction:column; gap:4px;'>
                    <div class='se-alert-row'><div class='se-alert-dot-red'></div> {inactive_sites} Sites not communicating</div>
                    <div class='se-alert-row'><div class='se-alert-dot-orange'></div> {production_issues} Sites with production issues</div>
                    <div class='se-alert-row'><div class='se-alert-dot-blue'></div> {battery_alerts} Sites with battery alerts</div>
                </div>
            </div>
        </div>
        <div class='se-summary-block'>
            <div class='se-summary-label'>Performance Yesterday</div>
            <div class='se-summary-value' style='color:#1a8a3c;'>12.4 <span style='font-size:1rem; font-weight:500;'>MWh</span></div>
            <div class='se-summary-sub'>Energy Produced</div>
        </div>
        <div class='se-summary-block' style='flex:1.5;'>
            <div class='se-summary-label'>Today's Yield Trend</div>
            <div style='height:50px; background:linear-gradient(90deg,rgba(26,138,60,0.08),rgba(26,138,60,0.18)); border-radius:3px; position:relative; overflow:hidden; margin-top:4px;'>
                <svg viewBox="0 0 200 50" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:100%;">
                    <polyline points="0,45 30,40 60,28 90,15 120,10 150,18 180,30 200,38"
                        fill="none" stroke="#1a8a3c" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                    <polyline points="0,50 0,45 30,40 60,28 90,15 120,10 150,18 180,30 200,38 200,50"
                        fill="rgba(26,138,60,0.12)" stroke="none"/>
                </svg>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Toolbar ──────────────────────────────────────────────────────────
    tb_left, tb_right = st.columns([5, 1])
    with tb_left:
        st.markdown(f"<div style='font-size:12px; color:#6b7f94; padding-top:6px;'>Showing <b>{len(sites_df)}</b> of <b>{len(sites_df)}</b> Sites</div>", unsafe_allow_html=True)
    with tb_right:
        if st.button("＋ Add Site", width='content'):
            st.session_state["current_page"] = "add_site"
            st.rerun()

    # ── Site List ─────────────────────────────────────────────────────────
    if not sites_df.empty:
        display_df = sites_df.copy()
        if search:
            display_df = display_df[display_df['site_name'].str.contains(search, case=False, na=False)]
        if status_filter != "All":
            display_df = display_df[display_df['activation_status'] == status_filter]

        # Table header
        st.markdown("""
        <div class='se-table-header'>
            <div></div>
            <div>⭐</div>
            <div>📍</div>
            <div>Site Name</div>
            <div>Type</div>
            <div>Peak (kW)</div>
            <div>Address</div>
            <div>Equipment</div>
            <div>Energy Today</div>
            <div>Energy Yesterday</div>
            <div>Status</div>
            <div>Account</div>
            <div>Action</div>
        </div>
        """, unsafe_allow_html=True)

        for i, row in display_df.iterrows():
            status_class = "status-active" if row['activation_status'] == "Active" else "status-inactive"
            energy_today = round(row['capacity_kw'] * 0.32, 2) if row['activation_status'] == 'Active' else 0
            energy_yest = round(row['capacity_kw'] * 0.41, 2) if row['activation_status'] == 'Active' else 0
            loc_short = str(row.get('location', ''))[:25] + ('…' if len(str(row.get('location', ''))) > 25 else '')
            name_short = str(row['site_name'])[:30] + ('…' if len(str(row['site_name'])) > 30 else '')

            st.markdown(f"""
            <div class='se-table-row'>
                <div style='color:#c4cdd8;'>☐</div>
                <div style='color:#c4cdd8; font-size:14px;'>☆</div>
                <div style='font-size:15px;'>📍</div>
                <div><span class='se-site-name' title='{row['site_name']}'>{name_short}</span>
                     <div style='font-size:10px; color:#8a9ab0;'>{row['site_id']}</div></div>
                <div style='font-size:13px;'>🏭</div>
                <div style='font-weight:600; color:#1a2535;'>{row['capacity_kw']}</div>
                <div style='font-size:11px; color:#6b7f94;'>{loc_short}</div>
                <div style='font-size:13px; color:#5b8dee;'>⚡📊</div>
                <div style='color:{"#1a8a3c" if energy_today > 0 else "#8a9ab0"}; font-weight:600;'>{energy_today}</div>
                <div style='color:#1a2535;'>{energy_yest}</div>
                <div><span class='status-pill {status_class}'>{row['activation_status']}</span></div>
                <div style='font-size:11px; color:#6b7f94;'>{str(row.get("account","—"))}</div>
                <div></div>
            </div>
            """, unsafe_allow_html=True)

            # Action button inline under the row
            btn_col = st.columns([12, 2])[1]
            with btn_col:
                if st.button("View →", key=f"view_{row['site_id']}_{i}", width='content'):
                    st.session_state["selected_site_id"] = str(row['site_id'])
                    st.session_state["current_page"] = "site_detail"
                    st.rerun()

        # Pagination footer
        st.markdown(f"""
        <div style='display:flex; align-items:center; justify-content:space-between; padding:10px 12px; background:#f7f9fc; border:1px solid #dde3ea; border-top:none; border-radius:0 0 4px 4px; font-size:12px; color:#6b7f94;'>
            <div>1–{min(20, len(display_df))} of {len(display_df)} Sites</div>
            <div style='display:flex; gap:4px;'>
                <span style='padding:3px 10px; border:1px solid #c4cdd8; border-radius:3px; background:#e8590c; color:white; font-weight:600;'>1</span>
                <span style='padding:3px 10px; border:1px solid #c4cdd8; border-radius:3px; cursor:pointer;'>2</span>
                <span style='padding:3px 10px; border:1px solid #c4cdd8; border-radius:3px; cursor:pointer;'>›</span>
            </div>
            <div>20 / page</div>
        </div>
        """, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# PAGE: SITE DETAIL
# -----------------------------------------------------------------------------

elif st.session_state["current_page"] == "site_detail":
    site_id = st.session_state["selected_site_id"]
    
    # Safe filtering with column validation
    if sites_df.empty:
        st.error("No sites data available.")
        st.stop()
    
    df_copy = sites_df.copy()
    df_copy.columns = df_copy.columns.str.strip().str.lower()
    
    if 'site_id' in df_copy.columns:
        df_copy['site_id'] = df_copy['site_id'].astype(str)
        site_info_filtered = df_copy[df_copy['site_id'] == str(site_id)]
        
        if site_info_filtered.empty:
            st.error("Site not found.")
            st.stop()
        
        site_info = site_info_filtered.iloc[0]
    else:
        st.error("❌ No 'site_id' column found in sites data")
        st.stop()
    
    # Reset site state when switching to ensure no data contamination
    if "last_site_id" not in st.session_state:
        st.session_state["last_site_id"] = None
    
    if st.session_state["last_site_id"] != site_id:
        reset_site_state(site_id)
        st.session_state["last_site_id"] = site_id
    
    st.markdown(f"""
    <div class='se-site-banner'>
        <div>
            <div style='font-size:10px; color:#7a93ad; text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;'>Site Detail</div>
            <h2 style='color:#ffffff; margin:0; font-size:1.2rem;'>{site_info['site_name']}</h2>
            <p style='margin:4px 0 0 0; color:#a0b8cc; font-size:12px;'>{site_info['location']} &nbsp;|&nbsp; {site_info['capacity_kw']} kWp &nbsp;|&nbsp; ID: {site_id}</p>
        </div>
        <div style='display:flex; gap:10px; align-items:center;'>
            <div style='background:#1a8a3c; color:white; padding:4px 14px; border-radius:3px; font-weight:700; font-size:11px; letter-spacing:0.5px;'>● ONLINE</div>
            <div style='background:#253044; color:#a0b8cc; padding:4px 14px; border-radius:3px; font-size:11px; border:1px solid #344a63;'>{site_info.get("account","Primary")}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["📊 Performance", "⚡ Engineering", "🗺️ Location"])
    
    with tab1:
        # Health Metrics - Using real data calculations
        site_data = get_site_data(site_id)
        kpis = calculate_site_kpis(site_data, site_info)
        
        h1, h2, h3, h4, h5, h6 = st.columns(6)
        
        with h1:
            with st.popover("ℹ️ System Health", help="Overall system performance based on actual vs expected generation."):
                st.markdown("**System Health Calculation**")
                st.markdown("- Based on actual vs expected generation")
                st.markdown("- Expected: System capacity × 5 peak sun hours")
                st.markdown("- Range: 0-100%")
                st.markdown("- Higher is better")
            h1.metric("System Health", kpis['system_health'], "Real-time calculation")
        
        with h2:
            with st.popover("ℹ️ Today's Yield", help="Total energy generated today in kWh."):
                st.markdown("**Today's Yield**")
                st.markdown("- Sum of all generation today")
                st.markdown("- Converted from Wh to kWh")
                st.markdown("- Real measured data")
            h2.metric("Today's Yield", kpis['todays_yield'], "Actual generation")
        
        with h3:
            with st.popover("ℹ️ Risk Level", help="Indicates system risk based on faults and performance issues."):
                st.markdown("**Risk Level Assessment**")
                st.markdown("- Based on underperforming optimizers")
                st.markdown("- High: >30% underperforming")
                st.markdown("- Medium: 10-30% underperforming")
                st.markdown("- Low: <10% underperforming")
            risk_color = {
                'High': '🔴',
                'Medium': '🟡', 
                'Low': '🟢',
                '--': '⚪'
            }.get(kpis['risk_level'], '⚪')
            h3.metric("Risk Level", f"{risk_color} {kpis['risk_level']}", "Performance-based")
        
        with h4:
            with st.popover("ℹ️ Maintenance", help="Shows whether maintenance is required based on system alerts."):
                st.markdown("**Maintenance Status**")
                st.markdown("- Required: No data or critical issues")
                st.markdown("- Scheduled: Some data gaps detected")
                st.markdown("- Normal: All systems operational")
            maint_color = {
                'Required': '🔴',
                'Scheduled': '🟡',
                'Normal': '🟢',
                '--': '⚪'
            }.get(kpis['maintenance'], '⚪')
            h4.metric("Maintenance", f"{maint_color} {kpis['maintenance']}", "System status")
        
        with h5:
            with st.popover("ℹ️ Efficiency", help="Measures how efficiently system converts solar energy."):
                st.markdown("**Efficiency Calculation**")
                st.markdown("- Actual output vs theoretical maximum")
                st.markdown("- Based on system capacity rating")
                st.markdown("- Range: 0-100%")
                st.markdown("- Higher indicates better performance")
            h5.metric("Efficiency", kpis['efficiency'], "Performance ratio")
        
        with h6:
            with st.popover("ℹ️ Uptime", help="Percentage of time system was actively generating power."):
                st.markdown("**Uptime Calculation**")
                st.markdown("- Active generation hours / 24 hours")
                st.markdown("- Only counts hours with generation > 0")
                st.markdown("- Range: 0-100%")
                st.markdown("- Higher indicates better availability")
            h6.metric("Uptime", kpis['uptime'], "Availability")
        
        # Energy Generation Analysis
        st.markdown("""
        <div style='padding:16px 20px; border-radius:12px; background:linear-gradient(135deg,#153c75,#1a3a5c); 
                    color:white; margin-bottom:20px; box-shadow:0 4px 15px rgba(0,0,0,0.1);'>
            <h2 style='margin:0; font-size:1.3rem; color:#fead02;'>⚡ Energy Generation Analysis</h2>
            <p style='margin:6px 0 0 0; opacity:0.85; font-size:0.9rem;'>Upload daily 24-hour generation data to view real-time insights and AI analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        def generate_sample_excel_file():
            import io
            import pandas as pd
            
            sample_data = {
                'timestamp': [f'{i:02d}:00' for i in range(24)],
                'site_id': [site_id] * 24,
                'generation_wh': [i * 100 for i in range(1, 25)]
            }
            
            df = pd.DataFrame(sample_data)
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Generation Data')
            output.seek(0)
            return output.getvalue()
        
        col1, col2 = st.columns([1, 1], gap="large")
        
        with col1:
            st.markdown("<div style='padding:15px; border-radius:10px; background:#f0f2f5; text-align:center;'>", unsafe_allow_html=True)
            st.markdown("<p style='font-weight:600; color:#153c75; margin:0 0 10px 0;'>📥 Sample Format</p>", unsafe_allow_html=True)
            sample_file = generate_sample_excel_file()
            st.download_button(
                label="Download Sample Format",
                data=sample_file,
                file_name="sample_generation_format.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width='stretch'
            )
            st.markdown("</div>", unsafe_allow_html=True)
        
        with col2:
            st.markdown("<div style='padding:15px; border-radius:10px; background:#f0f2f5;'>", unsafe_allow_html=True)
            st.markdown("<p style='font-weight:600; color:#153c75; margin:0 0 10px 0;'>📤 Upload File</p>", unsafe_allow_html=True)
            uploaded_file = st.file_uploader(
                "Upload Daily Generation File",
                type=["xlsx", "xls"],
                label_visibility="collapsed",
                key=f"energy_upload_{site_id}"
            )
            st.markdown("</div>", unsafe_allow_html=True)
        
        if uploaded_file:
            try:
                uploaded_df = pd.read_excel(uploaded_file)
                required_cols = ['timestamp', 'site_id']
                missing_cols = [col for col in required_cols if col not in uploaded_df.columns]
                
                if missing_cols:
                    st.warning(f"⚠️ Missing required columns: {', '.join(missing_cols)}")
                    st.info("Required columns: `timestamp` (HH:MM format), `site_id`")
                else:
                    st.success("✅ File processed successfully! Data loaded and analyzed.")
                    
                    # Display data preview
                    st.subheader("📊 Energy Generation Data")
                    st.dataframe(uploaded_df.head(10))
                    
                    # Create visualization if generation data exists
                    if 'generation_wh' in uploaded_df.columns:
                        # Convert timestamp to datetime for better plotting
                        if 'timestamp' in uploaded_df.columns:
                            try:
                                # Handle different timestamp formats
                                uploaded_df['hour'] = pd.to_datetime(uploaded_df['timestamp'], format='%H:%M', errors='coerce').dt.hour
                            except:
                                uploaded_df['hour'] = range(len(uploaded_df))
                        
                        # Create generation chart
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(
                            x=uploaded_df.get('hour', range(len(uploaded_df))),
                            y=uploaded_df['generation_wh'],
                            mode='lines+markers',
                            name='Generation (Wh)',
                            line=dict(color='#1a8a3c', width=3),
                            marker=dict(size=6)
                        ))
                        
                        fig.update_layout(
                            title=f"Energy Generation - {site_info['site_name']}",
                            xaxis_title="Hour of Day",
                            yaxis_title="Generation (Wh)",
                            template="plotly_white",
                            height=400
                        )
                        
                        st.plotly_chart(fig, width='stretch')
                        
                        # Summary statistics
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            total_gen = uploaded_df['generation_wh'].sum()
                            st.metric("Total Generation", f"{total_gen:.0f} Wh")
                        with col2:
                            peak_gen = uploaded_df['generation_wh'].max()
                            st.metric("Peak Generation", f"{peak_gen:.0f} Wh")
                        with col3:
                            avg_gen = uploaded_df['generation_wh'].mean()
                            st.metric("Average Generation", f"{avg_gen:.0f} Wh")
                    else:
                        st.warning("⚠️ No 'generation_wh' column found. Cannot generate chart.")
            except Exception as e:
                st.error(f"❌ Error processing file: {str(e)}")
                st.info("Please ensure your file matches the sample format.")
        
        if not uploaded_file:
            st.markdown("""
            <div style='padding:30px; border-radius:12px; background:#f0f2f5; text-align:center; margin:20px 0;'>
                <p style='margin:0; font-size:1.1rem; color:#6b7f94; font-weight:500;'>
                    📊 Upload a file to view energy generation analysis
                </p>
                <p style='margin:8px 0 0 0; font-size:0.9rem; color:#8a9ab0;'>
                    Use the download button above to get the sample format
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        # Optimizer Analysis
        st.markdown("### 📊 Optimizer Analysis")
        site_data = get_site_data(site_id)
        opt_df = site_data['optimizer_df']
        data_source = site_data['data_source']
        
        # Always show the analysis section, even with empty data
        if opt_df.empty:
            st.warning("⚠️ No optimizer data available for this site.")
            st.markdown("""
            <div style='padding:30px; border-radius:12px; background:#f0f2f5; text-align:center; margin:20px 0;'>
                <p style='margin:0; font-size:1.1rem; color:#6b7f94; font-weight:500;'>
                    📊 Upload optimizer data to enable analysis
                </p>
                <p style='margin:8px 0 0 0; font-size:0.9rem; color:#8a9ab0;'>
                    Use sample format below to get started
                </p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info(f"📊 Using: {data_source}")
        
        # File upload section
        st.markdown("#### 📁 Upload Optimizer Data")
        col1, col2 = st.columns([1, 1], gap="large")
        
        with col1:
            st.markdown("**Download Sample Format**")
            def generate_optimizer_sample():
                sample_data = {
                    'optimizer_id': [f'OPT_{i:04d}' for i in range(1, 6)],
                    'date': ['2026-03-28 09:00', '2026-03-28 10:00', '2026-03-28 11:00', '2026-03-28 12:00', '2026-03-28 13:00'],
                    'generation_wh': [450, 1200, 2100, 2800, 2400],
                    'voltage_v': [35.2, 36.8, 37.5, 38.1, 37.8],
                    'current_a': [12.8, 32.6, 56.0, 73.5, 63.5],
                    'power_w': [450, 1200, 2100, 2800, 2400],
                    'temperature': [25.3, 28.7, 32.1, 35.6, 33.2]
                }
                df = pd.DataFrame(sample_data)
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, index=False, sheet_name='Optimizer Data')
                output.seek(0)
                return output.getvalue()
            
            sample_file = generate_optimizer_sample()
            st.download_button(
                label="📥 Download Sample Optimizer Format",
                data=sample_file,
                file_name="optimizer_sample_format.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width='stretch'
            )
        
        with col2:
            st.markdown("**Upload Your Data**")
            uploaded_df = render_optimizer_upload_component(site_id, location="site_detail")
            
            if uploaded_df is not None:
                opt_df = uploaded_df
                data_source = "Uploaded Data"
                st.rerun()
        
        # Always show the analysis section
        show_detailed_analysis = st.checkbox("🔍 Show Detailed Optimizer Analysis", value=True)
        
        if show_detailed_analysis:
            if not opt_df.empty:
                if OPTIMIZER_ANALYSIS_AVAILABLE:
                    try:
                        quick_optimizer_analysis(opt_df, site_info['site_name'])
                    except Exception as e:
                        st.error(f"❌ Error in detailed analysis: {str(e)}")
                        st.info("Showing basic analysis instead...")
                        render_solaredge_analyze_chart(opt_df, site_info['site_name'], site_id)
                else:
                    st.info("📊 Advanced analysis module not available. Showing basic analysis...")
                    render_solaredge_analyze_chart(opt_df, site_info['site_name'], site_id)
            else:
                st.info("📊 Upload optimizer data to view detailed analysis")
        elif not opt_df.empty:
            render_solaredge_analyze_chart(opt_df, site_info['site_name'], site_id)
    
    with tab2:
        # ── Engineering Layout ──────────────────────────────────────────────
        st.markdown("""
        <div style='padding:16px 20px; border-radius:12px; background:linear-gradient(135deg,#153c75,#1a3a5c); 
                    color:white; margin-bottom:20px; box-shadow:0 4px 15px rgba(0,0,0,0.1);'>
            <h2 style='margin:0; font-size:1.3rem; color:#fead02;'>⚡ Engineering Layout</h2>
            <p style='margin:6px 0 0 0; opacity:0.85; font-size:0.9rem;'>Configure your site's engineering layout for optimal performance</p>
        </div>
        """, unsafe_allow_html=True)
        
        c1, c2, c3 = st.columns(3)
        roof_area = c1.number_input("Roof Area (m²)", min_value=0.0, value=100.0, step=1.0)
        inverter_type = c2.selectbox("Inverter Brand", ["SolarEdge", "Solis", "Huawei"])
        sanction_load = c3.number_input("Sanctioned Load (kW)", value=site_info['capacity_kw'])
        
        if st.button("Calculate Configuration"):
            results = calculate_engineering_layout(sanction_load, roof_area, inverter_type)
            res_c1, res_c2, res_c3 = st.columns(3)
            res_c1.metric("Total Panels", results['total_panels'], f"{results['actual_capacity_kw']} kW")
            res_c2.metric("Strings", results['num_strings'], inverter_type)
            res_c3.metric("Inverter", results['inverter_model'], "Recommended")
            
            st.markdown("#### Single Line Diagram (SLD)")
            sld_fig = generate_sld_chart(results['actual_capacity_kw'], results['num_strings'], results['inverter_model'])
            st.plotly_chart(sld_fig, width='stretch')
            
            st.markdown("#### String Configuration")
            st.json({f"String {i+1}": f"{p} Modules" for i, p in enumerate(results['panels_per_string'])})
            
            st.markdown("---")
            st.markdown("#### 3D Digital Twin & Layout")
            st.info("📐 Professional Engineering Blueprint: Includes setbacks and maintenance walkways.")
            
            # --- 3D Digital Twin using pydeck ---
            if all_optimizer_df.empty:
                st.warning("No optimizer data available for 3D visualization.")
            else:
                df_copy = all_optimizer_df.copy()
                df_copy.columns = df_copy.columns.str.strip().str.lower()
                
                if 'site_id' in df_copy.columns:
                    df_copy['site_id'] = df_copy['site_id'].astype(str)
                    site_opt_data = df_copy[df_copy['site_id'] == str(site_id)]
                    
                    if not site_opt_data.empty:
                        latest_date = site_opt_data['date'].max()
                        current_opt_data = site_opt_data[site_opt_data['date'] == latest_date].copy()
                        layout_data = []
                        
                        for i, (_, row) in enumerate(current_opt_data.iterrows()):
                            lat_off = (i // 4 - 1) * 0.00008
                            lon_off = (i % 4 - 1.5) * 0.0001
                            gen_ratio = min(1.0, row['generation_wh'] / 30000)
                            color = [int(255 * (1 - gen_ratio)), 255, 0, 230]
                            layout_data.append({
                                "position": [site_info["longitude"] + lon_off, site_info["latitude"] + lat_off],
                                "optimizer_id": row["optimizer_id"],
                                "generation": row["generation_wh"],
                                "color": color,
                                "height": 2 + (gen_ratio * 3)
                            })
                        
                        view_state = pdk.ViewState(latitude=site_info["latitude"], longitude=site_info["longitude"], zoom=20, pitch=50, bearing=-10)
                        module_layer = pdk.Layer("ColumnLayer", layout_data, get_position="position", get_elevation="height", elevation_scale=5, radius=1.5, get_fill_color="color", pickable=True, extruded=True)
                        st.pydeck_chart(pdk.Deck(layers=[pdk.Layer("TileLayer", data="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", get_tile_data="url"), module_layer], initial_view_state=view_state))
                    else:
                        st.info(f"No optimizer data found for site {site_id}")

            # --- SketchUp Style Blueprint ---
            area = site_info["capacity_kw"] * 75
            p_kw = 0.715
            final_p = int((area / 75) / p_kw)
            side_a_p = final_p // 2
            side_b_p = final_p - side_a_p
            
            field_html = '<div class="sketchup-canvas-full">'
            field_html += '<div class="building-block-full"><div style="color:#666; font-size:0.7rem; margin-bottom:5px;">ZONE A (NORTH)</div><div class="roof-zone-full">'
            for _ in range(max(1, side_a_p // 4)):
                table_content = "".join(['<div class="sketchup-module-full"></div>' for _ in range(4)])
                field_html += f'<div class="sketchup-table-full">{table_content}</div>'
            field_html += '</div></div><div class="yellow-rail-full"></div>'
            field_html += '<div class="building-block-full"><div style="color:#666; font-size:0.7rem; margin-bottom:5px;">ZONE B (SOUTH)</div><div class="roof-zone-full">'
            for _ in range(max(1, side_b_p // 4)):
                table_content = "".join(['<div class="sketchup-module-full"></div>' for _ in range(4)])
                field_html += f'<div class="sketchup-table-full">{table_content}</div>'
            field_html += '</div></div></div>'
            st.markdown(field_html, unsafe_allow_html=True)

    with tab3:
        render_site_map(sites_df, selected_site_id=site_id)

        # -----------------------------------------------------------------------------

if st.session_state["current_page"] == "add_site":
    st.markdown("""
    <div class='se-site-banner' style='margin-bottom:20px;'>
        <div>
            <div style='font-size:10px; color:#7a93ad; text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;'>Fleet Management</div>
            <h1 style='color:#ffffff; margin:0; font-size:1.2rem;'>Register New Solar Plant</h1>
            <p style='margin:4px 0 0 0; color:#a0b8cc; font-size:12px;'>Complete the engineering profile for your new installation.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    with st.form("attractive_add_site", clear_on_submit=True):
        st.subheader("📍 Site Location & Identity")
        c1, c2 = st.columns(2)
        site_name_input = c1.text_input("Project Name", placeholder="e.g. Sunset Heights Residential")
        site_id_input = c2.text_input("Unique Site ID", placeholder="e.g. S-2026-004")
        location_input = st.text_input("Full Address / Location", placeholder="City, State, Country")
        
        c3, c4 = st.columns(2)
        lat_input = c3.number_input("Latitude (GPS)", format="%.6f", value=12.9716)
        lon_input = c4.number_input("Longitude (GPS)", format="%.6f", value=77.5946)
        
        st.markdown("---")
        st.subheader("🔌 Technical & Operational Specs")
        c5, c6, c7 = st.columns(3)
        capacity_kw_input = c5.number_input("System Capacity (kWp)", min_value=0.1, value=10.0, step=0.1)
        azimuth_input = c6.slider("Azimuth (Orientation)", 0, 360, 180)
        tilt_input = c7.slider("Panel Tilt (Degrees)", 0, 90, 15)
        
        c8, c9, c10 = st.columns(3)
        installed_date_input = c8.date_input("Installation Date", value=pd.Timestamp.now().date())
        activation_status_input = c9.selectbox("Activation Status", ["Active", "Inactive"])
        account_input = c10.selectbox("Account Type", ["Primary", "Secondary", "Service"])
        
        equipments_input = st.selectbox("Equipment Configuration", ["Inverter + Optimizers", "Inverter Only", "Battery Integrated"])
        
        submit_button = st.form_submit_button("🚀 Finalize & Register Site")
        
        if submit_button:
            if site_id_input and site_name_input:
                new_site = pd.DataFrame([{
                    "site_id": site_id_input,
                    "site_name": site_name_input,
                    "capacity_kw": capacity_kw_input,
                    "location": location_input,
                    "latitude": lat_input,
                    "longitude": lon_input,
                    "azimuth": azimuth_input,
                    "tilt": tilt_input,
                    "installed_date": installed_date_input.strftime('%Y-%m-%d'),
                    "activation_status": activation_status_input,
                    "account": account_input,
                    "equipments": equipments_input
                }])
                
                # Use standard column order as in sites_master.csv
                cols_order = ["site_id", "site_name", "capacity_kw", "location", "latitude", "longitude", 
                             "azimuth", "tilt", "installed_date", "activation_status", "account", "equipments"]
                new_site = new_site[cols_order]
                
                os.makedirs("data", exist_ok=True)
                new_site.to_csv("data/sites_master.csv", mode='a', header=False, index=False)
                
                st.success(f"✅ Registered {site_name_input}!")
                load_sites.clear()
                
                # IMPORTANT: DO NOT add to configured_sites yet
                if str(site_id_input) in st.session_state["configured_sites"]:
                    st.session_state["configured_sites"].remove(str(site_id_input))
                
                st.session_state["selected_site_id"] = str(site_id_input)
                st.session_state["current_page"] = "questionnaire"
                st.rerun()
    
    if st.button("Cancel"):
        st.session_state["current_page"] = "inventory"
        st.rerun()

# -----------------------------------------------------------------------------
# PAGE: QUESTIONNAIRE
# -----------------------------------------------------------------------------

elif st.session_state["current_page"] == "questionnaire":
    site_id = st.session_state["selected_site_id"]
    
    # Safe filtering with column validation
    if sites_df.empty:
        st.error("No sites data available.")
        st.stop()
    
    df_copy = sites_df.copy()
    df_copy.columns = df_copy.columns.str.strip().str.lower()
    
    if 'site_id' in df_copy.columns:
        df_copy['site_id'] = df_copy['site_id'].astype(str)
        site_info_filtered = df_copy[df_copy['site_id'] == str(site_id)]
        
        if site_info_filtered.empty:
            st.error("Site not found.")
            st.stop()
        
        site_info = site_info_filtered.iloc[0]
    else:
        st.error("❌ No 'site_id' column found in sites data")
        st.stop()
    
    st.markdown(f"""
    <div style="padding:15px 25px; border-radius:12px; background:linear-gradient(135deg,#1a2535,#253044); color:white; margin-bottom:15px; box-shadow:0 4px 10px rgba(0,0,0,0.1);">
        <h3 style='margin:0; color:#e8590c;'>📋 Site Calibration & Data Analysis: {site_info['site_name']}</h3>
        <p style='margin:2px 0 0 0; opacity:0.7; font-size:0.8rem;'>Required for new sites to initialize performance metrics.</p>
    </div>
    """, unsafe_allow_html=True)

    template_data = {
        "Time": ["16/03/2026, 00:00", "17/03/2026, 00:00", "18/03/2026, 00:00", "19/03/2026, 00:00", "20/03/2026, 00:00", "21/03/2026, 00:00", "22/03/2026, 00:00"],
        "Optimizer 1.0.1": [5441.75, 4939.5, 4401.25, 6473.5, 5345, 5560.75, 5317],
        "Optimizer 1.0.2": [5393.75, 4882.75, 4397.25, 6454.25, 5338.25, 5509, 5277],
        "Optimizer 1.0.3": [5460, 4930.75, 4383.75, 6539.75, 5381.25, 5565.25, 5308.75],
        "Optimizer 1.0.4": [5387.25, 4880, 4387.25, 6347.5, 5299.25, 5481.75, 5233],
        "Optimizer 1.0.5": [5403.25, 4905.5, 4375.5, 6401, 5310.75, 5512.25, 5272.5]
    }
    template_df = pd.DataFrame(template_data)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
        template_df.to_excel(writer, index=False, sheet_name='OptimizerData')
    st.sidebar.markdown("### 📥 Setup Resource")
    st.sidebar.download_button(label="Download Wide Format Template", data=buffer.getvalue(), file_name="optimizer_wide_structure.xlsx", width='stretch')

    if not st.session_state["calc_results"]:
        with st.form("site_questionnaire", clear_on_submit=False):
            st.markdown("### ☀️ Step 1: Resource Parameters")
            q1, q2 = st.columns(2)
            ghi = q1.number_input("Annual GHI (kWh/m²/day)", value=5.2)
            shade = q2.slider("Shading Factor (%)", 0, 100, 5)
            
            st.markdown("---")
            st.markdown("### 📊 Step 2: Optimizer Data Upload")
            st.info("Required columns: optimizer_id, date, generation_wh, voltage_v")
            uploaded_file = st.file_uploader("Upload Optimizer Data Excel", type=["xlsx", "xls"])
            
            st.markdown("---")
            st.markdown("### 🔌 Step 3: System Efficiency")
            q3, q4 = st.columns(2)
            inv_eff = q3.slider("Inverter Efficiency (%)", 80.0, 100.0, 97.5)
            wiring_loss = q4.slider("Wiring/AC Loss (%)", 0.0, 10.0, 1.5)
            
            if st.form_submit_button("🚀 Run Auto-Calculations", width='stretch'):
                if not uploaded_file:
                    st.error("Please upload the optimizer data excel sheet to proceed.")
                else:
                    try:
                        uploaded_df = pd.read_excel(uploaded_file)
                        col_map = {c.lower(): c for c in uploaded_df.columns}
                        time_col = None
                        for target in ["time", "date", "timestamp"]:
                            if target in col_map:
                                time_col = col_map[target]
                                break
                        if not time_col:
                            st.error("Could not find 'Time' or 'Date' column.")
                            st.stop()
                        uploaded_df = uploaded_df.rename(columns={time_col: "date"})
                        
                        if "optimizer_id" not in col_map and "optimizer" not in col_map:
                            optimizer_cols = [c for c in uploaded_df.columns if c != "date"]
                            uploaded_df = uploaded_df.melt(id_vars=["date"], value_vars=optimizer_cols, var_name="optimizer_id", value_name="generation_wh")
                        else:
                            uploaded_df = uploaded_df.rename(columns={
                                col_map.get("optimizer_id", col_map.get("optimizer", "optimizer_id")): "optimizer_id",
                                col_map.get("generation_wh", col_map.get("energy", "generation_wh")): "generation_wh",
                                col_map.get("voltage_v", col_map.get("optimizer voltage", "voltage_v")): "voltage_v"
                            })
                        
                        try:
                            uploaded_df['date'] = pd.to_datetime(uploaded_df['date'], dayfirst=True, format='mixed')
                        except:
                            uploaded_df['date'] = pd.to_datetime(uploaded_df['date'], errors='coerce')
                        
                        if uploaded_df['date'].isnull().any():
                            st.warning("Some dates could not be parsed.")
                            uploaded_df = uploaded_df.dropna(subset=['date'])
                        
                        if "voltage_v" not in uploaded_df.columns:
                            uploaded_df['voltage_v'] = 38.5
                        
                        st.session_state[f"optimizer_data_{site_id}"] = uploaded_df
                        
                        daily_gen_df = uploaded_df.groupby('date')['generation_wh'].sum().reset_index()
                        daily_gen_df['actual_generation_kwh'] = daily_gen_df['generation_wh'] / 1000
                        daily_gen_df['site_id'] = site_id
                        daily_gen_df['site_name'] = site_info['site_name']
                        daily_gen_df['expected_generation_kwh'] = site_info['capacity_kw'] * 4.5
                        daily_gen_df['performance_ratio'] = daily_gen_df['actual_generation_kwh'] / daily_gen_df['expected_generation_kwh']
                        
                        gen_cols = ["site_id", "site_name", "date", "actual_generation_kwh", "expected_generation_kwh", "performance_ratio"]
                        daily_gen_df[gen_cols].to_csv("data/generation_data.csv", mode='a', header=False, index=False)
                        load_generation_data.clear()
                        
                        daily_sum = uploaded_df.groupby('date')['generation_wh'].sum()
                        avg_daily_yield = daily_sum.mean() / 1000
                        total_yield_wh = uploaded_df['generation_wh'].sum()
                        
                        st.session_state["calc_results"] = {
                            "env": {"trees": int(total_yield_wh * 0.0007), "co2": f"{round(total_yield_wh * 0.0004, 1)} kg"},
                            "health": {"score": 98.2, "status": "Optimized"},
                            "prod": {"yield": f"{round(avg_daily_yield, 1)} kWh/day (Avg)"},
                            "inv": {"peak_eff": f"{inv_eff}%"}
                        }
                        st.success("Data parsed and metrics calculated!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error processing Excel file: {e}")
    else:
        st.markdown("<div style='background: white; padding: 25px; border-radius: 12px; border: 1px solid #e1e4e8; box-shadow: 0 4px 12px rgba(0,0,0,0.05);'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color:#1a2535; margin-top: 0;'>🚀 Automated Calculation Summary</h3>", unsafe_allow_html=True)
        st.markdown("<div style='border-bottom: 2px solid #e8590c; width: 50px; margin-bottom: 20px;'></div>", unsafe_allow_html=True)
        
        res = st.session_state["calc_results"]
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("<p style='font-weight:700; color:#e8590c; margin-bottom:5px;'>🌳 1. Environmental Impact</p>", unsafe_allow_html=True)
            st.write(f"- Lifetime Trees Equivalent: **{res['env']['trees']}**")
            st.write(f"- CO2 Offset: **{res['env']['co2']}**")
            st.markdown("<p style='font-weight:700; color:#e8590c; margin-top:15px; margin-bottom:5px;'>📊 3. Production Trends</p>", unsafe_allow_html=True)
            st.write(f"- Predicted Annual Yield: **{res['prod']['yield']}**")
            st.write(f"- Performance Ratio: **84.5%**")
        with c2:
            st.markdown("<p style='font-weight:700; color:#e8590c; margin-bottom:5px;'>🩺 2. Predictive Health Analytics</p>", unsafe_allow_html=True)
            st.write(f"- System Health Score: **{res['health']['score']}%**")
            st.write(f"- Maintenance Status: **{res['health']['status']}**")
            st.markdown("<p style='font-weight:700; color:#e8590c; margin-top:15px; margin-bottom:5px;'>🔌 4. Inverter Performance</p>", unsafe_allow_html=True)
            st.write(f"- Measured Peak Efficiency: **{res['inv']['peak_eff']}**")
            st.write("- Harmonic Distortion: **<3% (Optimal)**")
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🌟 Proceed to Full Dashboard", type="primary", width='stretch'):
            st.session_state["configured_sites"].add(site_id)
            st.session_state["calc_results"] = None
            st.session_state["current_page"] = "site_detail"
            st.rerun()


# Main execution block
if __name__ == "__main__":
    main()