# SolarPulse AI - Guide for Adding New Sites

## 📚 How to Enter New Sites

This guide will teach you how to add new solar installation sites to the SolarPulse AI application.

---

## 📋 **Overview**

Adding a new site involves three main steps:
1. **Add site information** to `sites_master.csv`
2. **Generate sample data** for the new site
3. **Verify the site appears** in the application

---

## 🎯 **Step 1: Add Site Information to sites_master.csv**

### **File Location:**
```
c:\Users\USER\Documents\SolarPulse_AI\data\sites_master.csv
```

### **CSV Structure:**
The `sites_master.csv` file contains the following columns:

| Column | Description | Example | Required |
|--------|-------------|---------|----------|
| site_id | Unique site identifier | SE-2026-019 | Yes |
| site_name | Name of the installation | New Solar Farm | Yes |
| capacity_kw | System capacity in kW | 250.0 | Yes |
| location | Geographic location | Mumbai, India | Yes |
| latitude | GPS latitude | 19.0760 | Yes |
| longitude | GPS longitude | 72.8777 | Yes |
| azimuth | Panel azimuth angle (degrees) | 180 | Yes |
| tilt | Panel tilt angle (degrees) | 15 | Yes |
| installed_date | Installation date | 2026-04-11 | Yes |
| activation_status | Active/Inactive | Active | Yes |
| account | Account type | Primary | Yes |
| equipments | Equipment description | Inverter + Optimizers | Yes |

### **Example Entry:**

```csv
SE-2026-019,New Solar Farm,250.0,"Mumbai, India",19.0760,72.8777,180,15,2026-04-11,Active,Primary,SolarEdge Inverter + Optimizers
```

### **How to Add a New Site:**

#### **Method 1: Using Excel/Spreadsheet Software**

1. **Open the CSV file:**
   - Right-click on `data/sites_master.csv`
   - Open with Excel, Google Sheets, or any spreadsheet software

2. **Add a new row:**
   - Go to the last empty row
   - Fill in all required columns
   - Save the file as CSV format

3. **Example:**
   ```
   site_id: SE-2026-019
   site_name: New Solar Farm
   capacity_kw: 250.0
   location: Mumbai, India
   latitude: 19.0760
   longitude: 72.8777
   azimuth: 180
   tilt: 15
   installed_date: 2026-04-11
   activation_status: Active
   account: Primary
   equipments: SolarEdge Inverter + Optimizers
   ```

#### **Method 2: Using Text Editor**

1. **Open the CSV file:**
   - Right-click on `data/sites_master.csv`
   - Open with Notepad, Notepad++, or any text editor

2. **Add a new line:**
   - Go to the end of the file
   - Add a new line with comma-separated values
   - Save the file

3. **Example:**
   ```
   SE-2026-019,New Solar Farm,250.0,"Mumbai, India",19.0760,72.8777,180,15,2026-04-11,Active,Primary,SolarEdge Inverter + Optimizers
   ```

#### **Method 3: Using Python Script**

Create a Python script to add sites programmatically:

```python
import pandas as pd

# Load existing sites
sites_df = pd.read_csv('data/sites_master.csv')

# Add new site
new_site = {
    'site_id': 'SE-2026-019',
    'site_name': 'New Solar Farm',
    'capacity_kw': 250.0,
    'location': 'Mumbai, India',
    'latitude': 19.0760,
    'longitude': 72.8777,
    'azimuth': 180,
    'tilt': 15,
    'installed_date': '2026-04-11',
    'activation_status': 'Active',
    'account': 'Primary',
    'equipments': 'SolarEdge Inverter + Optimizers'
}

# Append new site
sites_df = pd.concat([sites_df, pd.DataFrame([new_site])], ignore_index=True)

# Save to CSV
sites_df.to_csv('data/sites_master.csv', index=False)

print("✅ New site added successfully!")
```

### **Site ID Naming Convention:**

**Format:** `SE-YYYY-XXX`

- **SE**: SolarEdge (or your company code)
- **YYYY**: Year of installation
- **XXX**: Sequential number (001, 002, 003, etc.)

