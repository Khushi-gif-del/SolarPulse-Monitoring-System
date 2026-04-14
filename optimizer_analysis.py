#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Optimizer Data Analysis Module
Comprehensive analysis of solar optimizer performance data
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class OptimizerAnalyzer:
    """
    Advanced Optimizer Performance Analysis Engine
    """
    
    def __init__(self, optimizer_df, site_info=None):
        """
        Initialize the analyzer with optimizer data
        
        Args:
            optimizer_df (pd.DataFrame): Optimizer data with columns:
                - site_id, optimizer_id, date, generation_wh, voltage_v, current_a
            site_info (dict, optional): Site metadata
        """
        self.df = optimizer_df.copy()
        self.site_info = site_info or {}
        
        # Ensure proper data types
        self.df['date'] = pd.to_datetime(self.df['date'])
        self.df['generation_kwh'] = self.df['generation_wh'] / 1000
        
        # Calculate additional metrics
        self.df['power_w'] = self.df['voltage_v'] * self.df['current_a']
        self.df['efficiency'] = self.df['power_w'] / 715  # Assuming 715W panels
        
        # System constants
        self.PANEL_WATTAGE = 715
        self.SQFT_PER_KW = 70
        
    def get_system_overview(self):
        """Generate comprehensive system overview"""
        overview = {
            'total_optimizers': len(self.df['optimizer_id'].unique()),
            'date_range': f"{self.df['date'].min().strftime('%Y-%m-%d')} to {self.df['date'].max().strftime('%Y-%m-%d')}",
            'total_generators': len(self.df['optimizer_id'].unique()),
            'avg_daily_yield': self.df.groupby('date')['generation_kwh'].sum().mean(),
            'peak_daily_yield': self.df.groupby('date')['generation_kwh'].sum().max(),
            'total_capacity_kw': len(self.df['optimizer_id'].unique()) * self.PANEL_WATTAGE / 1000,
            'utilization_rate': self.df['efficiency'].mean() * 100
        }
        return overview
    
    def analyze_optimizer_performance(self):
        """Analyze individual optimizer performance"""
        optimizer_stats = self.df.groupby('optimizer_id').agg({
            'generation_kwh': ['sum', 'mean', 'std', 'min', 'max'],
            'voltage_v': ['mean', 'std', 'min', 'max'],
            'current_a': ['mean', 'std', 'min', 'max'],
            'efficiency': ['mean', 'std', 'min', 'max'],
            'power_w': ['mean', 'std', 'min', 'max']
        }).round(2)
        
        # Flatten column names
        optimizer_stats.columns = ['_'.join(col).strip() for col in optimizer_stats.columns.values]
        
        # Add performance ranking
        optimizer_stats['performance_rank'] = optimizer_stats['generation_kwh_sum'].rank(ascending=False)
        optimizer_stats['efficiency_rank'] = optimizer_stats['efficiency_mean'].rank(ascending=False)
        
        return optimizer_stats
    
    def detect_anomalies(self, efficiency_threshold=0.75, voltage_threshold=(30, 45)):
        """
        Detect performance anomalies in optimizers
        
        Args:
            efficiency_threshold: Minimum efficiency threshold (0-1)
            voltage_threshold: Tuple of (min, max) acceptable voltage range
        """
        anomalies = []
        
        # Low efficiency detection
        low_eff = self.df[self.df['efficiency'] < efficiency_threshold]
        if not low_eff.empty:
            eff_anomalies = low_eff.groupby('optimizer_id').agg({
                'efficiency': ['mean', 'min'],
                'date': 'count'
            })
            eff_anomalies.columns = ['avg_efficiency', 'min_efficiency', 'anomaly_days']
            anomalies.append(('Low Efficiency', eff_anomalies))
        
        # Voltage anomalies
        voltage_anomalies = self.df[
            (self.df['voltage_v'] < voltage_threshold[0]) | 
            (self.df['voltage_v'] > voltage_threshold[1])
        ]
        if not voltage_anomalies.empty:
            voltage_stats = voltage_anomalies.groupby('optimizer_id').agg({
                'voltage_v': ['mean', 'min', 'max'],
                'date': 'count'
            })
            voltage_stats.columns = ['avg_voltage', 'min_voltage', 'max_voltage', 'anomaly_days']
            anomalies.append(('Voltage Issues', voltage_stats))
        
        # Current anomalies (open circuit detection)
        current_anomalies = self.df[self.df['current_a'] < 1.0]  # Very low current
        if not current_anomalies.empty:
            current_stats = current_anomalies.groupby('optimizer_id').agg({
                'current_a': ['mean', 'min'],
                'date': 'count'
            })
            current_stats.columns = ['avg_current', 'min_current', 'anomaly_days']
            anomalies.append(('Current Issues', current_stats))
        
        return anomalies
    
    def generate_performance_heatmap(self):
        """Create a performance heatmap showing optimizer performance over time"""
        # Pivot data for heatmap
        heatmap_data = self.df.pivot_table(
            index='optimizer_id', 
            columns='date', 
            values='efficiency',
            aggfunc='mean'
        )
        
        return heatmap_data
    
    def analyze_string_performance(self):
        """Analyze performance by string (grouping optimizers)"""
        # Extract string information from optimizer_id
        self.df['string_id'] = self.df['optimizer_id'].str.extract(r'(String \d+\.\d+|S-\d+-\d+|OPT-\w+-)')
        
        if self.df['string_id'].isna().all():
            # Fallback: group by first part of optimizer_id
            self.df['string_id'] = self.df['optimizer_id'].str.split('-').str[0]
        
        string_stats = self.df.groupby('string_id').agg({
            'generation_kwh': ['sum', 'mean'],
            'efficiency': ['mean', 'std'],
            'optimizer_id': 'nunique',
            'power_w': 'mean'
        }).round(2)
        
        string_stats.columns = ['total_kwh', 'avg_kwh', 'avg_efficiency', 'efficiency_std', 'optimizer_count', 'avg_power_w']
        
        return string_stats
    
    def calculate_performance_metrics(self):
        """Calculate key performance indicators"""
        daily_totals = self.df.groupby('date')['generation_kwh'].sum()
        
        metrics = {
            'capacity_factor': (daily_totals.mean() / (len(self.df['optimizer_id'].unique()) * self.PANEL_WATTAGE / 1000)) * 100,
            'performance_ratio': self.df['efficiency'].mean() * 100,
            'system_efficiency': self.df['efficiency'].mean() * 100,
            'availability': 100.0,  # Assuming 100% availability for this dataset
            'total_energy_produced': daily_totals.sum(),
            'avg_daily_production': daily_totals.mean(),
            'std_daily_production': daily_totals.std()
        }
        
        return metrics

