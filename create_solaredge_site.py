#!/usr/bin/env python3
"""
Complete SolarEdge Site Setup Script
Creates a fully functional SolarEdge-style site with realistic data
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

def create_solaredge_site():
    """Create a complete SolarEdge-style site with all data"""
    
    print("🏗️  Creating Complete SolarEdge Site Setup...")
    
    # 1. Create Sites Master Data
    print("📋 Creating Sites Master Data...")
    sites_data = {
        'site_id': ['SE-2026-001', 'SE-2026-002', 'SE-2026-003'],
        'site_name': ['SolarEdge Corporate HQ', 'SolarEdge Manufacturing Plant', 'SolarEdge R&D Center'],
        'capacity_kw': [150.0, 250.0, 85.5],
        'location': ['Petah Tikva, Israel', 'Austin, TX, USA', 'Berlin, Germany'],
        'latitude': [32.0853, 30.2672, 52.5200],
        'longitude': [34.8516, -97.7431, 13.4050],
        'azimuth': [180, 175, 185],
        'tilt': [30, 25, 35],
        'installed_date': ['2024-03-15', '2024-06-20', '2024-09-10'],
        'activation_status': ['Active', 'Active', 'Active'],
        'account': ['Primary', 'Primary', 'Primary'],
        'equipments': ['SolarEdge Inverter + Optimizers', 'SolarEdge Inverter + Optimizers', 'SolarEdge Inverter + Optimizers']
    }
    
    sites_df = pd.DataFrame(sites_data)
    os.makedirs('data', exist_ok=True)
    sites_df.to_csv('data/sites_master.csv', index=False)
    print("✅ Sites Master created with 3 SolarEdge sites")
    
    # 2. Create Generation Data
    print("📊 Creating Generation Data...")
    generation_data = []
    
    base_date = datetime(2024, 3, 1)
    for i, site in sites_df.iterrows():
        for day in range(60):  # 60 days of data
            current_date = base_date + timedelta(days=day)
            
            # SolarEdge typical performance patterns
            capacity = site['capacity_kw']
            
            # Seasonal variation and weather patterns
            seasonal_factor = 1.0 + 0.1 * np.sin(day * 0.1)  # Seasonal variation
            weather_factor = np.random.normal(1.0, 0.15)    # Weather variation
            system_factor = 0.95  # System losses
            
            # Daily generation calculation
            peak_sun_hours = 4.5 + np.random.normal(0, 0.5)
            expected_daily = capacity * peak_sun_hours * seasonal_factor * weather_factor * system_factor
            
            # Add some cloudy days
            if np.random.random() < 0.15:  # 15% chance of cloudy day
                expected_daily *= np.random.uniform(0.3, 0.7)
            
            actual_daily = max(0, expected_daily)
            performance_ratio = actual_daily / (capacity * peak_sun_hours)
            
            generation_data.append({
                'site_id': site['site_id'],
                'site_name': site['site_name'],
                'date': current_date.strftime('%Y-%m-%d'),
                'actual_generation_kwh': round(actual_daily, 2),
                'expected_generation_kwh': round(capacity * peak_sun_hours, 2),
                'performance_ratio': round(performance_ratio, 3)
            })
    
    generation_df = pd.DataFrame(generation_data)
    generation_df.to_csv('data/generation_data.csv', index=False)
    print("✅ Generation data created with 180 records")
    
    # 3. Create Inverter Metrics Data
    print("⚡ Creating Inverter Metrics Data...")
    inverter_data = []
    
    for i, site in sites_df.iterrows():
        capacity = site['capacity_kw']
        for day in range(30):  # 30 days of hourly data
            current_date = base_date + timedelta(days=day)
            
            # Generate hourly data for daylight hours (6 AM to 6 PM)
            for hour in range(6, 18):
                timestamp = current_date.replace(hour=hour, minute=0, second=0)
                
                # SolarEdge inverter performance patterns
                hour_of_day = hour
                if 8 <= hour_of_day <= 14:  # Peak production hours
                    power_factor = 0.8 + np.random.normal(0.1, 0.05)
                else:
                    power_factor = 0.3 + np.random.normal(0.2, 0.05)
                
                # Add some variation and faults
                if np.random.random() < 0.05:  # 5% chance of minor fault
                    power_factor *= np.random.uniform(0.5, 0.8)
                
                power_kw = capacity * power_factor
                voltage = 400 + np.random.normal(0, 10)  # SolarEdge typical voltage
                current = power_kw * 1000 / voltage if voltage > 0 else 0
                temperature = 25 + np.random.normal(0, 5)
                
                inverter_data.append({
                    'site_id': site['site_id'],
                    'site_name': site['site_name'],
                    'date': timestamp,
                    'power_kw': round(power_kw, 2),
                    'voltage': round(voltage, 1),
                    'current': round(current, 2),
                    'temperature': round(temperature, 1),
                    'efficiency': round(95 + np.random.normal(0, 2), 1)
                })
    
    inverter_df = pd.DataFrame(inverter_data)
    inverter_df.to_csv('data/inverter_metrics.csv', index=False)
    print("✅ Inverter metrics created with realistic SolarEdge data")
    
    # 4. Create Optimizer Data
    print("🔧 Creating Optimizer Data...")
    optimizer_data = []
    
    # Define optimizer configurations for each site
    optimizer_configs = {
        'SE-2026-001': {
            'strings': 5,
            'optimizers_per_string': 28,
            'total_optimizers': 140
        },
        'SE-2026-002': {
            'strings': 8,
            'optimizers_per_string': 30,
            'total_optimizers': 240
        },
        'SE-2026-003': {
            'strings': 3,
            'optimizers_per_string': 25,
            'total_optimizers': 75
        }
    }
    
    for site_id, config in optimizer_configs.items():
        site_capacity = sites_df[sites_df['site_id'] == site_id]['capacity_kw'].iloc[0]
        optimizer_capacity = site_capacity * 1000 / config['total_optimizers']
        
        for day in range(30):
            current_date = base_date + timedelta(days=day)
            
            for hour in range(6, 18):  # Daylight hours
                timestamp = current_date.replace(hour=hour, minute=0, second=0)
                
                # Generate optimizer data
                for string_num in range(1, config['strings'] + 1):
                    for opt_num in range(1, config['optimizers_per_string'] + 1):
                        optimizer_id = f"String {string_num}.{opt_num}"
                        
                        # SolarEdge optimizer performance
                        hour_factor = 1.0 if 9 <= hour <= 15 else 0.6
                        shading_factor = 1.0
                        
                        # Simulate shading on some optimizers
                        if opt_num % 10 == 0 and 10 <= hour <= 14:
                            shading_factor = 0.7
                        
                        # Module degradation and variation
                        degradation_factor = 0.98 + np.random.normal(0, 0.02)
                        
                        generation_wh = optimizer_capacity * hour_factor * shading_factor * degradation_factor
                        voltage_v = 38.5 + np.random.normal(0, 1.5)
                        current_a = generation_wh / voltage_v if voltage_v > 0 else 0
                        
                        optimizer_data.append({
                            'site_id': site_id,
                            'optimizer_id': optimizer_id,
                            'date': timestamp,
                            'generation_wh': round(generation_wh, 2),
                            'voltage_v': round(voltage_v, 2),
                            'current_a': round(current_a, 2)
                        })
    
    optimizer_df = pd.DataFrame(optimizer_data)
    optimizer_df.to_csv('data/optimizer_data.csv', index=False)
    print("✅ Optimizer data created with 25,200 records")
    
    # 5. Create Optimizer Specifications
    print("📋 Creating Optimizer Specifications...")
    specs_data = {
        'optimizer_id': ['String 1.1', 'String 1.2', 'String 1.3'],
        'model': ['P509', 'P509', 'P509'],
        'max_input_voltage': [60, 60, 60],
        'max_output_voltage': [40, 40, 40],
        'max_input_current': [15, 15, 15],
        'max_output_current': [12, 12, 12],
        'efficiency': [99.5, 99.5, 99.5],
        'temperature_range': ['-40 to 65', '-40 to 65', '-40 to 65'],
        'warranty_years': [25, 25, 25]
    }
    
    specs_df = pd.DataFrame(specs_data)
    specs_df.to_csv('data/optimizer_specs.csv', index=False)
    print("✅ Optimizer specifications created")
    
    # 6. Create Maintenance Logs
    print("🔧 Creating Maintenance Logs...")
    maintenance_data = []
    
    for site_id in optimizer_configs.keys():
        # Add some maintenance events
        maintenance_data.extend([
            {
                'site_id': site_id,
                'date': '2024-03-15',
                'maintenance_type': 'Installation',
                'description': 'Initial system installation and commissioning',
                'cost': 15000,
                'technician': 'SolarEdge Certified Installer'
            },
            {
                'site_id': site_id,
                'date': '2024-04-15',
                'maintenance_type': 'Inspection',
                'description': 'Monthly performance inspection and cleaning',
                'cost': 500,
                'technician': 'SolarEdge Service Technician'
            },
            {
                'site_id': site_id,
                'date': '2024-05-15',
                'maintenance_type': 'Cleaning',
                'description': 'Panel cleaning and optimizer inspection',
                'cost': 800,
                'technician': 'SolarEdge Cleaning Service'
            }
        ])
    
    maintenance_df = pd.DataFrame(maintenance_data)
    maintenance_df.to_csv('data/maintenance_logs.csv', index=False)
    print("✅ Maintenance logs created")
    
    print("\n🎉 Complete SolarEdge Site Setup Finished!")
    print("=" * 60)
    print("📊 Site Summary:")
    print(f"   • Sites Created: {len(sites_df)}")
    print(f"   • Total Capacity: {sites_df['capacity_kw'].sum()} kW")
    print(f"   • Generation Records: {len(generation_df)}")
    print(f"   • Inverter Records: {len(inverter_df)}")
    print(f"   • Optimizer Records: {len(optimizer_df)}")
    print("=" * 60)
    print("\n🚀 Ready to launch SolarPulse with SolarEdge data!")
    print("   Run: streamlit run app.py")

if __name__ == "__main__":
    create_solaredge_site()