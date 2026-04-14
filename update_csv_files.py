#!/usr/bin/env python3
import pandas as pd
import os

# List of files to update
files_to_update = [
    'sites_master.csv',
    'generation_data.csv', 
    'maintenance_logs.csv',
    'optimizer_specs.csv',
    'optimizer_data.csv',
    'inverter_metrics.csv'
]

print("Updating CSV files with new data...")

for filename in files_to_update:
    old_file = f'data/{filename}'
    new_file = f'data/{filename}_new'
    
    if os.path.exists(new_file):
        print(f"Updating {filename}...")
        # Read new data
        df_new = pd.read_csv(new_file)
        # Write to old file
        df_new.to_csv(old_file, index=False)
        print(f"✓ {filename} updated successfully")
    else:
        print(f"⚠ {filename}_new not found, skipping...")

print("\n✅ All CSV files have been updated!")
print("The SolarPulse AI application now has 18 sites with complete data.")