**Examples:**
- SE-2026-019
- SE-2026-020
- SE-2026-021

---

## 🎯 **Step 2: Generate Sample Data for the New Site**

After adding the site information, you need to generate sample data for:
- **Generation data** (daily generation records)
- **Optimizer data** (hourly optimizer performance)
- **Inverter metrics** (daily inverter performance)

### **Using the Sample Data Generator:**

We've already created a script that generates data for all sites. Run it again to include your new site:

```bash
cd c:\Users\USER\Documents\SolarPulse_AI
python generate_sample_data.py
```

This will automatically:
- Detect the new site in `sites_master.csv`
- Generate 90 days of generation data
- Generate 7 days of hourly optimizer data
- Generate 30 days of inverter metrics
- Follow the 2:1 optimizer logic

### **Manual Data Generation (Optional):**

If you want to add data manually, here's the format:

#### **Generation Data Format (data/generation_data.csv):**

```csv
site_id,site_name,date,actual_generation_kwh,expected_generation_kwh,performance_ratio
SE-2026-019,New Solar Farm,2026-04-11,1250.0,1250.0,1.0
SE-2026-019,New Solar Farm,2026-04-12,1180.0,1250.0,0.944
SE-2026-019,New Solar Farm,2026-04-13,1300.0,1250.0,1.04
```

#### **Optimizer Data Format (data/optimizer_data.csv):**

```csv
site_id,optimizer_id,date,generation_wh,voltage_v,current_a
SE-2026-019,Inverter 1 String 1.1,2026-04-11 06:00:00,124.97,38.29,3.26
SE-2026-019,Inverter 1 String 1.2,2026-04-11 06:00:00,136.62,36.79,3.71
```

#### **Inverter Metrics Format (data/inverter_metrics.csv):**

```csv
site_id,inverter_id,date,efficiency_percent,temperature_c,power_output_kw,status
SE-2026-019,7B148DFF-1B,2026-04-11,95.19,46.5,49.05,Active
SE-2026-019,7B148DFF-2B,2026-04-11,97.33,38.6,44.92,Active
```

---

## 🎯 **Step 3: Verify the New Site**

### **Restart the Application:**

1. **Stop the current Streamlit instance** (if running)
2. **Start the application again:**
```bash
streamlit run app.py
```

### **Check the Application:**

1. **Login to the application**
2. **Navigate to Dashboard**
3. **Look for your new site** in the sites table
4. **Select the new site** from the sidebar dropdown
5. **Verify data appears** in Site Insights, Optimizer Analysis, and Panel Layout

---

## 📊 **Site Information Details**

### **Capacity (capacity_kw):**
- **Definition**: Total system capacity in kilowatts
- **How to calculate**: (Number of panels × Panel wattage) / 1000
- **Example**: 500 panels × 550W = 275,000W = 275 kW

### **Location:**
- **Format**: "City, State/Region, Country"
- **Example**: "Mumbai, India" or "Austin, TX, USA"

### **Latitude & Longitude:**
- **How to find**: Use Google Maps
  - Search for your location
  - Right-click on the location
  - Copy the coordinates
- **Format**: Decimal degrees (e.g., 19.0760, 72.8777)

### **Azimuth:**
- **Definition**: Direction panels face (0-360 degrees)
- **Common values:**
  - 0° = North
  - 90° = East
  - 180° = South (most common in Northern Hemisphere)
  - 270° = West
- **Example**: 180 (South-facing)

### **Tilt:**
- **Definition**: Angle of panels from horizontal (0-90 degrees)
- **Common values:**
  - 0° = Flat (horizontal)
  - 15-30° = Typical roof tilt
  - Latitude = Optimal for fixed installations
- **Example**: 15 degrees

### **Installed Date:**
- **Format**: YYYY-MM-DD
- **Example**: 2026-04-11

### **Activation Status:**
- **Options**: Active or Inactive
- **Use Active** if the site is operational
- **Use Inactive** if the site is under construction

### **Account:**
- **Options**: Primary or Secondary
- **Use Primary** for main installations

### **Equipments:**
- **Format**: Text description
- **Example**: "SolarEdge Inverter + Optimizers"

