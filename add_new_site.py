"""
User-friendly script to add a new site to SolarPulse AI.
This script guides you through adding a new site and automatically generates sample data.
"""

import pandas as pd
from datetime import datetime
import os

def get_next_site_id():
    """Generate the next available site ID."""
    try:
        sites_df = pd.read_csv('data/sites_master.csv')
        if not sites_df.empty:
            # Get the highest site number
            max_id = 0
            for site_id in sites_df['site_id']:
                if 'SE-2026-' in str(site_id):
                    try:
                        num = int(str(site_id).split('-')[-1])
                        if num > max_id:
                            max_id = num
                    except:
                        pass
            next_num = max_id + 1
        else:
            next_num = 1
    except:
        next_num = 1
    
    return f"SE-2026-{next_num:03d}"

def get_coordinates(location):
    """
    Get approximate coordinates for common cities.
    Returns (latitude, longitude) tuple.
    """
    coordinates = {
        'mumbai': (19.0760, 72.8777),
        'bangalore': (12.9716, 77.5946),
        'delhi': (28.6139, 77.2090),
        'chennai': (13.0827, 80.2707),
        'kolkata': (22.5726, 88.3639),
        'hyderabad': (17.3850, 78.4867),
        'pune': (18.5204, 73.8567),
        'ahmedabad': (23.0225, 72.5714),
        'jaipur': (26.9124, 75.7873),
        'coimbatore': (11.0168, 76.9558),
        'mysore': (12.2958, 76.6394),
        'chikkaballapura': (13.4063, 77.7251),
        'bidadi': (12.9716, 77.5946),
        'petah tikva': (32.0853, 34.8516),
        'austin': (30.2672, -97.7431),
        'berlin': (52.52, 13.405),
    }
    
    location_lower = location.lower()
    for city, coords in coordinates.items():
        if city in location_lower:
            return coords
    
    return None, None

def add_new_site():
    """Interactive script to add a new site."""
    
    print("="*60)
    print("🌞 SolarPulse AI - Add New Site")
    print("="*60)
    print()
    
    # Generate site ID
    site_id = get_next_site_id()
    print(f"📋 Site ID: {site_id}")
    print()
    
    # Get site information
    print("Please enter the following information:")
    print("-" * 60)
    
    site_name = input("Site Name: ").strip()
    while not site_name:
        print("❌ Site name is required!")
        site_name = input("Site Name: ").strip()
    
    capacity_kw = input("System Capacity (kW): ").strip()
    while not capacity_kw or not capacity_kw.replace('.', '').isdigit():
        print("❌ Please enter a valid number!")
        capacity_kw = input("System Capacity (kW): ").strip()
    capacity_kw = float(capacity_kw)
    
    location = input("Location (e.g., 'Mumbai, India'): ").strip()
    while not location:
        print("❌ Location is required!")
        location = input("Location (e.g., 'Mumbai, India'): ").strip()
    
    # Try to get coordinates automatically
    lat, long = get_coordinates(location)
    if lat and long:
        print(f"✅ Found coordinates for {location}: {lat}, {long}")
        use_auto = input("Use these coordinates? (Y/n): ").strip().lower()
        if use_auto != 'n':
            latitude = lat
            longitude = long
        else:
            latitude = input("Latitude: ").strip()
            longitude = input("Longitude: ").strip()
    else:
        print("⚠️ Coordinates not found in database")
        latitude = input("Latitude: ").strip()
        longitude = input("Longitude: ").strip()
    
    # Get default values with option to change
    print("\nDefault values (press Enter to accept):")
    azimuth = input(f"Azimuth [180]: ").strip()
    azimuth = int(azimuth) if azimuth else 180
    
    tilt = input(f"Tilt [15]: ").strip()
    tilt = int(tilt) if tilt else 15
    
    installed_date = input(f"Installed Date [{datetime.now().strftime('%Y-%m-%d')}]: ").strip()
    installed_date = installed_date if installed_date else datetime.now().strftime('%Y-%m-%d')
    
    activation_status = input(f"Activation Status [Active]: ").strip()
    activation_status = activation_status if activation_status else "Active"
    
    account = input(f"Account [Primary]: ").strip()
    account = account if account else "Primary"
    
    equipments = input(f"Equipment Description [SolarEdge Inverter + Optimizers]: ").strip()
    equipments = equipments if equipments else "SolarEdge Inverter + Optimizers"
    
    # Create new site dictionary
    new_site = {
        'site_id': site_id,
        'site_name': site_name,
        'capacity_kw': capacity_kw,
        'location': location,
        'latitude': float(latitude),
        'longitude': float(longitude),
        'azimuth': azimuth,
        'tilt': tilt,
        'installed_date': installed_date,
        'activation_status': activation_status,
        'account': account,
        'equipments': equipments
    }
    
    # Display summary
    print("\n" + "="*60)
    print("📋 Site Summary:")
    print("="*60)
    for key, value in new_site.items():
        print(f"{key:20s}: {value}")
    print("="*60)
    
    # Confirm
    confirm = input("\n✅ Add this site? (Y/n): ").strip().lower()
    if confirm == 'n':
        print("❌ Site not added.")
        return
    
    # Load existing sites
    try:
        sites_df = pd.read_csv('data/sites_master.csv')
    except:
        sites_df = pd.DataFrame(columns=[
            'site_id', 'site_name', 'capacity_kw', 'location',
            'latitude', 'longitude', 'azimuth', 'tilt',
            'installed_date', 'activation_status', 'account', 'equipments'
        ])
    
    # Add new site
    sites_df = pd.concat([sites_df, pd.DataFrame([new_site])], ignore_index=True)
    
    # Save to CSV
    sites_df.to_csv('data/sites_master.csv', index=False)
    
    print(f"\n✅ Site '{site_name}' added successfully!")
    print(f"📋 Site ID: {site_id}")
    print(f"💾 Saved to: data/sites_master.csv")
    print()
    
    # Ask if user wants to generate data
    generate_data = input("📊 Generate sample data for this site? (Y/n): ").strip().lower()
    if generate_data != 'n':
        print("\n🔄 Generating sample data...")
        print("   Please run: python generate_sample_data.py")
        print("   This will generate data for all sites including the new one.")
    else:
        print("\n⚠️ Remember to run 'python generate_sample_data.py' to generate data.")
    
    print("\n" + "="*60)
    print("🎉 Done! Restart the application to see the new site.")
    print("="*60)

if __name__ == "__main__":
    try:
        add_new_site()
    except KeyboardInterrupt:
        print("\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        print("Please check your inputs and try again.")