def render_optimizer_analysis_dashboard(optimizer_df, site_name="Unknown Site"):
    """
    Render a comprehensive optimizer analysis dashboard in Streamlit
    """
    analyzer = OptimizerAnalyzer(optimizer_df, {'site_name': site_name})
    
    # 1. System Overview
    st.markdown("### 🏆 System Overview")
    overview = analyzer.get_system_overview()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Optimizers", overview['total_optimizers'])
        st.metric("System Capacity", f"{overview['total_capacity_kw']:.1f} kW")
    
    with col2:
        st.metric("Avg Daily Yield", f"{overview['avg_daily_yield']:.2f} kWh")
        st.metric("Peak Daily Yield", f"{overview['peak_daily_yield']:.2f} kWh")
    
    with col3:
        st.metric("Utilization Rate", f"{overview['utilization_rate']:.1f}%")
        st.metric("Date Range", overview['date_range'])
    
    with col4:
        metrics = analyzer.calculate_performance_metrics()
        st.metric("Performance Ratio", f"{metrics['performance_ratio']:.1f}%")
        st.metric("Capacity Factor", f"{metrics['capacity_factor']:.1f}%")
    
    st.markdown("---")
    
    # 2. Performance Heatmap
    st.markdown("### 🔥 Optimizer Performance Heatmap")
    heatmap_data = analyzer.generate_performance_heatmap()
    
    fig_heatmap = px.imshow(
        heatmap_data.values,
        x=heatmap_data.columns.strftime('%Y-%m-%d'),
        y=heatmap_data.index,
        color_continuous_scale='RdYlGn',
        aspect='auto',
        labels=dict(x="Date", y="Optimizer ID", color="Efficiency")
    )
    fig_heatmap.update_layout(
        height=400,
        title="Optimizer Efficiency Over Time",
        xaxis_title="Date",
        yaxis_title="Optimizer ID"
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)
    
    st.markdown("---")
    
    # 3. Individual Optimizer Analysis
    st.markdown("### 📊 Individual Optimizer Performance")
    
    optimizer_stats = analyzer.analyze_optimizer_performance()
    
    # Top and bottom performers
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏅 Top 5 Performers")
        top_performers = optimizer_stats.nsmallest(5, 'performance_rank')[['generation_kwh_sum', 'efficiency_mean']]
        st.dataframe(top_performers, use_container_width=True)
    
    with col2:
        st.markdown("#### ⚠️ Bottom 5 Performers")
        bottom_performers = optimizer_stats.nlargest(5, 'performance_rank')[['generation_kwh_sum', 'efficiency_mean']]
        st.dataframe(bottom_performers, use_container_width=True)
    
    # Detailed optimizer table
    st.markdown("#### 📋 Complete Optimizer Statistics")
    st.dataframe(optimizer_stats, use_container_width=True)
    
    st.markdown("---")
    
    # 4. String Analysis
    st.markdown("### 🔗 String Performance Analysis")
    string_stats = analyzer.analyze_string_performance()
    
    if not string_stats.empty:
        fig_string = px.bar(
            string_stats, 
            x=string_stats.index, 
            y='total_kwh',
            title="String Performance Comparison",
            labels={'x': 'String ID', 'total_kwh': 'Total Energy (kWh)'}
        )
        fig_string.update_layout(height=400)
        st.plotly_chart(fig_string, use_container_width=True)
        
        st.dataframe(string_stats, use_container_width=True)
    else:
        st.info("String analysis requires optimizer IDs with string information")
    
    st.markdown("---")
    
    # 5. Anomaly Detection
    st.markdown("### 🚨 Anomaly Detection")
    anomalies = analyzer.detect_anomalies()
    
    if anomalies:
        for anomaly_type, anomaly_data in anomalies:
            st.markdown(f"#### {anomaly_type}")
            st.dataframe(anomaly_data, use_container_width=True)
            
            # Visualize anomalies
            if anomaly_type == 'Low Efficiency':
                fig_anomaly = px.scatter(
                    optimizer_df[optimizer_df['efficiency'] < 0.75],
                    x='date', y='efficiency', color='optimizer_id',
                    title=f"{anomaly_type} Visualization",
                    labels={'date': 'Date', 'efficiency': 'Efficiency'}
                )
                st.plotly_chart(fig_anomaly, use_container_width=True)
    else:
        st.success("No significant anomalies detected!")
    
    st.markdown("---")
    
    # 6. Time Series Analysis
    st.markdown("### 📈 Time Series Analysis")
    
    # Daily production trend
    daily_production = optimizer_df.groupby('date')['generation_kwh'].sum().reset_index()
    
    fig_trend = px.line(
        daily_production, 
        x='date', y='generation_kwh',
        title="Daily Energy Production Trend",
        labels={'date': 'Date', 'generation_kwh': 'Energy (kWh)'}
    )
    fig_trend.update_layout(height=400)
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # Efficiency distribution
    st.markdown("#### Efficiency Distribution")
    fig_dist = px.histogram(
        optimizer_df, 
        x='efficiency', 
        nbins=20,
        title="Efficiency Distribution",
        labels={'efficiency': 'Efficiency', 'count': 'Frequency'}
    )
    fig_dist.update_layout(height=400)
    st.plotly_chart(fig_dist, use_container_width=True)
    
    st.markdown("---")
    
    # 7. Performance Summary Report
    st.markdown("### 📋 Performance Summary Report")
    
    metrics = analyzer.calculate_performance_metrics()
    
    report = f"""
    **System Performance Summary for {site_name}**
    
    **Key Metrics:**
    - Performance Ratio: {metrics['performance_ratio']:.1f}%
    - Capacity Factor: {metrics['capacity_factor']:.1f}%
    - Total Energy Produced: {metrics['total_energy_produced']:.2f} kWh
    - Average Daily Production: {metrics['avg_daily_production']:.2f} kWh
    - System Efficiency: {metrics['system_efficiency']:.1f}%
    
    **System Configuration:**
    - Total Optimizers: {overview['total_optimizers']}
    - System Capacity: {overview['total_capacity_kw']:.1f} kW
    - Utilization Rate: {overview['utilization_rate']:.1f}%
    
    **Operational Status:**
    - Date Range: {overview['date_range']}
    - Peak Daily Yield: {overview['peak_daily_yield']:.2f} kWh
    - Production Variability: ±{metrics['std_daily_production']:.2f} kWh
    """
    
    st.markdown(report)
    
    # Download analysis results
    if st.button("📥 Download Analysis Report"):
        # Create summary dataframe
        summary_df = pd.DataFrame({
            'Metric': ['Performance Ratio', 'Capacity Factor', 'Total Energy', 'Avg Daily Production', 'System Efficiency'],
            'Value': [f"{metrics['performance_ratio']:.1f}%", f"{metrics['capacity_factor']:.1f}%", 
                     f"{metrics['total_energy_produced']:.2f} kWh", f"{metrics['avg_daily_production']:.2f} kWh",
                     f"{metrics['system_efficiency']:.1f}%"]
        })
        
        csv = summary_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"optimizer_analysis_{site_name.replace(' ', '_')}.csv",
            mime='text/csv'
        )