---

## 🎯 **2:1 Optimizer Logic for New Sites**

When adding a new site, the data generator automatically follows the 2:1 optimizer logic:

### **Configuration:**
- **2 strings** per inverter
- **27 panels** per string
- **14 optimizers** per string (13 handle 2 panels, 1 handles 1 panel)
- **28 optimizers** per inverter (14 × 2)

### **Optimizer ID Format:**
- `Inverter 1 String 1.1` → First optimizer, first string
- `Inverter 1 String 1.14` → Last optimizer, first string
- `Inverter 1 String 2.1` → First optimizer, second string

### **Number of Inverters:**
- Automatically calculated based on capacity
- Formula: `max(1, int(capacity_kw / 50))`
- Example: 250 kW site = 5 inverters

---

## 📝 **Complete Example: Adding a New Site**

### **Scenario:**
You want to add a new 300 kW solar installation in Bangalore, India.

### **Step 1: Add to sites_master.csv**

Open `data/sites_master.csv` and add this line:

```csv
SE-2026-019,Bangalore Tech Park,300.0,"Bangalore, India",12.9716,77.5946,180,20,2026-04-11,Active,Primary,SolarEdge Inverter + Optimizers
```

### **Step 2: Generate Data**

Run the data generator:

```bash
python generate_sample_data.py
```

**Output:**
```
Generating generation data for all sites...
✓ Generated 1292 generation records for 16 sites

Generating optimizer data for all sites...
✓ Generated 135840 optimizer records for 16 sites

Generating inverter metrics data for all sites...
✓ Generated 1670 inverter metric records for 16 sites

✅ Sample data generation complete!
```

### **Step 3: Verify**

1. Restart the application
2. Login
3. Navigate to Dashboard
4. Look for "Bangalore Tech Park" in the sites table
5. Select it from the sidebar
6. Verify data appears in all pages

---

## 🎯 **Best Practices**

### **Site ID:**
- Use sequential numbering
- Include year in ID
- Keep IDs unique
- Follow naming convention

### **Location:**
- Use accurate coordinates
- Include city and country
- Use standard naming

### **Capacity:**
- Calculate accurately
- Use decimal points for precision
- Include all panels in calculation

### **Date Format:**
- Always use YYYY-MM-DD
- Use actual installation date
- Ensure date is not in the future

### **Data Generation:**
- Always generate data after adding site
- Run the generator script
- Verify data appears correctly

---

## 🔧 **Troubleshooting**

### **Issue: New site doesn't appear in application**

**Solution:**
1. Check if CSV file was saved correctly
2. Verify no syntax errors in CSV
3. Restart the Streamlit application
4. Clear browser cache

### **Issue: Data not generated for new site**

**Solution:**
1. Ensure site was added to sites_master.csv
2. Run generate_sample_data.py again
3. Check for errors in the script output
4. Verify CSV files are not corrupted

### **Issue: Site appears but no data**

**Solution:**
1. Check if data files were updated
2. Verify site_id matches in all files
3. Check data generation script output
4. Regenerate data if needed

### **Issue: Invalid CSV format**

**Solution:**
1. Ensure all columns are present
2. Use commas as separators
3. Quote text with spaces
4. Remove extra spaces

---

## 📋 **Quick Reference: Adding a New Site**

### **1. Edit sites_master.csv:**
```csv
SE-2026-019,New Site Name,Capacity,"Location, Country",Lat,Long,Azimuth,Tilt,Date,Status,Account,Equipment
```

### **2. Run data generator:**
```bash
python generate_sample_data.py
```

### **3. Restart application:**
```bash
streamlit run app.py
```

### **4. Verify in app:**
- Check Dashboard
- Select from sidebar
- View Site Insights
- Check Optimizer Analysis
- View Panel Layout

---

## 🎉 **You're Ready to Add New Sites!**

Follow this guide to add as many sites as you need to the SolarPulse AI application. The system will automatically:

- Generate realistic sample data
- Follow the 2:1 optimizer logic
- Display data in all pages
- Maintain consistent formatting

---

**Last Updated**: April 11, 2026
**Version**: 2.0
