"""
Generate sample data for all SolarPulse AI sites.
Creates generation data and optimizer data for all 16 sites following realistic patterns.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Load sites master
sites_df = pd.read_csv('data/sites_master.csv')

# Generate generation data for all sites
print("Generating generation data for all sites...")
generation_data = []

for _, site in sites_df.iterrows():
    site_id = site['site_id']
    site_name = site['site_name']
    capacity_kw = site['capacity_kw']
    installed_date = pd.to_datetime(site['installed_date'])
    
    # Generate 90 days of data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)
    
    current_date = start_date
    while current_date <= end_date:
        # Skip dates before installation
        if current_date >= installed_date:
            # Calculate expected generation based on capacity and weather patterns
            base_generation = capacity_kw * 5  # Base 5 hours of peak sun
            weather_factor = random.uniform(0.7, 1.3)  # Weather variation
            actual_generation = base_generation * weather_factor
            
            # Add some realistic variation
            actual_generation *= random.uniform(0.85, 1.15)
            
            expected_generation = base_generation
            performance_ratio = actual_generation / expected_generation
            
            generation_data.append({
                'site_id': site_id,
                'site_name': site_name,
                'date': current_date.strftime('%Y-%m-%d'),
                'actual_generation_kwh': round(actual_generation, 2),
                'expected_generation_kwh': round(expected_generation, 2),
                'performance_ratio': round(performance_ratio, 3)
            })
        
        current_date += timedelta(days=1)

# Save generation data
generation_df = pd.DataFrame(generation_data)
generation_df.to_csv('data/generation_data.csv', index=False)
print(f"✓ Generated {len(generation_df)} generation records for {len(sites_df)} sites")

# Generate optimizer data for all sites
print("\nGenerating optimizer data for all sites...")
optimizer_data = []

for _, site in sites_df.iterrows():
    site_id = site['site_id']
    capacity_kw = site['capacity_kw']
    
    # Calculate number of optimizers based on 2:1 logic
    # Each string has 27 panels = 14 optimizers
    # Each inverter has 2 strings = 28 optimizers
    # Number of inverters = capacity_kw / 50 (approximate)
    num_inverters = max(1, int(capacity_kw / 50))
    total_optimizers = num_inverters * 28
    
    # Generate 7 days of hourly data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    current_time = start_date
    while current_time <= end_date:
        # Only generate data during daylight hours (6 AM to 6 PM)
        hour = current_time.hour
        if 6 <= hour <= 18:
            # Generate data for each optimizer
            for opt_num in range(1, total_optimizers + 1):
                # Calculate inverter and string
                inverter_num = (opt_num - 1) // 28 + 1
                string_num = ((opt_num - 1) % 28) // 14 + 1
                opt_in_string = ((opt_num - 1) % 14) + 1
                
                optimizer_id = f"Inverter {inverter_num} String {string_num}.{opt_in_string}"
                
                # Calculate generation based on time of day
                if 6 <= hour < 8:
                    generation_factor = 0.3
                elif 8 <= hour < 10:
                    generation_factor = 0.7
                elif 10 <= hour < 12:
                    generation_factor = 0.9
                elif 12 <= hour < 14:
                    generation_factor = 1.0
                elif 14 <= hour < 16:
                    generation_factor = 0.9
                elif 16 <= hour < 18:
                    generation_factor = 0.6
                else:
                    generation_factor = 0.1
                
                base_generation = 400 * generation_factor
                actual_generation = base_generation * random.uniform(0.85, 1.15)
                
                # Voltage around 38V with variation
                voltage = 38.5 + random.uniform(-2, 2)
                
                # Current = Power / Voltage
                current = (actual_generation / voltage) if voltage > 0 else 0
                
                optimizer_data.append({
                    'site_id': site_id,
                    'optimizer_id': optimizer_id,
                    'date': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'generation_wh': round(actual_generation, 2),
                    'voltage_v': round(voltage, 2),
                    'current_a': round(current, 2)
                })
        
        current_time += timedelta(hours=1)

# Save optimizer data
optimizer_df = pd.DataFrame(optimizer_data)
optimizer_df.to_csv('data/optimizer_data.csv', index=False)
print(f"✓ Generated {len(optimizer_df)} optimizer records for {len(sites_df)} sites")

# Generate inverter metrics data
print("\nGenerating inverter metrics data for all sites...")
inverter_metrics = []

for _, site in sites_df.iterrows():
    site_id = site['site_id']
    capacity_kw = site['capacity_kw']
    
    # Calculate number of inverters
    num_inverters = max(1, int(capacity_kw / 50))
    
    # Generate 30 days of daily data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    current_date = start_date
    while current_date <= end_date:
        for inv_num in range(1, num_inverters + 1):
            inverter_id = f"7B148DFF-{inv_num}B"
            
            # Generate realistic metrics
            efficiency = random.uniform(95, 99)
            temp = random.uniform(35, 55)
            power_output = (capacity_kw / num_inverters) * random.uniform(0.8, 1.0)
            
            inverter_metrics.append({
                'site_id': site_id,
                'inverter_id': inverter_id,
                'date': current_date.strftime('%Y-%m-%d'),
                'efficiency_percent': round(efficiency, 2),
                'temperature_c': round(temp, 1),
                'power_output_kw': round(power_output, 2),
                'status': 'Active' if random.random() > 0.05 else 'Warning'
            })
        
        current_date += timedelta(days=1)

# Save inverter metrics
inverter_df = pd.DataFrame(inverter_metrics)
inverter_df.to_csv('data/inverter_metrics.csv', index=False)
print(f"✓ Generated {len(inverter_df)} inverter metric records for {len(sites_df)} sites")

print("\n" + "="*60)
print("✅ Sample data generation complete!")
print("="*60)
print(f"Total sites: {len(sites_df)}")
print(f"Total generation records: {len(generation_df)}")
print(f"Total optimizer records: {len(optimizer_df)}")
print(f"Total inverter metric records: {len(inverter_df)}")
print("="*60)