def interactive_optimizer_analysis():
    """
    Interactive optimizer analysis interface
    """
    st.markdown("# 🔍 Optimizer Data Analysis")
    st.markdown("Upload your optimizer data for comprehensive performance analysis")
    
    # File upload
    uploaded_file = st.file_uploader("Upload Optimizer Data (CSV)", type=['csv'])
    
    if uploaded_file is not None:
        try:
            # Load data
            optimizer_df = pd.read_csv(uploaded_file)
            
            # Validate required columns
            required_columns = ['optimizer_id', 'date', 'generation_wh', 'voltage_v', 'current_a']
            if not all(col in optimizer_df.columns for col in required_columns):
                st.error(f"Missing required columns. Expected: {required_columns}")
                return
            
            # Site information
            site_name = st.text_input("Site Name", value="Unknown Site")
            
            # Analysis options
            st.markdown("### 📊 Analysis Options")
            show_heatmap = st.checkbox("Show Performance Heatmap", value=True)
            show_anomalies = st.checkbox("Show Anomaly Detection", value=True)
            show_detailed = st.checkbox("Show Detailed Statistics", value=False)
            
            if st.button("🚀 Run Analysis"):
                with st.spinner("Analyzing optimizer performance..."):
                    render_optimizer_analysis_dashboard(optimizer_df, site_name)
                    
                    if show_detailed:
                        st.markdown("### 🔍 Detailed Analysis")
                        analyzer = OptimizerAnalyzer(optimizer_df)
                        
                        # Additional detailed views
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown("#### Voltage Distribution")
                            fig_v = px.histogram(optimizer_df, x='voltage_v', nbins=20, title="Voltage Distribution")
                            st.plotly_chart(fig_v, use_container_width=True)
                        
                        with col2:
                            st.markdown("#### Current Distribution")
                            fig_i = px.histogram(optimizer_df, x='current_a', nbins=20, title="Current Distribution")
                            st.plotly_chart(fig_i, use_container_width=True)
        
        except Exception as e:
            st.error(f"Error loading data: {e}")
    
    else:
        st.info("Please upload a CSV file with optimizer data to begin analysis.")

if __name__ == "__main__":
    interactive_optimizer_analysis()