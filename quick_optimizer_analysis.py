#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick Optimizer Analysis - Direct Integration for SolarPulse App
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from datetime import datetime

def quick_optimizer_analysis(optimizer_df, site_name="Unknown Site"):
    """
    Quick optimizer analysis function for direct integration into SolarPulse app
    """
    
    if optimizer_df.empty:
        st.warning("No optimizer data available for analysis.")
        return
    
    # Calculate key metrics
    optimizer_df['date'] = pd.to_datetime(optimizer_df['date'])
    optimizer_df['generation_kwh'] = optimizer_df['generation_wh'] / 1000
    optimizer_df['power_w'] = optimizer_df['voltage_v'] * optimizer_df['current_a']
    optimizer_df['efficiency'] = optimizer_df['power_w'] / 715  # 715W panels
    
    # 1. System Overview
    st.markdown("### 🏆 Quick System Overview")
    
    total_optimizers = len(optimizer_df['optimizer_id'].unique())
    total_capacity_kw = total_optimizers * 715 / 1000
    avg_efficiency = optimizer_df['efficiency'].mean() * 100
    total_energy = optimizer_df['generation_kwh'].sum()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Optimizers", total_optimizers)
        st.metric("System Capacity", f"{total_capacity_kw:.1f} kW")
    
    with col2:
        st.metric("Avg Efficiency", f"{avg_efficiency:.1f}%")
        st.metric("Total Energy", f"{total_energy:.1f} kWh")
    
    with col3:
        daily_avg = optimizer_df.groupby('date')['generation_kwh'].sum().mean()
        st.metric("Daily Avg", f"{daily_avg:.1f} kWh")
        st.metric("Date Range", f"{optimizer_df['date'].min().strftime('%Y-%m-%d')} to {optimizer_df['date'].max().strftime('%Y-%m-%d')}")
    
    with col4:
        perf_ratio = optimizer_df['efficiency'].mean() * 100
        st.metric("Performance Ratio", f"{perf_ratio:.1f}%")
        st.metric("Peak Day", f"{optimizer_df.groupby('date')['generation_kwh'].sum().max():.1f} kWh")
    
    st.markdown("---")
    
    # 2. Performance Heatmap
    st.markdown("### 🔥 Performance Heatmap")
    
    heatmap_data = optimizer_df.pivot_table(
        index='optimizer_id', 
        columns='date', 
        values='efficiency',
        aggfunc='mean'
    )
    
    fig_heatmap = px.imshow(
        heatmap_data.values,
        x=heatmap_data.columns.strftime('%Y-%m-%d'),
        y=heatmap_data.index,
        color_continuous_scale='RdYlGn',
        aspect='auto',
        labels=dict(x="Date", y="Optimizer ID", color="Efficiency")
    )
    fig_heatmap.update_layout(
        height=300,
        title="Optimizer Efficiency Heatmap",
        xaxis_title="Date",
        yaxis_title="Optimizer ID"
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)
    
    st.markdown("---")
    
    # 3. Top/Bottom Performers
    st.markdown("### 📊 Performance Leaders & Laggards")
    
    optimizer_stats = optimizer_df.groupby('optimizer_id').agg({
        'generation_kwh': 'sum',
        'efficiency': 'mean',
        'voltage_v': 'mean',
        'current_a': 'mean'
    }).round(2)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏅 Top 3 Performers")
        top_3 = optimizer_stats.nlargest(3, 'generation_kwh')
        for opt_id, row in top_3.iterrows():
            st.write(f"**{opt_id}**: {row['generation_kwh']:.1f} kWh, {row['efficiency']*100:.1f}% eff")
    
    with col2:
        st.markdown("#### ⚠️ Bottom 3 Performers")
        bottom_3 = optimizer_stats.nsmallest(3, 'generation_kwh')
        for opt_id, row in bottom_3.iterrows():
            st.write(f"**{opt_id}**: {row['generation_kwh']:.1f} kWh, {row['efficiency']*100:.1f}% eff")
    
    st.markdown("---")
    
    # 4. Anomaly Detection
    st.markdown("### 🚨 Quick Anomaly Check")
    
    # Low efficiency detection
    low_eff_optimizers = optimizer_df[optimizer_df['efficiency'] < 0.75]['optimizer_id'].unique()
    voltage_issues = optimizer_df[(optimizer_df['voltage_v'] < 30) | (optimizer_df['voltage_v'] > 45)]['optimizer_id'].unique()
    current_issues = optimizer_df[optimizer_df['current_a'] < 1.0]['optimizer_id'].unique()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Low Efficiency", len(low_eff_optimizers), f"{len(low_eff_optimizers)/total_optimizers*100:.1f}%")
        if len(low_eff_optimizers) > 0:
            st.caption(f"Issues: {', '.join(low_eff_optimizers[:3])}")
    
    with col2:
        st.metric("Voltage Issues", len(voltage_issues), f"{len(voltage_issues)/total_optimizers*100:.1f}%")
        if len(voltage_issues) > 0:
            st.caption(f"Issues: {', '.join(voltage_issues[:3])}")
    
    with col3:
        st.metric("Current Issues", len(current_issues), f"{len(current_issues)/total_optimizers*100:.1f}%")
        if len(current_issues) > 0:
            st.caption(f"Issues: {', '.join(current_issues[:3])}")
    
    st.markdown("---")
    
    # 5. Time Series
    st.markdown("### 📈 Daily Production Trend")
    
    daily_prod = optimizer_df.groupby('date')['generation_kwh'].sum().reset_index()
    fig_trend = px.line(daily_prod, x='date', y='generation_kwh', title="Daily Energy Production")
    fig_trend.update_layout(height=300)
    st.plotly_chart(fig_trend, use_container_width=True)
    
    st.markdown("---")
    
    # 6. Distribution Analysis
    st.markdown("### 📊 Distribution Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Efficiency Distribution")
        fig_eff = px.histogram(optimizer_df, x='efficiency', nbins=15, title="Efficiency Distribution")
        fig_eff.update_layout(height=300)
        st.plotly_chart(fig_eff, use_container_width=True)
    
    with col2:
        st.markdown("#### Voltage Distribution")
        fig_volt = px.histogram(optimizer_df, x='voltage_v', nbins=15, title="Voltage Distribution")
        fig_volt.update_layout(height=300)
        st.plotly_chart(fig_volt, use_container_width=True)
    
    st.markdown("---")
    
    # 7. Summary Report
    st.markdown("### 📋 Quick Summary")
    
    summary_text = f"""
    **Site**: {site_name}
    **Optimizers**: {total_optimizers} units
    **Capacity**: {total_capacity_kw:.1f} kW
    **Performance**: {perf_ratio:.1f}% PR
    **Efficiency**: {avg_efficiency:.1f}%
    **Energy**: {total_energy:.1f} kWh total
    
    **Status**: {"✅ Healthy" if perf_ratio > 80 else "⚠️ Needs Attention" if perf_ratio > 60 else "🚨 Critical"}
    """
    
    st.markdown(summary_text)
    
    # Download option
    if st.button("📥 Export Analysis"):
        # Create summary for export
        export_data = {
            'optimizer_id': optimizer_stats.index,
            'total_energy_kwh': optimizer_stats['generation_kwh'],
            'avg_efficiency': optimizer_stats['efficiency'] * 100,
            'avg_voltage': optimizer_stats['voltage_v'],
            'avg_current': optimizer_stats['current_a']
        }
        export_df = pd.DataFrame(export_data)
        
        csv = export_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"optimizer_analysis_{site_name.replace(' ', '_')}.csv",
            mime='text/csv'
        )

# Example usage function
def demo_optimizer_analysis():
    """
    Demo function showing how to use the optimizer analysis
    """
    st.markdown("# 🔍 Optimizer Analysis Demo")
    
    # Load sample data
    try:
        optimizer_df = pd.read_csv("data/optimizer_data.csv")
        st.success("Sample optimizer data loaded successfully!")
        
        # Filter for a specific site for demo
        site_id = st.selectbox("Select Site", optimizer_df['site_id'].unique())
        site_data = optimizer_df[optimizer_df['site_id'] == site_id]
        
        quick_optimizer_analysis(site_data, f"Site {site_id}")
        
    except FileNotFoundError:
        st.error("Sample data not found. Please ensure data/optimizer_data.csv exists.")
    except Exception as e:
        st.error(f"Error loading data: {e}")

if __name__ == "__main__":
    demo_optimizer_analysis()