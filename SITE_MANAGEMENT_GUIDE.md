# 📘 SolarPulse AI - Site Management Guide

## 🏭 How to Add New Sites

### Step 1: Prepare Site Data
Create a CSV file with the following columns:
- `site_id` - Unique identifier (e.g., "SITE-001")
- `site_name` - Display name (e.g., "Magcore Lamination Plant A")
- `capacity_kw` - System capacity in kilowatts (e.g., 489.30)
- `location` - Physical address or description
- `latitude` - GPS latitude coordinate
- `longitude` - GPS longitude coordinate
- `azimuth` - Panel azimuth angle in degrees (0-360)
- `tilt` - Panel tilt angle in degrees (0-90)
- `installed_date` - Installation date (YYYY-MM-DD format)
- `activation_status` - "Active", "Inactive", or "Maintenance"
- `account` - Associated account name
- `equipments` - Equipment list or notes

### Sample CSV Format:
```csv
site_id,site_name,capacity_kw,location,latitude,longitude,azimuth,tilt,installed_date,activation_status,account,equipments
SITE-001,Magcore Lamination Plant A,489.30,Industrial Zone A,40.7128,-74.0060,180,30,2026-02-07,Active,Magcore Corp,9 Inverters | 18 Strings
SITE-002,Solar Farm B,250.50,Rural Area B,34.0522,-118.2437,180,25,2026-01-15,Active,Green Energy Ltd,5 Inverters | 10 Strings
```

### Step 2: Upload Site Data
1. Go to **Sites Overview** page
2. Click on "➕ Add New Site" button
3. Upload your CSV file or enter data manually
4. Review and confirm the site details
5. Click "Save Site" to add to database

### Step 3: Add Optimizer Data (Optional)
For each site, you can upload optimizer-specific data:
- `optimizer_id` - Format: "OPT-001", "OPT-002", etc.
- `date` - Measurement date
- `generation_wh` - Energy generation in Watt-hours
- `voltage_v` - Voltage reading in Volts
- `site_id` - Associated site ID

### Sample Optimizer CSV:
```csv
site_id,date,optimizer_id,generation_wh,voltage_v
SITE-001,2026-04-01,OPT-001,4500,45.2
SITE-001,2026-04-01,OPT-002,4600,45.5
SITE-001,2026-04-02,OPT-001,4700,45.8
```

### Step 4: Verify Site Setup
After adding a site:
1. Navigate to **Site Insights** page
2. Select your new site from the sidebar
3. Verify that all sections display correctly:
   - Periodic AC Energy
   - Site Status
   - Site Commissioning
4. Check **Panel Layout** page for optimizer visualization

## 📊 Understanding System Calculations

### Panel-to-Optimizer Ratio (2:1)
- 1 optimizer manages 2 solar panels
- Example: 27 panels = 14 optimizers (rounded up)

### String Configuration
- Each string contains 27-30 panels
- Each inverter handles 2 strings
- Example: 9 inverters = 18 strings = 486-540 panels

### Capacity Calculation
- Typical panel: 540W (0.54 kW)
- Total capacity = Number of panels × 0.54 kW
- Example: 906 panels × 0.54 = 489.24 kWp

## 🔧 Troubleshooting

### Site Not Appearing
- Verify CSV format matches required columns
- Check that site_id is unique
- Ensure capacity_kw is a valid number

### No Data Display
- Upload generation_data.csv with matching site_id
- Verify date format is YYYY-MM-DD
- Check that numeric columns contain valid numbers

### Optimizer Data Issues
- Ensure optimizer_id format is "OPT-XXX"
- Verify site_id matches existing site
- Check that generation_wh and voltage_v are numeric

### Panel Layout Issues
- Verify optimizer count matches site capacity
- Check that strings are properly configured (27-30 panels each)
- Ensure 2:1 ratio (1 optimizer per 2 panels)

## 📱 Mobile Access
- Access from any mobile browser
- Scan QR code in Settings page
- Responsive design optimized for all screen sizes
- All features available on mobile

## 🔐 Security Notes
- Keep your login credentials secure
- Use strong passwords
- Don't share your account with others
- Logout when done, especially on shared devices

## 🆘 Support
For technical support or questions:
- Check the documentation in `ZOOMABLE_LAYOUT_GUIDE.md`
- Review error messages in the application
- Contact your system administrator

## 📈 Data Management Best Practices

### Regular Maintenance
- Update site information when equipment changes
- Upload new data regularly for accurate monitoring
- Review alerts and warnings promptly
- Keep backup copies of your CSV files

### Performance Optimization
- Use Chrome or Firefox for best experience
- Clear browser cache periodically
- Ensure stable internet connection
- Close unused browser tabs

---

*Last Updated: April 2026*  
*SolarPulse AI v2.0*  
*Enterprise Solar Monitoring Platform*
