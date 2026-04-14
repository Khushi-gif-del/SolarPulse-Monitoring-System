#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Demo Script for Optimizer Analysis
Shows how to use the optimizer analysis functions with your existing data
"""

import pandas as pd
import streamlit as st
from quick_optimizer_analysis import quick_optimizer_analysis

def demo_optimizer_analysis():
    """
    Demo function showing how to use the optimizer analysis
    """
    st.markdown("# 🔍 Optimizer Analysis Demo")
    
    # Load sample data
    try:
        optimizer_df = pd.read_csv("data/optimizer_data.csv")
        st.success("✅ Sample optimizer data loaded successfully!")
        
        # Show data preview
        st.markdown("### 📊 Data Preview")
        st.dataframe(optimizer_df.head(), use_container_width=True)
        
        # Filter for a specific site for demo
        site_ids = optimizer_df['site_id'].unique()
        site_id = st.selectbox("Select Site", site_ids)
        site_data = optimizer_df[optimizer_df['site_id'] == site_id]
        
        st.markdown(f"### 📈 Optimizer Analysis for Site {site_id}")
        
        # Run the analysis
        quick_optimizer_analysis(site_data, f"Site {site_id}")
        
    except FileNotFoundError:
        st.error("❌ Sample data not found. Please ensure data/optimizer_data.csv exists.")
        
        # Show template structure
        st.markdown("### 📋 Expected Data Structure")
        st.markdown("""
        Your optimizer data should have these columns:
        - `site_id`: Site identifier
        - `optimizer_id`: Unique optimizer identifier (e.g., 'String 1.1', 'OPT-001')
        - `date`: Date of measurement (YYYY-MM-DD format)
        - `generation_wh`: Energy generated in watt-hours
        - `voltage_v`: Voltage measurement in volts
        - `current_a`: Current measurement in amperes
        """)
        
        # Show sample data structure
        sample_data = {
            'site_id': ['S-2026-001', 'S-2026-001', 'S-2026-001'],
            'optimizer_id': ['String 1.1', 'String 1.2', 'String 1.3'],
            'date': ['2024-03-01', '2024-03-01', '2024-03-01'],
            'generation_wh': [5441, 5393, 5460],
            'voltage_v': [38.5, 38.2, 38.7],
            'current_a': [12.1, 12.0, 12.2]
        }
        sample_df = pd.DataFrame(sample_data)
        st.dataframe(sample_df, use_container_width=True)
        
    except Exception as e:
        st.error(f"❌ Error loading data: {e}")

if __name__ == "__main__":
    demo_optimizer_analysis()