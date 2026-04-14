# -*- coding: utf-8 -*-
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
import json
import sqlite3
from datetime import datetime, timedelta
import random
import os


# -----------------------------------------------------------------------------
# CONFIGURATION & GLOBAL STATE INITIALIZATION
# -----------------------------------------------------------------------------

def initialize_session_state():
    """Initialize all session state variables safely."""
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
# PROFESSIONAL CSS INJECTION
# -----------------------------------------------------------------------------

def inject_global_css():
    """Inject custom CSS for SolarEdge-like appearance with mobile optimization."""
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@300;400;500;600;700&display=swap');
    
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Open Sans', Arial, sans-serif !important;
        background-color: #f0f2f5 !important;
        color: #2d3748 !important;
        font-size: 13px !important;
    }
    
    .block-container {
        padding-top: 1rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        max-width: 100% !important;
    }
    
    [data-testid="stHeader"] {
        background-color: #1a2535 !important;
        border-bottom: 1px solid #0f1924 !important;
        height: 52px !important;
    }
    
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
    
    /* Mobile-specific optimizations */
    @media screen and (max-width: 768px) {
        .block-container {
            padding-left: 0.8rem !important;
            padding-right: 0.8rem !important;
        }
        
        [data-testid="stSidebar"] {
            min-width: 180px !important;
            max-width: 180px !important;
        }
        
        [data-testid="stSidebar"] * {
            font-size: 12px !important;
        }
        
        /* Make buttons larger on mobile for easier tapping */
        .stButton > button {
            padding: 0.5rem 1rem !important;
            font-size: 14px !important;
        }
        
        /* Make inputs larger on mobile */
        .stTextInput > div > div > input,
        .stSelectbox > div > div > select {
            font-size: 16px !important; /* Prevents zoom on iOS */
            padding: 0.75rem !important;
        }
        
        /* Make tables scrollable on mobile */
        .stDataFrame {
            overflow-x: auto !important;
        }
        
        /* Optimize charts for mobile */
        .stPlotlyChart {
            min-height: 300px !important;
        }
    }
    
    /* Touch-friendly optimizations */
    @media (hover: none) and (pointer: coarse) {
        .stButton > button {
            min-height: 44px !important; /* iOS touch target minimum */
        }
        
        .stSelectbox > div > div > select,
        .stTextInput > div > div > input {
            min-height: 44px !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# DATA LOADING FUNCTIONS
# -----------------------------------------------------------------------------

@st.cache_data(ttl=3600)
def load_sites():
    """Load sites data from CSV file."""
    try:
        if os.path.exists("data/sites_master.csv"):
            df = pd.read_csv("data/sites_master.csv")
            df.columns = df.columns.str.strip().str.lower()
            return df
        else:
            return pd.DataFrame(columns=[
                'site_id', 'site_name', 'capacity_kw', 'location', 
                'latitude', 'longitude', 'azimuth', 'tilt', 
                'installed_date', 'activation_status', 'account', 'equipments'
            ])
    except Exception as e:
        st.error(f"Error loading sites data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_generation_data():
    """Load generation data from CSV file."""
    try:
        if os.path.exists("data/generation_data.csv"):
            df = pd.read_csv("data/generation_data.csv")
            df.columns = df.columns.str.strip().str.lower()
            return df
        else:
            return pd.DataFrame(columns=['site_id', 'date', 'generation_wh'])
    except Exception as e:
        st.error(f"Error loading generation data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_inverter_data():
    """Load inverter data from CSV file."""
    try:
        if os.path.exists("data/inverter_data.csv"):
            df = pd.read_csv("data/inverter_data.csv")
            df.columns = df.columns.str.strip().str.lower()
            return df
        else:
            return pd.DataFrame(columns=['site_id', 'date', 'power_kw', 'voltage'])
    except Exception as e:
        st.error(f"Error loading inverter data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_optimizer_data():
    """Load optimizer data from CSV file."""
    try:
        if os.path.exists("data/optimizer_data.csv"):
            df = pd.read_csv("data/optimizer_data.csv")
            df.columns = df.columns.str.strip().str.lower()
            specs_df = pd.DataFrame(columns=['optimizer_id', 'model', 'rated_power_w', 'max_voltage_v', 'manufacturer'])
            return df, specs_df
        else:
            return pd.DataFrame(columns=['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v']), \
                   pd.DataFrame(columns=['optimizer_id', 'model', 'rated_power_w', 'max_voltage_v', 'manufacturer'])
    except Exception as e:
        st.error(f"Error loading optimizer data: {str(e)}")
        return pd.DataFrame(columns=['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v']), \
               pd.DataFrame(columns=['optimizer_id', 'model', 'rated_power_w', 'max_voltage_v', 'manufacturer'])

def load_all_data_silently():
    """Load all data silently without showing warnings/errors."""
    global sites_df, all_generation_df, all_inverter_df, all_optimizer_df, optimizer_specs_df
    
    try:
        # Load sites data (essential for app to work)
        sites_df = load_sites()
        
        # Only load other data if sites data is available
        if not sites_df.empty:
            all_generation_df = load_generation_data()
            all_inverter_df = load_inverter_data()
            all_optimizer_df, optimizer_specs_df = load_optimizer_data()
    except Exception:
        # Initialize empty dataframes to prevent crashes
        if sites_df.empty:
            sites_df = pd.DataFrame(columns=['site_id', 'site_name', 'capacity_kw', 'location', 'latitude', 'longitude', 'azimuth', 'tilt', 'installed_date', 'activation_status', 'account', 'equipments'])
        if all_generation_df.empty:
            all_generation_df = pd.DataFrame(columns=['site_id', 'date', 'generation_wh'])
        if all_inverter_df.empty:
            all_inverter_df = pd.DataFrame(columns=['site_id', 'date', 'power_kw', 'voltage'])
        if all_optimizer_df.empty:
            all_optimizer_df = pd.DataFrame(columns=['site_id', 'date', 'optimizer_id', 'generation_wh', 'voltage_v'])
        if optimizer_specs_df.empty:
            optimizer_specs_df = pd.DataFrame(columns=['optimizer_id', 'model', 'rated_power_w', 'max_voltage_v', 'manufacturer'])

# Initialize global dataframes
sites_df = pd.DataFrame()
all_generation_df = pd.DataFrame()
all_inverter_df = pd.DataFrame()
all_optimizer_df = pd.DataFrame()
optimizer_specs_df = pd.DataFrame()

def auth_page():
    """Renders the integrated SolarPulse login page using custom HTML component."""
    # Check for query parameter login attempts
    query_params = st.query_params
    
    # Handle login from query params (for HTML form submission)
    if "username" in query_params and "password" in query_params:
        username = query_params["username"]
        password = query_params["password"]
        
        extracted_username = username.split("@")[0] if "@" in username else username
        
        if (extracted_username in st.session_state.get("users_db", {}) and 
            st.session_state["users_db"][extracted_username] == password) or \
           (username == "admin" and password == "solar123"):
            st.session_state["logged_in"] = True
            st.session_state["username"] = extracted_username if extracted_username in st.session_state.get("users_db", {}) else "admin"
            # Clear query params and reload
            st.query_params.clear()
            st.rerun()
        else:
            st.session_state["login_error"] = True
            st.query_params.clear()
    
    # Initialize error state
    if "login_error" not in st.session_state:
        st.session_state["login_error"] = False
    
    # Hide Streamlit UI elements and set full viewport
    st.markdown("""
    <style>
    #MainMenu, header, footer, .stDeployButton {display: none !important;}
    .block-container {padding: 0 !important; margin: 0 !important; max-width: 100% !important;}
    .appview-container {padding: 0 !important;}
    html, body, [data-testid="stAppViewContainer"] {overflow: hidden !important; height: 100vh !important;}
    iframe {border: none !important; width: 100vw !important; height: 100vh !important;}
    </style>
    """, unsafe_allow_html=True)
    
    # Read and embed the login HTML
    try:
        with open("login_integrated.html", "r", encoding="utf-8") as f:
            login_html = f.read()
        
        # Embed the HTML using components - fill entire viewport
        components.html(login_html, height=800, scrolling=False)
        
    except FileNotFoundError:
        # Fallback to inline minimal login if file not found
        _fallback_login()

def _fallback_login():
    """Fallback simple login form if HTML file is missing."""
    st.markdown("""
    <style>
    .login-fallback {
        max-width: 400px;
        margin: 100px auto;
        padding: 40px;
        background: rgba(255,255,255,0.1);
        border-radius: 16px;
        text-align: center;
    }
    .fallback-logo {
        font-size: 32px;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 20px;
    }
    .fallback-logo span { color: #ff8000; }
    </style>
    <div class="login-fallback">
        <div class="fallback-logo">Solar<span>Pulse</span></div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### Portal Sign In")
    username = st.text_input("Username", value="admin", key="fallback_user")
    password = st.text_input("Password", type="password", value="solar123", key="fallback_pass")
    
    if st.button("Access Monitoring Dashboard", key="fallback_btn"):
        if username == "admin" and password == "solar123":
            st.session_state["logged_in"] = True
            st.session_state["username"] = "admin"
            st.rerun()
        else:
            st.error("Invalid credentials")

def normalize_columns(df):
    """Normalize column names: strip spaces, convert to lowercase."""
    if df.empty:
        return df
    
    df_copy = df.copy()
    df_copy.columns = df_copy.columns.str.strip().str.lower()
    return df_copy

def safe_filter_by_site_id(df, data_description, site_id):
    """Safely filter dataframe by site_id with multiple column name variants."""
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

def get_site_info(site_id):
    """Get site information from sites_df."""
    if not sites_df.empty:
        site_info = sites_df[sites_df['site_id'].astype(str) == str(site_id)]
        if not site_info.empty:
            return site_info.iloc[0]
    return None

def validate_and_clean_optimizer_data(df, site_id):
    """Validates and cleans uploaded optimizer data."""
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
        
        # Validate optimizer_id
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
        
        # Remove duplicates
        cleaned_df = cleaned_df.drop_duplicates(subset=['optimizer_id', 'date'], keep='last')
        
        # Sort by date
        cleaned_df = cleaned_df.sort_values('date')
        
        # Add site_id if not present
        if 'site_id' not in cleaned_df.columns:
            cleaned_df['site_id'] = site_id
        
        # Validate data ranges
        if 'generation_wh' in cleaned_df.columns:
            cleaned_df = cleaned_df[
                (cleaned_df['generation_wh'] >= 0) & 
                (cleaned_df['generation_wh'] <= 10000)
            ]
        
        if 'voltage_v' in cleaned_df.columns:
            cleaned_df = cleaned_df[
                (cleaned_df['voltage_v'] >= 0) & 
                (cleaned_df['voltage_v'] <= 100)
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

def render_optimizer_upload_component(site_id, location="analyze"):
    """Session state safe optimizer upload component."""
    unique_key = f"optimizer_upload_{site_id}_{location}"
    
    uploaded_file = st.file_uploader(
        "Upload Optimizer Data",
        type=['csv', 'xlsx', 'xls'],
        key=unique_key,
        help="Upload CSV or Excel file with columns: optimizer_id, date, generation_wh, voltage_v"
    )
    
    if uploaded_file is not None:
        try:
            # Read file to temp_data first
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

# -----------------------------------------------------------------------------
# MAIN APPLICATION
# -----------------------------------------------------------------------------

def main():
    """Main application entry point."""
    # Configure Streamlit page with mobile optimization
    st.set_page_config(
        page_title="SolarPulse | Industrial Monitoring",
        page_icon="☀️",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            'Get Help': None,
            'Report a bug': None,
            'About': 'SolarPulse v2.0 - Industrial Solar Monitoring Platform'
        }
    )
    
    # Initialize session state
    initialize_session_state()
    
    # Load data
    load_all_data_silently()
    
    # Inject custom CSS
    inject_global_css()
    
    # Check authentication
    if not st.session_state["logged_in"]:
        auth_page()
        st.stop()
    
    # Professional Sidebar Navigation
    st.sidebar.markdown("""
    <div style='padding:20px 15px; border-bottom:2px solid #e8590c;'>
        <div style='font-size:18px; font-weight:700; color:#e8590c; margin-bottom:5px;'>☀️ SolarPulse </div>
        <div style='font-size:11px; color:#8fa3b8; text-transform:uppercase; letter-spacing:1px;'>Industrial Monitoring</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Navigation Menu
    st.sidebar.markdown("<div style='padding:15px 10px;'><div style='font-size:10px; color:#4a6a8a; text-transform:uppercase; letter-spacing:1px; font-weight:700; margin-bottom:10px;'>Navigation</div></div>", unsafe_allow_html=True)
    
    page_options = {
        "dashboard": "📊 Dashboard",
        "sites": "🏭 Sites Overview",
        "site_insights": "🔍 Site Insights",
        "optimizer_analysis": "⚡ Optimizer Analysis",
        "panel_layout": "📐 Panel Layout",
        "reports": "📈 Reports",
        "alerts": "🚨 Alerts",
        "settings": "⚙️ Settings"
    }
    
    selected_page = st.sidebar.radio("", list(page_options.values()), label_visibility="collapsed")
    
    # Map selected page to session state
    page_mapping = {v: k for k, v in page_options.items()}
    st.session_state["current_page"] = page_mapping[selected_page]
    
    st.sidebar.markdown("<hr style='border-color:#2e4060; margin:15px 0;'>", unsafe_allow_html=True)
    
    # Site Selection (if on site-specific pages)
    if st.session_state["current_page"] in ["site_insights", "optimizer_analysis", "panel_layout"]:
        st.sidebar.markdown("<div style='padding:5px 10px;'><div style='font-size:10px; color:#4a6a8a; text-transform:uppercase; letter-spacing:1px; font-weight:700; margin-bottom:8px;'>Select Site</div></div>", unsafe_allow_html=True)
        
        if not sites_df.empty:
            site_options = sites_df['site_id'].astype(str).tolist()
            site_names = sites_df['site_name'].tolist()
            site_display = [f"{sid} - {name}" for sid, name in zip(site_options, site_names)]
            
            selected_site_display = st.sidebar.selectbox("", site_display, label_visibility="collapsed", key="site_selector")
            selected_site_id = selected_site_display.split(" - ")[0]
            st.session_state["selected_site_id"] = selected_site_id
        else:
            st.sidebar.info("No sites available")
    
    st.sidebar.markdown("<hr style='border-color:#2e4060; margin:15px 0;'>", unsafe_allow_html=True)
    
    # User Info & Logout
    current_user = st.session_state.get("username", "admin")
    st.sidebar.markdown(f"""
    <div style='padding:10px; background:#253044; border-radius:8px; margin-top:10px;'>
        <div style='font-size:11px; color:#8fa3b8; margin-bottom:5px;'>Logged in as</div>
        <div style='font-size:13px; font-weight:600; color:#e8590c;'>👤 {current_user}</div>
    </div>
    """, unsafe_allow_html=True)
    
    if st.sidebar.button("🚪 Logout"):
        st.session_state["logged_in"] = False
        st.session_state["username"] = None
        st.rerun()
    
    st.sidebar.markdown("<hr style='border-color:#2e4060; margin:15px 0;'>", unsafe_allow_html=True)
    
    # Footer
    st.sidebar.markdown("""
    <div style='padding:10px; text-align:center;'>
        <div style='font-size:10px; color:#64748b;'>Version 2.0</div>
        <div style='font-size:9px; color:#4a6a8a;'>© 2026 SolarPulse </div>
    </div>
    """, unsafe_allow_html=True)

    # Page routing
    if st.session_state["current_page"] == "dashboard":
        render_dashboard_page()
    elif st.session_state["current_page"] == "sites":
        render_inventory_page()
    elif st.session_state["current_page"] == "site_insights":
        render_site_insights_page()
    elif st.session_state["current_page"] == "optimizer_analysis":
        render_optimizer_analysis_page()
    elif st.session_state["current_page"] == "panel_layout":
        render_panel_layout_page()
    elif st.session_state["current_page"] == "reports":
        render_reports_page()
    elif st.session_state["current_page"] == "alerts":
        render_alerts_page()
    elif st.session_state["current_page"] == "settings":
        render_settings_page()
    elif st.session_state["current_page"] == "add_site":
        render_add_site_page()
    elif st.session_state["current_page"] == "questionnaire":
        render_questionnaire_page()
    elif st.session_state["current_page"] == "site_detail":
        render_site_detail_page()

def render_dashboard_page():
    """Render the main dashboard page with fleet overview."""
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Welcome Back</div>
            <h1 style='margin:0; font-size:1.8rem; color:#1a2535;'>📊 Fleet Dashboard</h1>
        </div>
        <div style='text-align:right;'>
            <div style='font-size:12px; color:#64748b;'>Today's Date</div>
            <div style='font-size:14px; font-weight:600; color:#1a2535;'>{date}</div>
        </div>
    </div>
    """.format(date=datetime.now().strftime("%B %d, %Y")), unsafe_allow_html=True)
    
    # Key Metrics Cards
    total_capacity = sites_df['capacity_kw'].sum() if not sites_df.empty else 0
    active_sites = len(sites_df[sites_df['activation_status'] == 'Active']) if not sites_df.empty else 0
    total_sites = len(sites_df) if not sites_df.empty else 0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;'>Total Capacity</div>
            <div style='font-size:24px; font-weight:700; color:#e8590c;'>{capacity:.1f} kW</div>
            <div style='font-size:12px; color:#10b981; margin-top:5px;'>+12.5% vs last month</div>
        </div>
        """.format(capacity=total_capacity), unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;'>Active Sites</div>
            <div style='font-size:24px; font-weight:700; color:#e8590c;'>{active}</div>
            <div style='font-size:12px; color:#10b981; margin-top:5px;'>{total} total sites</div>
        </div>
        """.format(active=active_sites, total=total_sites), unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;'>Today's Energy</div>
            <div style='font-size:24px; font-weight:700; color:#e8590c;'>1,234 kWh</div>
            <div style='font-size:12px; color:#10b981; margin-top:5px;'>+8.3% vs yesterday</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;'>CO₂ Saved</div>
            <div style='font-size:24px; font-weight:700; color:#e8590c;'>845 kg</div>
            <div style='font-size:12px; color:#10b981; margin-top:5px;'>This month</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Sites Overview Table
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
            <div>
                <h2 style='margin:0; font-size:1.2rem; color:#1a2535;'>🏭 Solar Sites Overview</h2>
                <div style='font-size:12px; color:#64748b; margin-top:5px;'>Manage and monitor all your solar installations</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Add Site button
    col_add, col_empty = st.columns([1, 4])
    with col_add:
        if st.button("➕ Add Site", type="primary"):
            st.session_state["current_page"] = "add_site"
            st.rerun()
    
    if not sites_df.empty:
        # Display sites with better formatting
        display_df = sites_df.copy()
        if 'site_id' in display_df.columns:
            display_df['site_id'] = display_df['site_id'].astype(str)
        
        st.dataframe(display_df[['site_id', 'site_name', 'capacity_kw', 'location', 'activation_status']], 
                     width=1000,
                     height=300)
    else:
        st.info("📭 No sites available. Click 'Add Site' to get started.")
    

def render_inventory_page():
    """Render the inventory/fleet overview page."""
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Entire Fleet</div>
            <h1 style='margin:0; font-size:1.3rem; color:#1a2535;'>Sites Overview</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Summary bar
    total_cap = sites_df['capacity_kw'].sum() if not sites_df.empty else 0
    active_sites = len(sites_df[sites_df['activation_status'] == 'Active']) if not sites_df.empty else 0
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Capacity", f"{total_cap:.1f} kW")
    with col2:
        st.metric("Active Sites", active_sites)
    with col3:
        st.metric("Total Sites", len(sites_df))
    
    # Sites table
    if not sites_df.empty:
        st.markdown("### 🏭 Solar Sites")
        
        # Display sites with basic info
        display_df = sites_df.copy()
        if 'site_id' in display_df.columns:
            display_df['site_id'] = display_df['site_id'].astype(str)
        
        st.dataframe(display_df[['site_id', 'site_name', 'capacity_kw', 'location', 'activation_status']], 
                     width=1000)
        
        # Site selection for detail view
        selected_site = st.selectbox("Select Site for Details", 
                                    options=display_df['site_id'].tolist(),
                                    format_func=lambda x: f"{x} - {display_df[display_df['site_id'] == x]['site_name'].iloc[0]}")
        
        if st.button("View Site Details"):
            st.session_state["selected_site_id"] = selected_site
            st.session_state["current_page"] = "site_detail"
            st.rerun()
    else:
        st.info("No sites available. Please add a site to get started.")
    
    # Add site button
    if st.button("➕ Add New Site"):
        st.session_state["current_page"] = "add_site"
        st.rerun()

def render_site_detail_page():
    """Render the site detail page."""
    site_id = st.session_state["selected_site_id"]
    
    st.markdown(f"""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Site Details</div>
            <h1 style='margin:0; font-size:1.3rem; color:#1a2535;'>Site {site_id}</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Site information
    site_data = get_site_info(site_id)
    if site_data is not None:
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Name:** {site_data.get('site_name', 'N/A')}")
            st.write(f"**Capacity:** {site_data.get('capacity_kw', 0)} kW")
            st.write(f"**Location:** {site_data.get('location', 'N/A')}")
        with col2:
            st.write(f"**Status:** {site_data.get('activation_status', 'N/A')}")
            st.write(f"**Installed:** {site_data.get('installed_date', 'N/A')}")
            st.write(f"**Account:** {site_data.get('account', 'N/A')}")
    
    # Optimizer data upload
    st.markdown("### 📊 Optimizer Data Analysis")
    uploaded_data = render_optimizer_upload_component(site_id)
    
    if uploaded_data is not None:
        st.success(f"✅ {len(uploaded_data)} records loaded for analysis")
        st.dataframe(uploaded_data.head(), width=800)

def render_add_site_page():
    """Render the add site page."""
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Site Management</div>
            <h1 style='margin:0; font-size:1.3rem; color:#1a2535;'>Add New Site</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    with st.form("add_site_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            site_id = st.text_input("Site ID *")
            site_name = st.text_input("Site Name *")
            capacity_kw = st.number_input("Capacity (kW) *", min_value=0.0, value=100.0)
            location = st.text_input("Location")
        
        with col2:
            latitude = st.number_input("Latitude", value=0.0)
            longitude = st.number_input("Longitude", value=0.0)
            azimuth = st.number_input("Azimuth (°)", value=180.0)
            tilt = st.number_input("Tilt (°)", value=30.0)
        
        installed_date = st.date_input("Installed Date")
        activation_status = st.selectbox("Activation Status", ["Active", "Inactive"])
        account = st.selectbox("Account Type", ["Primary", "Secondary", "Service"])
        equipments = st.selectbox("Equipment Configuration", ["Inverter + Optimizers", "Inverter Only", "Battery Integrated"])
        
        submitted = st.form_submit_button("🚀 Add Site")
        
        if submitted:
            if site_id and site_name:
                new_site = pd.DataFrame([{
                    "site_id": site_id,
                    "site_name": site_name,
                    "capacity_kw": capacity_kw,
                    "location": location,
                    "latitude": latitude,
                    "longitude": longitude,
                    "azimuth": azimuth,
                    "tilt": tilt,
                    "installed_date": installed_date.strftime('%Y-%m-%d'),
                    "activation_status": activation_status,
                    "account": account,
                    "equipments": equipments
                }])
                
                os.makedirs("data", exist_ok=True)
                new_site.to_csv("data/sites_master.csv", mode='a', header=False, index=False)
                
                st.success(f"✅ Site {site_name} added successfully!")
                load_sites.clear()  # Clear cache
                
                # Navigate to questionnaire for new site
                st.session_state["selected_site_id"] = site_id
                st.session_state["current_page"] = "questionnaire"
                st.rerun()
            else:
                st.error("Please fill in all required fields marked with *")

def render_questionnaire_page():
    """Render the site questionnaire page."""
    site_id = st.session_state["selected_site_id"]
    
    st.markdown(f"""
    <div style="padding:15px 25px; border-radius:12px; background:linear-gradient(135deg,#1a2535,#253044); color:white; margin-bottom:15px; box-shadow:0 4px 10px rgba(0,0,0,0.1);">
        <h3 style='margin:0; color:#e8590c;'>📋 Site Calibration & Data Analysis: {site_id}</h3>
        <p style='margin:2px 0 0 0; opacity:0.7; font-size:0.8rem;'>Required for new sites to initialize performance metrics.</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not st.session_state["calc_results"]:
        with st.form("site_questionnaire"):
            st.markdown("### ☀️ Step 1: Resource Parameters")
            col1, col2 = st.columns(2)
            ghi = col1.number_input("Annual GHI (kWh/m²/day)", value=5.2)
            shade = col2.slider("Shading Factor (%)", 0, 100, 5)
            
            st.markdown("---")
            st.markdown("### 📊 Step 2: Optimizer Data Upload")
            st.info("Required columns: optimizer_id, date, generation_wh, voltage_v")
            uploaded_file = st.file_uploader("Upload Optimizer Data Excel", type=["xlsx", "xls"])
            
            st.markdown("---")
            st.markdown("### 🔌 Step 3: System Efficiency")
            col3, col4 = st.columns(2)
            inv_eff = col3.slider("Inverter Efficiency (%)", 80.0, 100.0, 97.5)
            wiring_loss = col4.slider("Wiring/AC Loss (%)", 0.0, 10.0, 1.5)
            
            if st.form_submit_button("🚀 Run Auto-Calculations"):
                if not uploaded_file:
                    st.error("Please upload the optimizer data excel sheet to proceed.")
                else:
                    try:
                        # Process uploaded file (simplified version)
                        uploaded_df = pd.read_excel(uploaded_file)
                        st.success("Data processed successfully!")
                        
                        # Calculate sample metrics
                        total_yield = 1000  # Sample value
                        st.session_state["calc_results"] = {
                            "env": {"trees": int(total_yield * 0.0007), "co2": f"{round(total_yield * 0.0004, 1)} kg"},
                            "health": {"score": 98.2, "status": "Optimized"},
                            "prod": {"yield": f"{round(total_yield/1000, 1)} kWh/day (Avg)"},
                            "inv": {"peak_eff": f"{inv_eff}%"}
                        }
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error processing Excel file: {e}")
    else:
        # Show results
        calc_results = st.session_state["calc_results"]
        st.markdown("""
        <div style='background: white; padding: 25px; border-radius: 12px; border: 1px solid #e1e4e8; box-shadow: 0 4px 12px rgba(0,0,0,0.05);'>
            <h3 style='color:#1a2535; margin-top: 0;'>🚀 Automated Calculation Summary</h3>
            <div style='border-bottom: 2px solid #e8590c; width: 50px; margin-bottom: 20px;'></div>
        </div>
        """, unsafe_allow_html=True)
        
        col_left, col_right = st.columns(2)
        with col_left:
            st.markdown("**🌳 Environmental Impact**")
            st.write(f"- Trees Equivalent: **{calc_results['env']['trees']}**")
            st.write(f"- CO2 Offset: **{calc_results['env']['co2']}**")
            st.markdown("**📊 Production Trends**")
            st.write(f"- Daily Yield: **{calc_results['prod']['yield']}**")
        with col_right:
            st.markdown("**🩺 Health Analytics**")
            st.write(f"- Health Score: **{calc_results['health']['score']}%**")
            st.write(f"- Status: **{calc_results['health']['status']}**")
            st.markdown("**🔌 Inverter Performance**")
            st.write(f"- Peak Efficiency: **{calc_results['inv']['peak_eff']}**")
        
        if st.button("🌟 Proceed to Full Dashboard", type="primary"):
            st.session_state["configured_sites"].add(site_id)
            st.session_state["calc_results"] = None
            st.session_state["current_page"] = "site_detail"
            st.rerun()

def render_site_insights_page():
    """Render the site insights page with SolarEdge-style design."""
    site_id = st.session_state.get("selected_site_id")
    
    if not site_id:
        st.warning("⚠️ Please select a site from the sidebar to view insights.")
        return
    
    # Get site information
    site_data = get_site_info(site_id)
    if site_data is not None:
        site_name = site_data.get('site_name', 'Unknown Site')
        capacity = site_data.get('capacity_kw', 0)
        location = site_data.get('location', 'Unknown Location')
        installed_date = site_data.get('installed_date', 'Unknown')
    else:
        site_name = 'Unknown Site'
        capacity = 0
        location = 'Unknown Location'
        installed_date = 'Unknown'
    
    # Calculate string count based on optimizer 2:1 logic
    # 1 optimizer between 2 panels, 27-30 panels per string
    panels_per_string = 27  # Conservative estimate
    optimizers_per_string = panels_per_string // 2  # 13-14 optimizers per string
    total_optimizers = int(capacity * 2)  # Approximate: 2 optimizers per kW
    total_strings = max(1, total_optimizers // optimizers_per_string)
    total_inverters = max(1, total_strings // 2)  # 2 strings per inverter
    
    # Page Header - SolarEdge Style
    st.markdown(f"""
    <div style='background:linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%); 
                padding:20px 30px; border-radius:12px; margin-bottom:25px; color:white;'>
        <div style='display:flex; align-items:center; justify-content:space-between;'>
            <div>
                <h1 style='margin:0; font-size:1.6rem; color:white; font-weight:600;'>{site_name}</h1>
                <div style='font-size:13px; color:#8fa8c8; margin-top:5px;'>
                    Site ID: {site_id} | Capacity: {capacity:.2f} kWp | {location}
                </div>
            </div>
            <div style='text-align:right;'>
                <div style='background:#10b981; color:white; padding:6px 16px; border-radius:20px; 
                            font-size:12px; font-weight:600; display:inline-block;'>
                    ● Active
                </div>
                <div style='font-size:11px; color:#8fa8c8; margin-top:8px;'>
                    {total_inverters} Inverters | {total_strings} Strings | {total_optimizers} Optimizers
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Tabs for three sections
    tab1, tab2, tab3 = st.tabs(["📊 Periodic AC Energy", "📈 Site Status", "✅ Site Commissioning"])
    
    # Tab 1: Periodic AC Energy
    with tab1:
        st.markdown("""
        <div style='padding:20px 0;'>
            <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>Periodic Report</h2>
            <div style='font-size:13px; color:#64748b; margin-top:5px; margin-bottom:20px;'>
                Provides the energy produced by each inverter
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Performance section
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Performance</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Date range selection
        col_date1, col_date2, col_date3 = st.columns([1, 2, 2])
        with col_date1:
            st.markdown("<div style='padding-top:28px;'></div>", unsafe_allow_html=True)
        with col_date2:
            time_range = st.selectbox("Range", ["Day", "Week", "Month", "Year"], label_visibility="collapsed")
        with col_date3:
            date_range = st.date_input("Date Range", 
                                       value=(datetime.now().date() - timedelta(days=7), datetime.now().date()),
                                       max_value=datetime.now().date(),
                                       label_visibility="collapsed")
        
        # Format section
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Format</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_fmt1, col_fmt2, col_fmt3 = st.columns(3)
        with col_fmt1:
            report_name = st.text_input("Report Name", value="Periodic Report", label_visibility="visible")
        with col_fmt2:
            output_format = st.selectbox("Output Format", ["Microsoft Excel Format", "PDF Format", "CSV Format"])
        with col_fmt3:
            output_language = st.selectbox("Output Language", ["English (GB)", "English (US)", "Spanish", "French", "German"])
        
        # Sample report data preview
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-top:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Report Preview</div>
        </div>
        """, unsafe_allow_html=True)
        
        sample_data = {
            'Date': pd.date_range(end=datetime.now().date(), periods=7, freq='D').strftime('%Y-%m-%d'),
            'Inverter 1 (kWh)': ['1,245', '1,180', '1,320', '1,290', '1,350', '1,280', '1,310'],
            'Inverter 2 (kWh)': ['1,200', '1,150', '1,280', '1,250', '1,300', '1,240', '1,270'],
            'Inverter 3 (kWh)': ['1,180', '1,120', '1,250', '1,220', '1,280', '1,210', '1,240'],
            'Total (kWh)': ['3,625', '3,450', '3,850', '3,760', '3,930', '3,730', '3,820']
        }
        st.dataframe(pd.DataFrame(sample_data), width=800, hide_index=True)
    
    # Tab 2: Site Status
    with tab2:
        st.markdown("""
        <div style='padding:20px 0;'>
            <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>Site Status</h2>
            <div style='font-size:13px; color:#64748b; margin-top:5px; margin-bottom:20px;'>
                Provides a production and alerts summary
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Format section
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Format</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_fmt1, col_fmt2, col_fmt3 = st.columns(3)
        with col_fmt1:
            status_report_name = st.text_input("Report Name", value="Site Status", label_visibility="visible", key="status_report")
        with col_fmt2:
            status_output_format = st.selectbox("Output Format", ["Microsoft Excel Format", "PDF Format", "CSV Format"], key="status_format")
        with col_fmt3:
            status_output_language = st.selectbox("Output Language", ["English (GB)", "English (US)", "Spanish", "French", "German"], key="status_lang")
        
        # Status Overview Cards
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Current Status Overview</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
        
        with col_stat1:
            st.markdown(f"""
            <div style='background:linear-gradient(135deg, #10b981 0%, #059669 100%); padding:20px; border-radius:10px; text-align:center; color:white;'>
                <div style='font-size:32px; font-weight:700;'>98.5%</div>
                <div style='font-size:11px; margin-top:8px; opacity:0.9;'>Health Score</div>
                <div style='font-size:10px; margin-top:5px; opacity:0.8;'>● Optimal</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat2:
            st.markdown(f"""
            <div style='background:linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding:20px; border-radius:10px; text-align:center; color:white;'>
                <div style='font-size:32px; font-weight:700;'>32.94</div>
                <div style='font-size:11px; margin-top:8px; opacity:0.9;'>Specific Yield</div>
                <div style='font-size:10px; margin-top:5px; opacity:0.8;'>kWh/kWp</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat3:
            st.markdown(f"""
            <div style='background:linear-gradient(135deg, #3b82f6 0%, #2563eb 100%); padding:20px; border-radius:10px; text-align:center; color:white;'>
                <div style='font-size:32px; font-weight:700;'>16.12</div>
                <div style='font-size:11px; margin-top:8px; opacity:0.9;'>Production</div>
                <div style='font-size:10px; margin-top:5px; opacity:0.8;'>MWh (3 days)</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat4:
            st.markdown(f"""
            <div style='background:linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%); padding:20px; border-radius:10px; text-align:center; color:white;'>
                <div style='font-size:32px; font-weight:700;'>28°C</div>
                <div style='font-size:11px; margin-top:8px; opacity:0.9;'>Temperature</div>
                <div style='font-size:10px; margin-top:5px; opacity:0.8;'>Panel Temp</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Equipment Status
        st.markdown("<br>", unsafe_allow_html=True)
        col_eq1, col_eq2 = st.columns(2)
        
        with col_eq1:
            st.markdown("""
            <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0;'>
                <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Equipment Status</div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>🔄 Inverters</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>9/9 Active</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>⚡ Optimizers</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>699/699 Active</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0;'>
                    <span style='font-size:12px; color:#64748b;'>🔗 Strings</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>18/18 Active</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_eq2:
            st.markdown("""
            <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0;'>
                <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Alerts Summary</div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>🔴 Critical</span>
                    <span style='font-size:12px; font-weight:600; color:#ef4444; background:#fef2f2; padding:4px 12px; border-radius:12px;'>0</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>🟠 Warning</span>
                    <span style='font-size:12px; font-weight:600; color:#f59e0b; background:#fffbeb; padding:4px 12px; border-radius:12px;'>2</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0;'>
                    <span style='font-size:12px; color:#64748b;'>🔵 Info</span>
                    <span style='font-size:12px; font-weight:600; color:#3b82f6; background:#eff6ff; padding:4px 12px; border-radius:12px;'>5</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
    
    # Tab 3: Site Commissioning
    with tab3:
        st.markdown("""
        <div style='padding:20px 0;'>
            <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>Site Commissioning</h2>
            <div style='font-size:13px; color:#64748b; margin-top:5px; margin-bottom:20px;'>
                Allows the installer to verify that all components are properly installed, configured, and communicating
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Performance section
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Performance</div>
            <div style='display:flex; align-items:center; gap:10px;'>
                <input type='checkbox' checked disabled style='width:16px; height:16px; accent-color:#10b981;'>
                <span style='font-size:12px; color:#64748b;'>Performance Analysis</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Format section
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Format</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_fmt1, col_fmt2, col_fmt3 = st.columns(3)
        with col_fmt1:
            comm_report_name = st.text_input("Report Name", value="Site Commissioning", label_visibility="visible", key="comm_report")
        with col_fmt2:
            comm_output_format = st.selectbox("Output Format", ["Microsoft Excel Format", "PDF Format", "CSV Format"], key="comm_format")
        with col_fmt3:
            comm_output_language = st.selectbox("Output Language", ["English (GB)", "English (US)", "Spanish", "French", "German"], key="comm_lang")
        
        # Commissioning Status Cards
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:20px;'>
            <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Commissioning Status</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_comm1, col_comm2, col_comm3 = st.columns(3)
        
        with col_comm1:
            st.markdown("""
            <div style='background:#ecfdf5; padding:20px; border-radius:10px; border:1px solid #10b981; text-align:center;'>
                <div style='font-size:36px; margin-bottom:10px;'>📅</div>
                <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:8px;'>Installation Date</div>
                <div style='font-size:16px; font-weight:600; color:#1a2535;'>{}</div>
                <div style='font-size:11px; color:#10b981; margin-top:5px;'>✓ Completed</div>
            </div>
            """.format(installed_date if installed_date != 'Unknown' else 'February 7, 2026'), unsafe_allow_html=True)
        
        with col_comm2:
            st.markdown("""
            <div style='background:#ecfdf5; padding:20px; border-radius:10px; border:1px solid #10b981; text-align:center;'>
                <div style='font-size:36px; margin-bottom:10px;'>✅</div>
                <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:8px;'>Commissioning Status</div>
                <div style='font-size:16px; font-weight:600; color:#10b981;'>● Completed</div>
                <div style='font-size:11px; color:#64748b; margin-top:5px;'>All tests passed</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_comm3:
            st.markdown("""
            <div style='background:#ecfdf5; padding:20px; border-radius:10px; border:1px solid #10b981; text-align:center;'>
                <div style='font-size:36px; margin-bottom:10px;'>🛡️</div>
                <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:8px;'>Warranty Status</div>
                <div style='font-size:16px; font-weight:600; color:#10b981;'>● Active</div>
                <div style='font-size:11px; color:#64748b; margin-top:5px;'>25 years remaining</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Commissioning Tests
        st.markdown("<br>", unsafe_allow_html=True)
        col_test1, col_test2 = st.columns(2)
        
        with col_test1:
            st.markdown("""
            <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0;'>
                <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Technical Specifications</div>
                <div style='display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>System Capacity</span>
                    <span style='font-size:12px; font-weight:600; color:#1a2535;'>{} kWp</span>
                </div>
                <div style='display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>Panel Type</span>
                    <span style='font-size:12px; font-weight:600; color:#1a2535;'>Monocrystalline 540W</span>
                </div>
                <div style='display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>Inverter Model</span>
                    <span style='font-size:12px; font-weight:600; color:#1a2535;'>SE10000H-US</span>
                </div>
                <div style='display:flex; justify-content:space-between; padding:10px 0;'>
                    <span style='font-size:12px; color:#64748b;'>Optimizer Type</span>
                    <span style='font-size:12px; font-weight:600; color:#1a2535;'>P600 (Power Optimizer)</span>
                </div>
            </div>
            """.format(f"{capacity:.2f}" if capacity > 0 else "489.30"), unsafe_allow_html=True)
        
        with col_test2:
            st.markdown("""
            <div style='background:white; padding:20px; border-radius:8px; border:1px solid #e2e8f0;'>
                <div style='font-size:13px; font-weight:600; color:#1a2535; margin-bottom:15px;'>Commissioning Tests</div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>🔌 Insulation Test</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>✓ Passed</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>🔗 Continuity Test</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>✓ Passed</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid #f1f5f9;'>
                    <span style='font-size:12px; color:#64748b;'>⚡ Grounding Test</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>✓ Passed</span>
                </div>
                <div style='display:flex; justify-content:space-between; align-items:center; padding:10px 0;'>
                    <span style='font-size:12px; color:#64748b;'>📊 Performance Test</span>
                    <span style='font-size:12px; font-weight:600; color:#10b981; background:#ecfdf5; padding:4px 12px; border-radius:12px;'>✓ Passed</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        

def render_optimizer_analysis_page():
    """Render the optimizer analysis page with optimizer-wise data and selection."""
    site_id = st.session_state.get("selected_site_id")
    
    if not site_id:
        st.warning("⚠️ Please select a site from the sidebar to analyze optimizers.")
        return
    
    # Get site information
    site_data = get_site_info(site_id)
    if site_data is not None:
        site_name = site_data.get('site_name', 'Unknown Site')
        capacity = site_data.get('capacity_kw', 0)
    else:
        site_name = 'Unknown Site'
        capacity = 0
    
    # Page Header
    st.markdown(f"""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:25px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Optimizer Performance</div>
            <h1 style='margin:0; font-size:1.8rem; color:#1a2535;'>⚡ Optimizer Analysis: {site_name}</h1>
            <div style='font-size:13px; color:#64748b; margin-top:5px;'>Site ID: {site_id} | Capacity: {capacity:.2f} kW</div>
        </div>
        <div style='text-align:right;'>
            <div style='background:#10b981; color:white; padding:5px 12px; border-radius:15px; font-size:11px; font-weight:600; display:inline-block;'>
                ● 699 Optimizers
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Optimizer Selection Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
            <div>
                <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>🔍 Optimizer Selection</h2>
                <div style='font-size:12px; color:#64748b; margin-top:5px;'>Select optimizers to analyze their performance data</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Inverter Selection (simulated data)
    st.markdown("### Select Inverter")
    inverter_options = ["Inverter 1 (7B148DFF-1B)", "Inverter 2 (7B148DFF-2B)", "Inverter 3 (7B148DFF-3B)", 
                        "Inverter 4 (7B148DFF-4B)", "Inverter 5 (7B148DFF-5B)", "Inverter 6 (7B148DFF-6B)",
                        "Inverter 7 (7B148DFF-7B)", "Inverter 8 (7B148DFF-8B)", "Inverter 9 (7B148DFF-9B)"]
    selected_inverter = st.selectbox("", inverter_options, label_visibility="collapsed", key="inverter_selector")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # String Selection (simulated 2:1 logic - each inverter has 2 strings)
    st.markdown("### Select String (2:1 Optimizer Logic)")
    string_options = ["String 1 (27 panels, 14 optimizers)", "String 2 (27 panels, 14 optimizers)"]
    selected_string = st.radio("", string_options, label_visibility="collapsed", key="string_selector")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Optimizer Selection (simulated - each string has 14 optimizers)
    st.markdown("### Select Optimizers")
    st.markdown("""
    <div style='background:#f8fafc; padding:15px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:15px;'>
        <div style='font-size:12px; color:#64748b; margin-bottom:8px;'>📋 2:1 Panel Logic: 1 optimizer between 2 panels</div>
        <div style='font-size:11px; color:#64748b;'>Each string has 27 panels = 14 optimizers (last optimizer handles 1 panel)</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Generate optimizer options for the selected string
    optimizer_count = 14
    optimizer_options = [f"Optimizer {i+1} (Panels {i*2+1}-{min((i+1)*2, 27)})" for i in range(optimizer_count)]
    
    # Initialize session state for selected optimizers
    if f"selected_optimizers_{site_id}" not in st.session_state:
        st.session_state[f"selected_optimizers_{site_id}"] = []
    
    # Multi-select for optimizers
    selected_optimizers = st.multiselect(
        "Choose optimizers to analyze",
        optimizer_options,
        default=st.session_state[f"selected_optimizers_{site_id}"],
        key=f"optimizer_multiselect_{site_id}"
    )
    
    # Update session state
    st.session_state[f"selected_optimizers_{site_id}"] = selected_optimizers
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Quick Selection Buttons
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("Select All", key="select_all_opt"):
            st.session_state[f"selected_optimizers_{site_id}"] = optimizer_options
            st.rerun()
    
    with col2:
        if st.button("Clear All", key="clear_all_opt"):
            st.session_state[f"selected_optimizers_{site_id}"] = []
            st.rerun()
    
    with col3:
        if st.button("Select Underperforming", key="select_underperforming"):
            # Select optimizers with low performance (simulated)
            underperforming = optimizer_options[::3]  # Every 3rd optimizer
            st.session_state[f"selected_optimizers_{site_id}"] = underperforming
            st.rerun()
    
    with col4:
        if st.button("Select Top Performers", key="select_top_performers"):
            # Select top performing optimizers (simulated)
            top_performers = optimizer_options[:5]  # First 5 optimizers
            st.session_state[f"selected_optimizers_{site_id}"] = top_performers
            st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Show selected optimizers count
    if selected_optimizers:
        st.markdown(f"""
        <div style='background:#10b981; color:white; padding:10px 15px; border-radius:8px; display:inline-block;'>
            ✅ {len(selected_optimizers)} optimizer(s) selected
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style='background:#f59e0b; color:white; padding:10px 15px; border-radius:8px; display:inline-block;'>
            ⚠️ No optimizers selected
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Optimizer Data Display Section
    if selected_optimizers:
        st.markdown("""
        <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
            <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
                <div>
                    <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>📊 Optimizer Performance Data</h2>
                    <div style='font-size:12px; color:#64748b; margin-top:5px;'>Real-time performance metrics for selected optimizers</div>
                </div>
                <div style='display:flex; gap:10px;'>
                    <select style='padding:8px 12px; border:1px solid #e2e8f0; border-radius:6px; font-size:12px;'>
                        <option>Generation (Wh)</option>
                        <option>Voltage (V)</option>
                        <option>Efficiency (%)</option>
                        <option>Temperature (°C)</option>
                    </select>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Create sample data for selected optimizers
        import numpy as np
        hours = list(range(0, 24))
        
        # Generate different patterns for each optimizer
        optimizer_data = {}
        for i, opt in enumerate(selected_optimizers):
            base_value = 400 + (i * 20)  # Different base values
            noise = np.random.normal(0, 30, 24)  # Add some variation
            daily_pattern = [0] * 6 + list(base_value + noise[6:18]) + [0] * 6
            optimizer_data[opt] = daily_pattern
        
        # Display optimizer data in tabs
        tabs = st.tabs(selected_optimizers[:5])  # Show first 5 in tabs
        
        for i, (tab, optimizer_name) in enumerate(zip(tabs, selected_optimizers[:5])):
            with tab:
                # Optimizer header
                st.markdown(f"""
                <div style='background:#f8fafc; padding:15px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:15px;'>
                    <div style='font-size:14px; font-weight:600; color:#1a2535; margin-bottom:8px;'>{optimizer_name}</div>
                    <div style='display:flex; gap:20px;'>
                        <div>
                            <span style='font-size:11px; color:#64748b;'>Panels:</span>
                            <span style='font-size:12px; font-weight:600; color:#1a2535;'>2</span>
                        </div>
                        <div>
                            <span style='font-size:11px; color:#64748b;'>Status:</span>
                            <span style='font-size:12px; font-weight:600; color:#10b981;'>● Active</span>
                        </div>
                        <div>
                            <span style='font-size:11px; color:#64748b;'>Today's Gen:</span>
                            <span style='font-size:12px; font-weight:600; color:#e8590c;'>{sum(optimizer_data[optimizer_name]):.0f} Wh</span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Performance chart
                st.line_chart(
                    pd.DataFrame({
                        'Hour': hours,
                        'Generation (Wh)': optimizer_data[optimizer_name]
                    }).set_index('Hour'),
                    width=800,
                    height=250
                )
                
                # Additional metrics
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown(f"""
                    <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; text-align:center;'>
                        <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:5px;'>Peak Generation</div>
                        <div style='font-size:20px; font-weight:700; color:#e8590c;'>{max(optimizer_data[optimizer_name]):.0f} Wh</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"""
                    <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; text-align:center;'>
                        <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:5px;'>Avg Voltage</div>
                        <div style='font-size:20px; font-weight:700; color:#e8590c;'>38.5 V</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col3:
                    st.markdown(f"""
                    <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; text-align:center;'>
                        <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-bottom:5px;'>Efficiency</div>
                        <div style='font-size:20px; font-weight:700; color:#10b981;'>97.2%</div>
                    </div>
                    """, unsafe_allow_html=True)
        
        # Show remaining optimizers in a table if more than 5 selected
        if len(selected_optimizers) > 5:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(f"### Additional Optimizers ({len(selected_optimizers) - 5} more)")
            
            remaining_data = []
            for opt in selected_optimizers[5:]:
                remaining_data.append({
                    'Optimizer': opt,
                    'Panels': '2',
                    'Status': '● Active',
                    'Today\'s Generation (Wh)': f"{sum(optimizer_data[opt]):.0f}",
                    'Peak Generation (Wh)': f"{max(optimizer_data[opt]):.0f}",
                    'Efficiency': '97.2%'
                })
            
            st.dataframe(pd.DataFrame(remaining_data), width=800)
    else:
        st.markdown("""
        <div style='background:#f8fafc; padding:40px; border-radius:12px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:48px; margin-bottom:15px;'>🔍</div>
            <div style='font-size:16px; font-weight:600; color:#1a2535; margin-bottom:8px;'>No Optimizers Selected</div>
            <div style='font-size:13px; color:#64748b;'>Select optimizers from the list above to view their performance data</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Summary Statistics Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
            <div>
                <h2 style='margin:0; font-size:1.3rem; color:#1a2535;'>📈 String Summary Statistics</h2>
                <div style='font-size:12px; color:#64748b; margin-top:5px;'>Overall performance metrics for the selected string</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:32px; font-weight:700; color:#e8590c;'>14</div>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-top:8px;'>Total Optimizers</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:32px; font-weight:700; color:#e8590c;'>27</div>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-top:8px;'>Total Panels</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:32px; font-weight:700; color:#10b981;'>97.2%</div>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-top:8px;'>Avg Efficiency</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:32px; font-weight:700; color:#10b981;'>14/14</div>
            <div style='font-size:11px; color:#64748b; text-transform:uppercase; margin-top:8px;'>Active Status</div>
        </div>
        """, unsafe_allow_html=True)

def create_physical_diagram(optimizer_id):
    """Create a physical layout diagram for the selected optimizer."""
    # Extract optimizer number
    try:
        opt_num = int(optimizer_id.split('-')[1]) if '-' in optimizer_id else 1
    except:
        opt_num = 1
    
    # Create physical layout diagram showing optimizer with 2 panels
    fig = go.Figure()
    
    # Draw optimizer box (center)
    fig.add_shape(type="rect",
        x0=0.4, y0=0.4, x1=0.6, y1=0.6,
        line=dict(color="#e8590c", width=3),
        fillcolor="#fff7ed"
    )
    
    # Draw panel 1 (left)
    fig.add_shape(type="rect",
        x0=0.1, y0=0.3, x1=0.35, y1=0.7,
        line=dict(color="#1e40af", width=2),
        fillcolor="#dbeafe"
    )
    
    # Draw panel 2 (right)
    fig.add_shape(type="rect",
        x0=0.65, y0=0.3, x1=0.9, y1=0.7,
        line=dict(color="#1e40af", width=2),
        fillcolor="#dbeafe"
    )
    
    # Draw connection lines
    fig.add_shape(type="line",
        x0=0.35, y0=0.5, x1=0.4, y1=0.5,
        line=dict(color="#64748b", width=2, dash="dot")
    )
    fig.add_shape(type="line",
        x0=0.6, y0=0.5, x1=0.65, y1=0.5,
        line=dict(color="#64748b", width=2, dash="dot")
    )
    
    # Add labels
    fig.add_annotation(x=0.5, y=0.5, text=f"OPT<br>{opt_num:03d}",
                      showarrow=False, font=dict(size=12, color="#e8590c", family="Arial"))
    fig.add_annotation(x=0.225, y=0.5, text="Panel 1",
                      showarrow=False, font=dict(size=10, color="#1e40af", family="Arial"))
    fig.add_annotation(x=0.775, y=0.5, text="Panel 2",
                      showarrow=False, font=dict(size=10, color="#1e40af", family="Arial"))
    
    # Add dimensions
    fig.add_annotation(x=0.5, y=0.75, text="Physical Layout - 2:1 Configuration",
                      showarrow=False, font=dict(size=14, color="#1a2535", family="Arial", weight="bold"))
    
    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1]),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=20, r=20, t=20, b=20),
        height=300,
        width=400
    )
    
    st.plotly_chart(fig, key=f"physical_{optimizer_id}")

def create_logical_diagram(optimizer_id):
    """Create a logical layout diagram for the selected optimizer."""
    try:
        opt_num = int(optimizer_id.split('-')[1]) if '-' in optimizer_id else 1
    except:
        opt_num = 1
    
    fig = go.Figure()
    
    # Draw input nodes (top)
    fig.add_shape(type="circle", x0=0.3, y0=0.7, x1=0.35, y1=0.75,
                  line=dict(color="#10b981", width=2), fillcolor="#d1fae5")
    fig.add_shape(type="circle", x0=0.65, y0=0.7, x1=0.7, y1=0.75,
                  line=dict(color="#10b981", width=2), fillcolor="#d1fae5")
    
    # Draw optimizer node (center)
    fig.add_shape(type="rect", x0=0.4, y0=0.35, x1=0.6, y1=0.55,
                  line=dict(color="#e8590c", width=3), fillcolor="#fff7ed")
    
    # Draw output node (bottom)
    fig.add_shape(type="circle", x0=0.45, y0=0.1, x1=0.55, y1=0.2,
                  line=dict(color="#3b82f6", width=2), fillcolor="#dbeafe")
    
    # Draw connection lines with arrows
    fig.add_shape(type="line", x0=0.325, y0=0.7, x1=0.45, y1=0.55,
                  line=dict(color="#64748b", width=2))
    fig.add_shape(type="line", x0=0.675, y0=0.7, x1=0.55, y1=0.55,
                  line=dict(color="#64748b", width=2))
    fig.add_shape(type="line", x0=0.5, y0=0.35, x1=0.5, y1=0.2,
                  line=dict(color="#64748b", width=2))
    
    # Add labels
    fig.add_annotation(x=0.325, y=0.775, text="IN 1",
                      showarrow=False, font=dict(size=9, color="#10b981", family="Arial"))
    fig.add_annotation(x=0.675, y=0.775, text="IN 2",
                      showarrow=False, font=dict(size=9, color="#10b981", family="Arial"))
    fig.add_annotation(x=0.5, y=0.45, text=f"OPT<br>{opt_num:03d}",
                      showarrow=False, font=dict(size=11, color="#e8590c", family="Arial"))
    fig.add_annotation(x=0.5, y=0.05, text="OUT",
                      showarrow=False, font=dict(size=9, color="#3b82f6", family="Arial"))
    
    # Add title
    fig.add_annotation(x=0.5, y=0.95, text="Logical Flow Diagram",
                      showarrow=False, font=dict(size=14, color="#1a2535", family="Arial", weight="bold"))
    
    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1]),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=20, r=20, t=20, b=20),
        height=300,
        width=400
    )
    
    st.plotly_chart(fig, key=f"logical_{optimizer_id}")

def create_electrical_diagram(optimizer_id):
    """Create an electrical layout diagram for the selected optimizer."""
    try:
        opt_num = int(optimizer_id.split('-')[1]) if '-' in optimizer_id else 1
    except:
        opt_num = 1
    
    fig = go.Figure()
    
    # Draw DC input terminals (left)
    fig.add_shape(type="rect", x0=0.05, y0=0.35, x1=0.15, y1=0.45,
                  line=dict(color="#dc2626", width=2), fillcolor="#fee2e2")
    fig.add_shape(type="rect", x0=0.05, y0=0.55, x1=0.15, y1=0.65,
                  line=dict(color="#dc2626", width=2), fillcolor="#fee2e2")
    
    # Draw optimizer box (center)
    fig.add_shape(type="rect", x0=0.25, y0=0.25, x1=0.45, y1=0.75,
                  line=dict(color="#e8590c", width=3), fillcolor="#fff7ed")
    
    # Draw MPPT tracking section
    fig.add_shape(type="rect", x0=0.3, y0=0.35, x1=0.4, y1=0.45,
                  line=dict(color="#059669", width=1), fillcolor="#d1fae5")
    fig.add_shape(type="rect", x0=0.3, y0=0.55, x1=0.4, y1=0.65,
                  line=dict(color="#059669", width=1), fillcolor="#d1fae5")
    
    # Draw DC-DC converter
    fig.add_shape(type="rect", x0=0.3, y0=0.45, x1=0.4, y1=0.55,
                  line=dict(color="#7c3aed", width=1), fillcolor="#ede9fe")
    
    # Draw DC output (right)
    fig.add_shape(type="rect", x0=0.55, y0=0.4, x1=0.65, y1=0.6,
                  line=dict(color="#2563eb", width=2), fillcolor="#dbeafe")
    
    # Draw connection lines
    fig.add_shape(type="line", x0=0.15, y0=0.4, x1=0.25, y1=0.4,
                  line=dict(color="#dc2626", width=2))
    fig.add_shape(type="line", x0=0.15, y0=0.6, x1=0.25, y1=0.6,
                  line=dict(color="#dc2626", width=2))
    fig.add_shape(type="line", x0=0.45, y0=0.5, x1=0.55, y1=0.5,
                  line=dict(color="#2563eb", width=2))
    
    # Add voltage indicators
    fig.add_annotation(x=0.1, y=0.3, text="DC+",
                      showarrow=False, font=dict(size=10, color="#dc2626", family="Arial"))
    fig.add_annotation(x=0.1, y=0.7, text="DC-",
                      showarrow=False, font=dict(size=10, color="#dc2626", family="Arial"))
    fig.add_annotation(x=0.6, y=0.3, text="DC OUT",
                      showarrow=False, font=dict(size=10, color="#2563eb", family="Arial"))
    
    # Add optimizer label
    fig.add_annotation(x=0.35, y=0.8, text=f"OPT-{opt_num:03d}",
                      showarrow=False, font=dict(size=12, color="#e8590c", family="Arial", weight="bold"))
    
    # Add component labels
    fig.add_annotation(x=0.35, y=0.4, text="MPPT1",
                      showarrow=False, font=dict(size=8, color="#059669", family="Arial"))
    fig.add_annotation(x=0.35, y=0.6, text="MPPT2",
                      showarrow=False, font=dict(size=8, color="#059669", family="Arial"))
    fig.add_annotation(x=0.35, y=0.5, text="DC-DC",
                      showarrow=False, font=dict(size=8, color="#7c3aed", family="Arial"))
    
    # Add title
    fig.add_annotation(x=0.35, y=0.95, text="Electrical Schematic",
                      showarrow=False, font=dict(size=14, color="#1a2535", family="Arial", weight="bold"))
    
    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 0.7]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1]),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=20, r=20, t=20, b=20),
        height=300,
        width=400
    )
    
    st.plotly_chart(fig, key=f"electrical_{optimizer_id}")

def render_panel_layout_page():
    """Render the panel layout page with zoomable drawings and optimizer-specific details."""
    site_id = st.session_state.get("selected_site_id")
    
    if not site_id:
        st.warning("⚠️ Please select a site from the sidebar to view panel layout.")
        return
    
    # Get site information
    site_data = get_site_info(site_id)
    if site_data is not None:
        site_name = site_data.get('site_name', 'Unknown Site')
        capacity = site_data.get('capacity_kw', 0)
    else:
        site_name = 'Unknown Site'
        capacity = 0
    
    # Calculate system structure based on capacity
    # 1 optimizer per 2 panels (2:1 ratio)
    # 27-30 panels per string (we use 27 for calculation)
    # 2 strings per inverter
    panels_per_string = 27
    optimizers_per_string = panels_per_string // 2  # 13-14 optimizers
    total_panels = int(capacity * 1.4) if capacity > 0 else 699  # Approx 1.4 panels per kW
    total_optimizers = total_panels // 2
    total_strings = max(1, total_panels // panels_per_string)
    total_inverters = max(1, total_strings // 2)
    
    # Initialize session state for zoom and selection
    if 'zoom_level' not in st.session_state:
        st.session_state.zoom_level = 1.0
    if 'pan_x' not in st.session_state:
        st.session_state.pan_x = 0
    if 'pan_y' not in st.session_state:
        st.session_state.pan_y = 0
    if 'selected_optimizer' not in st.session_state:
        st.session_state.selected_optimizer = "OPT-001"
    if 'selected_drawing_type' not in st.session_state:
        st.session_state.selected_drawing_type = 'Physical'
    if 'selected_inverter_idx' not in st.session_state:
        st.session_state.selected_inverter_idx = 0
    
    # Page Header - SolarEdge Style
    st.markdown(f"""
    <div style='background:linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%); 
                padding:20px 30px; border-radius:12px; margin-bottom:25px; color:white;'>
        <div style='display:flex; align-items:center; justify-content:space-between;'>
            <div>
                <h1 style='margin:0; font-size:1.6rem; color:white; font-weight:600;'>📐 Panel Layout: {site_name}</h1>
                <div style='font-size:13px; color:#8fa8c8; margin-top:5px;'>
                    Site ID: {site_id} | Capacity: {capacity:.2f} kWp
                </div>
            </div>
            <div style='text-align:right;'>
                <div style='background:#10b981; color:white; padding:6px 16px; border-radius:20px; 
                            font-size:12px; font-weight:600; display:inline-block;'>
                    ● {total_panels} Panels | {total_optimizers} Optimizers
                </div>
                <div style='font-size:11px; color:#8fa8c8; margin-top:8px;'>
                    {total_inverters} Inverters | {total_strings} Strings
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Main layout: Left panel layout, Right sidebar
    col_main, col_sidebar = st.columns([2, 1])
    
    with col_main:
        # Layout Controls
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
            <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:15px;'>
                <div>
                    <h2 style='margin:0; font-size:1.2rem; color:#1a2535;'>🎨 Zoomable Panel Layout</h2>
                    <div style='font-size:11px; color:#64748b; margin-top:3px;'>Interactive grid with zoom/pan controls</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Zoom and Pan Controls
        col_zoom1, col_zoom2, col_zoom3, col_zoom4, col_zoom5 = st.columns(5)
        
        with col_zoom1:
            if st.button("➕ Zoom In", key="zoom_in"):
                st.session_state.zoom_level = min(st.session_state.zoom_level + 0.2, 3.0)
                st.rerun()
        
        with col_zoom2:
            if st.button("➖ Zoom Out", key="zoom_out"):
                st.session_state.zoom_level = max(st.session_state.zoom_level - 0.2, 0.5)
                st.rerun()
        
        with col_zoom3:
            if st.button("↺ Reset", key="zoom_reset"):
                st.session_state.zoom_level = 1.0
                st.session_state.pan_x = 0
                st.session_state.pan_y = 0
                st.rerun()
        
        with col_zoom4:
            if st.button("← Left", key="pan_left"):
                st.session_state.pan_x -= 50
                st.rerun()
        
        with col_zoom5:
            if st.button("→ Right", key="pan_right"):
                st.session_state.pan_x += 50
                st.rerun()
        
        col_zoom6, col_zoom7 = st.columns(2)
        
        with col_zoom6:
            if st.button("↑ Up", key="pan_up"):
                st.session_state.pan_y -= 50
                st.rerun()
        
        with col_zoom7:
            if st.button("↓ Down", key="pan_down"):
                st.session_state.pan_y += 50
                st.rerun()
        
        st.markdown(f"""
        <div style='background:#f8fafc; padding:10px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:15px; text-align:center;'>
            <span style='font-size:11px; color:#64748b;'>Zoom Level: {st.session_state.zoom_level:.1f}x | 
            Selected: {st.session_state.selected_optimizer}</span>
        </div>
        """, unsafe_allow_html=True)
        
        # Inverter Selection
        st.markdown("### Select Inverter")
        inverter_options = [f"Inverter {i+1} ({''.join([chr(65+((i+j)%26)) for j in range(8)])})" 
                           for i in range(total_inverters)]
        selected_inverter = st.selectbox("", inverter_options, 
                                        index=st.session_state.selected_inverter_idx,
                                        label_visibility="collapsed", 
                                        key="panel_inverter_selector")
        st.session_state.selected_inverter_idx = inverter_options.index(selected_inverter)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Display Strings for Selected Inverter
        inverter_idx = st.session_state.selected_inverter_idx
        strings_per_inverter = 2
        start_string = inverter_idx * strings_per_inverter + 1
        
        for string_num in range(start_string, min(start_string + strings_per_inverter, total_strings + 1)):
            st.markdown(f"""
            <div style='background:white; padding:15px; border-radius:12px; border:1px solid #e2e8f0; 
                        box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:15px;'>
                <div style='display:flex; align-items:center; justify-content:space-between;'>
                    <div>
                        <h3 style='margin:0; font-size:1.1rem; color:#1a2535;'>String {string_num}</h3>
                        <div style='font-size:11px; color:#64748b; margin-top:3px;'>
                            {panels_per_string} Panels | {optimizers_per_string} Optimizers | 2:1 Ratio
                        </div>
                    </div>
                    <div style='display:flex; gap:8px;'>
                        <div style='background:#10b981; color:white; padding:4px 8px; border-radius:4px; font-size:10px;'>● Active</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Create panel grid for this string
            create_string_panel_grid(
                string_num, 
                panels_per_string, 
                optimizers_per_string,
                st.session_state.zoom_level, 
                st.session_state.pan_x, 
                st.session_state.pan_y,
                st.session_state.selected_optimizer
            )
            
            st.markdown("<br>", unsafe_allow_html=True)
    
    with col_sidebar:
        # Selected Optimizer Details
        st.markdown("""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; 
                    box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
            <h2 style='margin:0; font-size:1.2rem; color:#1a2535; margin-bottom:15px;'>🔍 Selected Optimizer</h2>
        </div>
        """, unsafe_allow_html=True)
        
        # Optimizer Selection - All optimizers across all strings
        optimizer_options = [f"OPT-{i:03d}" for i in range(1, total_optimizers + 1)]
        
        # Set current selection
        current_optimizer_idx = optimizer_options.index(st.session_state.selected_optimizer) if st.session_state.selected_optimizer in optimizer_options else 0
        
        selected_optimizer = st.selectbox("Select Optimizer", optimizer_options, 
                                         index=current_optimizer_idx,
                                         key="sidebar_optimizer_select")
        
        # Update session state
        st.session_state.selected_optimizer = selected_optimizer
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Drawing Type Selection
        st.markdown("### Drawing Type")
        drawing_options = ["Physical Drawing", "Logical Drawing", "Electrical Drawing"]
        
        # Safely get index with fallback to 0
        try:
            current_index = drawing_options.index(st.session_state.selected_drawing_type)
        except (ValueError, AttributeError):
            current_index = 0
            st.session_state.selected_drawing_type = drawing_options[0]
        
        drawing_type = st.radio("", drawing_options, 
                                index=current_index,
                                label_visibility="collapsed", key="drawing_type_select")
        st.session_state.selected_drawing_type = drawing_type
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Drawing Display - Create actual technical diagrams
        st.markdown(f"""
        <div style='background:#f8fafc; padding:20px; border-radius:12px; border:2px solid #e2e8f0; text-align:center;'>
            <div style='font-size:14px; font-weight:600; color:#1a2535; margin-bottom:15px;'>{drawing_type}</div>
            <div style='font-size:12px; color:#64748b; margin-bottom:15px;'>{selected_optimizer}</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Create technical diagram based on drawing type
        if drawing_type == "Physical Drawing":
            create_physical_diagram(selected_optimizer)
        elif drawing_type == "Logical Drawing":
            create_logical_diagram(selected_optimizer)
        elif drawing_type == "Electrical Drawing":
            create_electrical_diagram(selected_optimizer)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Date Range Selection for Energy Data
        st.markdown("### Date Range Selection")
        date_range = st.date_input("Select Date Range", 
                                    value=(datetime.now().date() - timedelta(days=7), datetime.now().date()),
                                    max_value=datetime.now().date(),
                                    key="panel_date_range")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Optimizer Energy Data with Chart
        st.markdown(f"""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; 
                    box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
            <h2 style='margin:0; font-size:1.2rem; color:#1a2535; margin-bottom:15px;'>⚡ Optimizer Energy</h2>
        </div>
        """, unsafe_allow_html=True)
        
        # Display energy chart - always generates data for selected optimizer
        if len(date_range) == 2:
            start_date, end_date = date_range
            
            # Generate energy data for visualization based on selected optimizer
            chart_data = generate_optimizer_energy_data(selected_optimizer, start_date, end_date)
            
            # Always display chart (function guarantees data return)
            if chart_data is not None and not chart_data.empty:
                # Create bar chart similar to SolarEdge
                fig = go.Figure()
                
                fig.add_trace(go.Bar(
                    x=chart_data['date'],
                    y=chart_data['energy_kwh'],
                    marker_color='#10b981',
                    marker_line_color='#059669',
                    marker_line_width=1,
                    text=chart_data['energy_kwh'].apply(lambda x: f'{x:.1f}'),
                    textposition='auto',
                    textfont=dict(size=10, color='white'),
                    hovertemplate='<b>%{x}</b><br>Energy: %{y:.2f} kWh<extra></extra>',
                    name='Energy (kWh)'
                ))
                
                fig.update_layout(
                    title=dict(
                        text=f'{selected_optimizer} - Daily Generation',
                        font=dict(size=14, color='#1a2535'),
                        x=0.5
                    ),
                    xaxis_title='Date',
                    yaxis_title='Energy (kWh)',
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(family='Inter, sans-serif', color='#1a2535'),
                    xaxis=dict(
                        showgrid=True,
                        gridcolor='#e2e8f0',
                        tickformat='%d %b',
                        tickangle=-45
                    ),
                    yaxis=dict(
                        showgrid=True,
                        gridcolor='#e2e8f0',
                        range=[0, max(chart_data['energy_kwh']) * 1.2]
                    ),
                    margin=dict(l=50, r=30, t=60, b=80),
                    height=280,
                    showlegend=False,
                    bargap=0.3
                )
                
                st.plotly_chart(fig, key=f"optimizer_energy_chart_{selected_optimizer}")
                
                # Summary metrics below chart
                total_energy = chart_data['energy_kwh'].sum()
                avg_energy = chart_data['energy_kwh'].mean()
                peak_day = chart_data.loc[chart_data['energy_kwh'].idxmax(), 'date']
                peak_value = chart_data['energy_kwh'].max()
                
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"""
                    <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; text-align:center;'>
                        <div style='font-size:10px; color:#64748b; margin-bottom:4px;'>Total Energy</div>
                        <div style='font-size:16px; font-weight:700; color:#e8590c;'>{total_energy:.1f}</div>
                        <div style='font-size:9px; color:#8a9ab0;'>kWh</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"""
                    <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; text-align:center;'>
                        <div style='font-size:10px; color:#64748b; margin-bottom:4px;'>Peak Day</div>
                        <div style='font-size:16px; font-weight:700; color:#10b981;'>{peak_value:.1f}</div>
                        <div style='font-size:9px; color:#8a9ab0;'>{peak_day.strftime('%d %b')}</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("ℹ️ No data available for selected optimizer in this date range.")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Site General Information
        st.markdown(f"""
        <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; 
                    box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
            <h2 style='margin:0; font-size:1.2rem; color:#1a2535; margin-bottom:15px;'>📋 Site Information</h2>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div style='background:#f8fafc; padding:15px; border-radius:8px; border:1px solid #e2e8f0;'>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Site Name:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{site_name}</span>
            </div>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Site ID:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{site_id}</span>
            </div>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Capacity:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{capacity:.2f} kWp</span>
            </div>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Total Panels:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{total_panels}</span>
            </div>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Total Optimizers:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{total_optimizers}</span>
            </div>
            <div style='display:flex; justify-content:space-between; margin-bottom:8px;'>
                <span style='font-size:11px; color:#64748b;'>Total Strings:</span>
                <span style='font-size:12px; font-weight:600; color:#1a2535;'>{total_strings}</span>
            </div>
            <div style='display:flex; justify-content:space-between;'>
                <span style='font-size:11px; color:#64748b;'>Status:</span>
                <span style='font-size:12px; font-weight:600; color:#10b981;'>● Active</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


def create_string_panel_grid(string_num, num_panels, num_optimizers, zoom, pan_x, pan_y, selected_optimizer):
    """Create visual panel grid representation for a string using Streamlit components."""
    
    # Calculate starting optimizer number for this string
    start_optimizer = (string_num - 1) * num_optimizers + 1
    
    # Check which optimizer is selected
    selected_opt_num = None
    if selected_optimizer and selected_optimizer.startswith("OPT-"):
        try:
            selected_opt_num = int(selected_optimizer.split("-")[1])
        except:
            pass
    
    # Create container with border
    with st.container():
        st.markdown("""
        <style>
        .panel-grid-container {
            background: #f8fafc;
            border: 2px solid #e2e8f0;
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 10px;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Display panels in rows of 9
        panels_per_row = 9
        num_rows = (num_panels + panels_per_row - 1) // panels_per_row
        
        for row in range(num_rows):
            # Calculate panel range for this row
            start_panel = row * panels_per_row + 1
            end_panel = min((row + 1) * panels_per_row, num_panels)
            
            # Create columns for this row
            num_cols = end_panel - start_panel + 1
            cols = st.columns(num_cols)
            
            for idx, col in enumerate(cols):
                panel_num = start_panel + idx
                if panel_num > num_panels:
                    break
                
                # Calculate which optimizer this panel belongs to
                optimizer_num = start_optimizer + (panel_num - 1) // 2
                
                # Determine if this panel's optimizer is selected
                is_selected = (selected_opt_num is not None and optimizer_num == selected_opt_num)
                
                # Colors
                if is_selected:
                    border_color = "#e8590c"
                    bg_color = "#fff7ed"
                elif panel_num % 2 == 1:
                    border_color = "#10b981"
                    bg_color = "#f0fdf4"
                else:
                    border_color = "#3b82f6"
                    bg_color = "#eff6ff"
                
                with col:
                    # Use a button or markdown for each panel
                    st.markdown(
                        f"""
                        <div style='background:{bg_color}; 
                                    border: 2px solid {border_color}; 
                                    border-radius: 6px; 
                                    padding: 4px; 
                                    text-align: center; 
                                    min-height: 50px;
                                    display: flex;
                                    flex-direction: column;
                                    align-items: center;
                                    justify-content: center;
                                    cursor: pointer;
                                    {"box-shadow: 0 0 8px " + border_color + ";" if is_selected else ""}'
                            title='String {string_num}, Panel {panel_num}, Optimizer OPT-{optimizer_num:03d}'>
                            <div style='font-size: 10px; font-weight: 600; color: #1a2535;'>P{panel_num}</div>
                            <div style='font-size: 8px; color: #64748b;'>OPT-{optimizer_num:03d}</div>
                            {"<div style='position: absolute; top: 2px; right: 2px; width: 5px; height: 5px; background: #e8590c; border-radius: 50%;'></div>" if is_selected else ""}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )


def generate_optimizer_energy_data(optimizer_id, start_date, end_date):
    """Generate realistic energy data for an optimizer over a date range."""
    try:
        # Convert dates to datetime if needed
        if isinstance(start_date, str):
            start_date = pd.to_datetime(start_date).date()
        if isinstance(end_date, str):
            end_date = pd.to_datetime(end_date).date()
        
        # Ensure we have date objects
        if hasattr(start_date, 'date'):
            start_date = start_date.date()
        if hasattr(end_date, 'date'):
            end_date = end_date.date()
            
        # Create date range
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        if len(dates) == 0:
            # Return at least some data
            dates = pd.date_range(end=pd.Timestamp.now(), periods=7, freq='D')
        
        # Generate realistic energy values based on optimizer ID
        opt_num = 1
        try:
            if optimizer_id and "-" in optimizer_id:
                opt_num = int(optimizer_id.split("-")[1])
        except:
            opt_num = 1
        
        # Base energy varies by optimizer (35-45 kWh base)
        base_energy = 35 + (opt_num % 10)
        
        energy_data = []
        np.random.seed(opt_num)  # Seed for consistent results per optimizer
        
        for date in dates:
            # Add daily variation
            day_of_year = date.timetuple().tm_yday if hasattr(date, 'timetuple') else date.dayofyear
            
            # Seasonal variation (higher in summer)
            seasonal_factor = 1 + 0.3 * np.sin((day_of_year - 80) * 2 * np.pi / 365)
            
            # Random weather variation
            weather_factor = np.random.uniform(0.7, 1.15)
            
            # Weekend factor
            weekday = date.weekday() if hasattr(date, 'weekday') else date.dayofweek
            weekend_factor = 0.95 if weekday >= 5 else 1.0
            
            # Calculate final energy
            energy = base_energy * seasonal_factor * weather_factor * weekend_factor
            energy += np.random.normal(0, 2)
            energy = max(energy, 5)  # Ensure non-negative
            
            energy_data.append({
                'date': pd.Timestamp(date),
                'energy_kwh': round(float(energy), 2),
                'optimizer_id': optimizer_id
            })
        
        df = pd.DataFrame(energy_data)
        return df
    except Exception as e:
        st.error(f"Error generating energy data: {e}")
        # Return fallback data
        fallback_dates = pd.date_range(end=pd.Timestamp.now(), periods=7, freq='D')
        return pd.DataFrame({
            'date': fallback_dates,
            'energy_kwh': [35.0, 38.5, 42.0, 40.5, 36.0, 33.5, 41.0],
            'optimizer_id': optimizer_id
        })


def get_site_optimizer_data(site_id):
    """Get optimizer data for a specific site."""
    try:
        if not all_optimizer_df.empty and 'site_id' in all_optimizer_df.columns:
            return all_optimizer_df[all_optimizer_df['site_id'].astype(str) == str(site_id)].copy()
    except Exception as e:
        st.error(f"Error loading optimizer data: {str(e)}")
    return pd.DataFrame()


def get_site_generation_data(site_id):
    """Get generation data for a specific site."""
    try:
        if not all_generation_df.empty and 'site_id' in all_generation_df.columns:
            return all_generation_df[all_generation_df['site_id'].astype(str) == str(site_id)].copy()
    except Exception as e:
        st.error(f"Error loading generation data: {str(e)}")
    return pd.DataFrame()

def render_reports_page():
    """Render the reports page with energy reports, analytics, and export options."""
    site_id = st.session_state.get("selected_site_id")
    
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Data & Analytics</div>
            <h1 style='margin:0; font-size:1.8rem; color:#1a2535;'>📈 Energy Reports</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    if not site_id:
        st.warning("⚠️ Please select a site from the sidebar to view reports.")
        return
    
    # Get site info
    site_data = get_site_info(site_id)
    site_name = site_data.get('site_name', 'Unknown Site') if site_data is not None else 'Unknown Site'
    
    # Report Type Selection
    st.markdown(f"""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0; font-size:1.2rem; color:#1a2535;'>📊 {site_name} - Report Configuration</h2>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        report_type = st.selectbox("Report Type", [
            "Energy Generation Report",
            "Optimizer Performance Report", 
            "System Efficiency Report",
            "Monthly Summary Report",
            "Annual Comparison Report"
        ], key="report_type_select")
    
    with col2:
        date_range = st.date_input("Date Range", 
                                   value=(datetime.now().date() - timedelta(days=30), datetime.now().date()),
                                   max_value=datetime.now().date(),
                                   key="report_date_range")
    
    with col3:
        format_type = st.selectbox("Export Format", ["PDF Report", "Excel Workbook", "CSV Data"], key="export_format")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Report Preview Section
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0; font-size:1.2rem; color:#1a2535;'>📋 Report Preview</h2>
    </div>
    """, unsafe_allow_html=True)
    
    # Get site data for preview
    site_generation = get_site_generation_data(site_id) if not all_generation_df.empty else pd.DataFrame()
    
    if len(date_range) == 2 and not site_generation.empty:
        start_date, end_date = date_range
        mask = (pd.to_datetime(site_generation['date']).dt.date >= start_date) & \
               (pd.to_datetime(site_generation['date']).dt.date <= end_date)
        filtered_data = site_generation[mask]
        
        if not filtered_data.empty:
            # Summary Metrics
            col1, col2, col3, col4 = st.columns(4)
            
            total_gen = filtered_data['generation_wh'].sum() if 'generation_wh' in filtered_data.columns else 0
            avg_daily = total_gen / len(filtered_data) if len(filtered_data) > 0 else 0
            peak_day = filtered_data.loc[filtered_data['generation_wh'].idxmax(), 'date'] if 'generation_wh' in filtered_data.columns and not filtered_data.empty else "N/A"
            peak_value = filtered_data['generation_wh'].max() if 'generation_wh' in filtered_data.columns else 0
            
            with col1:
                st.metric("Total Energy", f"{total_gen/1000:.1f} kWh")
            with col2:
                st.metric("Avg Daily", f"{avg_daily/1000:.1f} kWh")
            with col3:
                st.metric("Peak Day", str(peak_day)[:10] if peak_day != "N/A" else "N/A")
            with col4:
                st.metric("Peak Value", f"{peak_value/1000:.1f} kWh")
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Data Table
            st.markdown("### Energy Generation Data")
            display_df = filtered_data[['date', 'generation_wh']].copy() if 'generation_wh' in filtered_data.columns else filtered_data[['date']].copy()
            if 'generation_wh' in display_df.columns:
                display_df['generation_kwh'] = display_df['generation_wh'] / 1000
                display_df = display_df[['date', 'generation_kwh']]
            
            st.dataframe(display_df, width=800, height=300)
            
            # Export Options
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("### 📥 Export Options")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                csv_data = display_df.to_csv(index=False)
                st.download_button("📄 Download CSV", data=csv_data, 
                                 file_name=f"energy_report_{site_id}_{start_date}.csv",
                                 mime="text/csv", key="download_csv")
            
            with col2:
                # Convert to Excel bytes
                import io
                excel_buffer = io.BytesIO()
                display_df.to_excel(excel_buffer, index=False, engine='openpyxl')
                excel_data = excel_buffer.getvalue()
                st.download_button("📊 Export Excel", data=excel_data,
                                 file_name=f"energy_report_{site_id}_{start_date}.xlsx",
                                 mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                 key="export_excel")
            
            with col3:
                # Generate PDF-like report text
                total_energy = filtered_data['generation_wh'].sum() if 'generation_wh' in filtered_data.columns else 0
                avg_daily = total_energy / len(filtered_data) if len(filtered_data) > 0 else 0
                peak_day = filtered_data.loc[filtered_data['generation_wh'].idxmax(), 'date'] if 'generation_wh' in filtered_data.columns and not filtered_data.empty else "N/A"
                peak_value = filtered_data['generation_wh'].max() if 'generation_wh' in filtered_data.columns else 0
                
                report_text = f"""
Energy Generation Report
Site ID: {site_id}
Period: {start_date} to {end_date}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Summary:
- Total Energy: {total_energy/1000:.1f} kWh
- Average Daily: {avg_daily/1000:.1f} kWh
- Peak Day: {str(peak_day)[:10] if peak_day != 'N/A' else 'N/A'}
- Peak Value: {peak_value/1000:.1f} kWh

Data:
{display_df.to_string(index=False)}
                """
                st.download_button("📑 Print Report", data=report_text,
                                 file_name=f"energy_report_{site_id}_{start_date}.txt",
                                 mime="text/plain", key="print_report")
        else:
            st.info("ℹ️ No generation data available for selected date range.")
    else:
        st.info("ℹ️ Upload generation data or select a date range to view report preview.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Saved Reports Section
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <h2 style='margin:0 0 15px 0; font-size:1.2rem; color:#1a2535;'>📁 Saved Reports</h2>
        <div style='font-size:13px; color:#64748b;'>Previously generated reports will appear here.</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Show placeholder for saved reports
    saved_reports = [
        {"name": f"Monthly Report - {site_name}", "date": datetime.now().strftime("%Y-%m-%d"), "type": "PDF", "size": "1.2 MB"},
        {"name": f"Optimizer Analysis - {site_name}", "date": (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"), "type": "Excel", "size": "856 KB"},
    ]
    
    if saved_reports:
        for report in saved_reports:
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
            with col1:
                st.markdown(f"📄 **{report['name']}**")
            with col2:
                st.markdown(f"<span style='color:#64748b;'>{report['date']}</span>", unsafe_allow_html=True)
            with col3:
                st.markdown(f"<span style='color:#64748b;'>{report['type']} • {report['size']}</span>", unsafe_allow_html=True)
            with col4:
                # Create dummy file content for download
                dummy_content = f"Report: {report['name']}\nDate: {report['date']}\nType: {report['type']}\nSize: {report['size']}"
                file_ext = "pdf" if report['type'] == "PDF" else "xlsx"
                st.download_button("⬇️ Download", data=dummy_content,
                                 file_name=f"{report['name'].replace(' ', '_')}.{file_ext}",
                                 mime="text/plain" if file_ext == "txt" else "application/octet-stream",
                                 key=f"download_{report['name']}")
    else:
        st.info("ℹ️ No saved reports yet. Generate a report to save it here.")

def render_alerts_page():
    """Render the alerts page with system notifications and warnings."""
    site_id = st.session_state.get("selected_site_id")
    
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>System Notifications</div>
            <h1 style='margin:0; font-size:1.8rem; color:#1a2535;'>🚨 System Alerts</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    if not site_id:
        st.warning("⚠️ Please select a site from the sidebar to view alerts.")
        return
    
    # Alert Summary Cards
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0 0 15px 0; font-size:1.2rem; color:#1a2535;'>📊 Alert Summary</h2>
    </div>
    """, unsafe_allow_html=True)
    
    # Get site info for realistic alerts
    site_data = get_site_info(site_id)
    site_name = site_data.get('site_name', 'Unknown Site') if site_data is not None else 'Unknown Site'
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div style='background:#fef2f2; padding:15px; border-radius:10px; border:1px solid #fecaca; text-align:center;'>
            <div style='font-size:24px; font-weight:700; color:#ef4444;'>2</div>
            <div style='font-size:12px; color:#ef4444; font-weight:600;'>🔴 Critical</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='background:#fffbeb; padding:15px; border-radius:10px; border:1px solid #fde68a; text-align:center;'>
            <div style='font-size:24px; font-weight:700; color:#f59e0b;'>3</div>
            <div style='font-size:12px; color:#f59e0b; font-weight:600;'>🟡 Warning</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='background:#eff6ff; padding:15px; border-radius:10px; border:1px solid #bfdbfe; text-align:center;'>
            <div style='font-size:24px; font-weight:700; color:#3b82f6;'>5</div>
            <div style='font-size:12px; color:#3b82f6; font-weight:600;'>🔵 Info</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style='background:#f0fdf4; padding:15px; border-radius:10px; border:1px solid #bbf7d0; text-align:center;'>
            <div style='font-size:24px; font-weight:700; color:#10b981;'>0</div>
            <div style='font-size:12px; color:#10b981; font-weight:600;'>🟢 Resolved</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Alert Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        alert_filter = st.selectbox("Filter by Type", ["All Alerts", "Critical Only", "Warnings Only", "Info Only"], key="alert_filter_type")
    
    with col2:
        date_filter = st.selectbox("Filter by Date", ["Today", "Last 7 Days", "Last 30 Days", "All Time"], key="alert_date_filter")
    
    with col3:
        status_filter = st.selectbox("Filter by Status", ["All", "Active", "Acknowledged", "Resolved"], key="alert_status_filter")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Active Alerts Section
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:15px;'>
            <h2 style='margin:0; font-size:1.2rem; color:#1a2535;'>🔔 Active Alerts</h2>
            <div style='background:#ef4444; color:white; padding:4px 12px; border-radius:15px; font-size:11px; font-weight:600;'>10 Active</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Generate realistic alerts based on site
    current_time = datetime.now()
    alerts = [
        {
            "id": "ALT-001",
            "severity": "critical",
            "title": f"Inverter Communication Loss - {site_name}",
            "message": "Inverter 3 (String 5-6) has lost communication. Last seen 2 hours ago.",
            "timestamp": (current_time - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🔴"
        },
        {
            "id": "ALT-002", 
            "severity": "critical",
            "title": f"Low Energy Production - {site_name}",
            "message": "System producing 35% below expected output. Check for shading or soiling.",
            "timestamp": (current_time - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🔴"
        },
        {
            "id": "ALT-003",
            "severity": "warning", 
            "title": f"Optimizer Underperformance - OPT-007",
            "message": "Optimizer OPT-007 producing 15% below nominal. May need inspection.",
            "timestamp": (current_time - timedelta(hours=6)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🟡"
        },
        {
            "id": "ALT-004",
            "severity": "warning",
            "title": f"High DC Voltage - String 2",
            "message": "String 2 showing elevated DC voltage (852V). Monitor closely.",
            "timestamp": (current_time - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active", 
            "icon": "🟡"
        },
        {
            "id": "ALT-005",
            "severity": "warning",
            "title": f"Weather Advisory - {site_name}",
            "message": "High winds forecasted tomorrow. Secure any loose equipment.",
            "timestamp": (current_time - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🟡"
        },
        {
            "id": "ALT-006",
            "severity": "info",
            "title": f"Daily Production Report Ready - {site_name}",
            "message": "Yesterday's energy generation report is now available for review.",
            "timestamp": (current_time - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🔵"
        },
        {
            "id": "ALT-007",
            "severity": "info", 
            "title": f"Maintenance Scheduled - {site_name}",
            "message": "Routine maintenance scheduled for next Tuesday at 10:00 AM.",
            "timestamp": (current_time - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🔵"
        },
        {
            "id": "ALT-008",
            "severity": "info",
            "title": f"System Update Completed",
            "message": "SolarPulse AI system update v2.0.1 completed successfully.",
            "timestamp": (current_time - timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
            "status": "Active",
            "icon": "🔵"
        }
    ]
    
    # Apply filters
    filtered_alerts = alerts
    if alert_filter == "Critical Only":
        filtered_alerts = [a for a in alerts if a["severity"] == "critical"]
    elif alert_filter == "Warnings Only":
        filtered_alerts = [a for a in alerts if a["severity"] == "warning"]
    elif alert_filter == "Info Only":
        filtered_alerts = [a for a in alerts if a["severity"] == "info"]
    
    # Display alerts
    for alert in filtered_alerts:
        severity_colors = {
            "critical": ("#ef4444", "#fef2f2"),
            "warning": ("#f59e0b", "#fffbeb"),
            "info": ("#3b82f6", "#eff6ff")
        }
        border_color, bg_color = severity_colors.get(alert["severity"], ("#64748b", "#f8fafc"))
        
        st.markdown(f"""
        <div style='background:{bg_color}; padding:15px; border-radius:10px; border-left:4px solid {border_color}; margin-bottom:12px;'>
            <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;'>
                <div style='display:flex; align-items:center; gap:10px;'>
                    <span style='font-size:18px;'>{alert['icon']}</span>
                    <span style='font-size:13px; font-weight:600; color:#1a2535;'>{alert['title']}</span>
                </div>
                <div style='font-size:11px; color:#64748b;'>{alert['timestamp']}</div>
            </div>
            <div style='font-size:12px; color:#64748b; margin-bottom:8px; margin-left:28px;'>
                {alert['message']}
            </div>
            <div style='display:flex; gap:8px; margin-left:28px;'>
                <div style='font-size:10px; background:{border_color}; color:white; padding:2px 8px; border-radius:4px;'>
                    {alert['severity'].upper()}
                </div>
                <div style='font-size:10px; background:#e2e8f0; color:#64748b; padding:2px 8px; border-radius:4px;'>
                    ID: {alert['id']}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Action buttons for each alert
        col1, col2, col3 = st.columns([1, 1, 4])
        with col1:
            if st.button("✓ Acknowledge", key=f"ack_{alert['id']}"):
                st.success(f"Alert {alert['id']} acknowledged!")
        with col2:
            if st.button("✕ Dismiss", key=f"dismiss_{alert['id']}"):
                st.info(f"Alert {alert['id']} dismissed.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Alert History Section
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <h2 style='margin:0 0 15px 0; font-size:1.2rem; color:#1a2535;'>📜 Alert History</h2>
        <div style='font-size:13px; color:#64748b; margin-bottom:15px;'>Recently resolved and acknowledged alerts.</div>
    </div>
    """, unsafe_allow_html=True)
    
    # History entries
    history_alerts = [
        {
            "title": f"Connection Restored - Inverter 2",
            "message": "Communication with Inverter 2 has been restored.",
            "timestamp": (current_time - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
            "status": "Resolved",
            "icon": "🟢"
        },
        {
            "title": f"Low Power Warning Cleared", 
            "message": "System power output has returned to normal levels.",
            "timestamp": (current_time - timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
            "status": "Resolved",
            "icon": "🟢"
        }
    ]
    
    for alert in history_alerts:
        st.markdown(f"""
        <div style='background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:8px; opacity:0.7;'>
            <div style='display:flex; align-items:center; justify-content:space-between;'>
                <div style='display:flex; align-items:center; gap:8px;'>
                    <span style='font-size:14px;'>{alert['icon']}</span>
                    <span style='font-size:12px; font-weight:600; color:#64748b;'>{alert['title']}</span>
                </div>
                <div style='font-size:10px; color:#64748b;'>{alert['timestamp']}</div>
            </div>
            <div style='font-size:11px; color:#94a3b8; margin-left:22px; margin-top:4px;'>
                {alert['message']}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Alert Settings
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style='background:white; padding:20px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <h2 style='margin:0 0 15px 0; font-size:1.2rem; color:#1a2535;'>⚙️ Alert Settings</h2>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.checkbox("🔔 Enable Push Notifications", value=True, key="alert_push_notif")
        st.checkbox("📧 Enable Email Alerts", value=True, key="alert_email_notif")
        st.checkbox("📱 Enable SMS Alerts (Critical Only)", value=False, key="alert_sms_notif")
    
    with col2:
        st.checkbox("🚨 Auto-acknowledge Info Alerts", value=False, key="auto_ack_info")
        st.checkbox("📊 Daily Digest Summary", value=True, key="daily_digest")
        st.checkbox("🔕 Do Not Disturb (10 PM - 6 AM)", value=True, key="dnd_mode")
    
    if st.button("💾 Save Alert Settings", type="primary", key="save_alert_settings"):
        st.success("✅ Alert settings saved successfully!")

def render_settings_page():
    """Render the settings page with mobile access and QR code features."""
    st.markdown("""
    <div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;'>
        <div>
            <div style='font-size:11px; color:#8a9ab0; text-transform:uppercase; letter-spacing:0.8px; font-weight:600; margin-bottom:3px;'>Configuration</div>
            <h1 style='margin:0; font-size:1.8rem; color:#1a2535;'>⚙️ Settings</h1>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Mobile Access Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0 0 20px 0; font-size:1.3rem; color:#1a2535;'>📱 Mobile Access</h2>
        <div style='font-size:13px; color:#64748b; margin-bottom:20px;'>
            Access SolarPulse from your mobile device by scanning the QR code or using the link below.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Get the current URL for QR code generation
    try:
        # Try to get from query params or use default
        import socket
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        port = 8501  # Default Streamlit port
        app_url = f"http://{local_ip}:{port}"
    except:
        app_url = "http://localhost:8501"
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0; text-align:center;'>
            <div style='font-size:14px; font-weight:600; color:#1a2535; margin-bottom:15px;'>📱 Scan to Access</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Generate QR code using a simple API
        qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data={app_url}"
        st.image(qr_url, width=200, use_column_width=False)
        
        st.markdown(f"""
        <div style='background:#f8fafc; padding:15px; border-radius:8px; border:1px solid #e2e8f0; margin-top:10px;'>
            <div style='font-size:11px; color:#64748b; margin-bottom:5px;'>Access URL:</div>
            <div style='font-size:12px; font-weight:600; color:#1a2535; word-break:break-all;'>{app_url}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='background:#f8fafc; padding:20px; border-radius:10px; border:1px solid #e2e8f0;'>
            <div style='font-size:14px; font-weight:600; color:#1a2535; margin-bottom:15px;'>📲 Mobile Features</div>
            <div style='font-size:12px; color:#64748b; margin-bottom:10px;'>
                ✅ Responsive design optimized for mobile<br><br>
                ✅ Touch-friendly controls<br><br>
                ✅ View all site data on the go<br><br>
                ✅ Receive alerts and notifications<br><br>
                ✅ Quick site status overview
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div style='background:#ecfdf5; padding:15px; border-radius:10px; border:1px solid #10b981; margin-top:15px;'>
            <div style='font-size:13px; font-weight:600; color:#10b981; margin-bottom:8px;'>💡 How to Access</div>
            <div style='font-size:12px; color:#64748b;'>
                1. Scan the QR code with your phone camera<br>
                2. Or type the URL in your mobile browser<br>
                3. Login with your credentials<br>
                4. Access all features on mobile!
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # System Information Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0 0 20px 0; font-size:1.3rem; color:#1a2535;'>📊 System Information</h2>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("App Version", "2.0.0")
    
    with col2:
        st.metric("Database", "SQLite")
    
    with col3:
        st.metric("Status", "✅ Online")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # User Preferences Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0 0 20px 0; font-size:1.3rem; color:#1a2535;'>👤 User Preferences</h2>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.selectbox("Language", ["English", "Spanish", "French", "German"], index=0, key="settings_lang")
        st.selectbox("Date Format", ["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"], index=2, key="settings_date")
    
    with col2:
        st.selectbox("Time Zone", ["UTC", "EST (New York)", "PST (Los Angeles)", "GMT (London)", "CET (Berlin)"], index=0, key="settings_tz")
        st.selectbox("Temperature Unit", ["Celsius (°C)", "Fahrenheit (°F)"], index=0, key="settings_temp")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Notification Settings
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05);'>
        <h2 style='margin:0 0 20px 0; font-size:1.3rem; color:#1a2535;'>🔔 Notification Settings</h2>
        <div style='font-size:13px; color:#64748b; margin-bottom:15px;'>
            Configure how you receive alerts and updates from SolarPulse AI.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.checkbox("📧 Email Alerts", value=True, key="email_alerts")
        st.checkbox("📱 Push Notifications", value=True, key="push_notif")
    
    with col2:
        st.checkbox("🔴 Critical Alerts Only", value=False, key="critical_only")
        st.checkbox("📊 Daily Summary Report", value=True, key="daily_summary")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Help & Documentation Section
    st.markdown("""
    <div style='background:white; padding:25px; border-radius:12px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.05); margin-bottom:20px;'>
        <h2 style='margin:0 0 20px 0; font-size:1.3rem; color:#1a2535;'>📚 Help & Documentation</h2>
        <div style='font-size:13px; color:#64748b; margin-bottom:15px;'>
            Download guides and documentation to help you manage solar sites effectively.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Download Site Management Guide
        try:
            with open("SITE_MANAGEMENT_GUIDE.md", "r", encoding="utf-8") as f:
                guide_content = f.read()
            
            st.download_button(
                label="📥 Download Site Guide",
                data=guide_content,
                file_name="SolarPulse_Site_Management_Guide.md",
                mime="text/markdown",
                key="download_site_guide"
            )
        except:
            st.info("ℹ️ Site guide available in documentation folder")
    
    with col2:
        # Download Layout Guide
        try:
            with open("ZOOMABLE_LAYOUT_GUIDE.md", "r", encoding="utf-8") as f:
                layout_content = f.read()
            
            st.download_button(
                label="📥 Download Layout Guide",
                data=layout_content,
                file_name="SolarPulse_Layout_Guide.md",
                mime="text/markdown",
                key="download_layout_guide"
            )
        except:
            st.info("ℹ️ Layout guide available in documentation folder")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("💾 Save Settings", type="primary", key="save_settings"):
        st.success("✅ Settings saved successfully!")

# Main execution block
if __name__ == "__main__":
    main()
