# 📤 Optimizer Data Upload Guide

## Where to Upload Optimizer Data

You have **two main locations** to upload optimizer data in your SolarPulse application:

### 1. **New Site Registration** (Primary Method)
**Location:** When adding a new site → "📋 Site Calibration & Data Analysis" page

**Steps:**
1. Click **"➕ Add New Site"** in the fleet overview
2. Fill in the site details (name, location, capacity, etc.)
3. Click **"Finalize & Register Site"**
4. You'll be taken to the **"📋 Site Calibration & Data Analysis"** page
5. In **Step 2: Optimizer Data Upload**, click **"Upload Optimizer Data Excel"**
6. Select your Excel file with optimizer data

**File Format Required:**
- Excel file (.xlsx or .xls)
- Required columns: `optimizer_id`, `date`, `generation_wh`, `voltage_v`
- Optional: `current_a` (will default to 38.5V if missing)

### 2. **Existing Sites** (For Analysis)
**Location:** Site Detail Page → Performance Tab → Optimizer Analysis

**Steps:**
1. Navigate to any existing site in your fleet
2. Go to the **"📊 Performance"** tab
3. Scroll down to **"Optimizer Analysis"** section
4. Check **"🔍 Show Detailed Optimizer Analysis"** to see the comprehensive analysis
5. The analysis uses data from `data/optimizer_data.csv`

## 📋 Expected Data Structure

Your optimizer data should have these columns:

| Column | Description | Example |
|--------|-------------|---------|
| `site_id` | Site identifier | "S-2026-001" |
| `optimizer_id` | Unique optimizer identifier | "String 1.1", "OPT-001" |
| `date` | Date of measurement | "2024-03-01" |
| `generation_wh` | Energy generated in watt-hours | 5441 |
| `voltage_v` | Voltage measurement in volts | 38.5 |
| `current_a` | Current measurement in amperes | 12.1 |

## 📥 Sample Data Format

```csv
site_id,optimizer_id,date,generation_wh,voltage_v,current_a
S-2026-001,String 1.1,2024-03-01,5441,38.5,12.1
S-2026-001,String 1.2,2024-03-01,5393,38.2,12.0
S-2026-001,String 1.3,2024-03-01,5460,38.7,12.2
```

## 🔄 Data File Locations

- **Main optimizer data:** `data/optimizer_data.csv`
- **Optimizer specifications:** `data/optimizer_specs.csv`
- **Template download:** Available in the sidebar during site setup

## 🎯 What Happens After Upload

1. **Data Processing:** The system parses your Excel file
2. **Metric Calculation:** Calculates performance ratios, efficiency scores
3. **Database Storage:** Saves data to `data/generation_data.csv`
4. **Analysis Ready:** Makes data available for the optimizer analysis dashboard

## 🚀 Quick Start

1. **For new sites:** Use the site registration flow (recommended)
2. **For existing sites:** Ensure your data is in `data/optimizer_data.csv`
3. **Access analysis:** Go to any site → Performance tab → Check "Detailed Optimizer Analysis"

The optimizer analysis will then provide:
- System overview and performance metrics
- Individual optimizer performance tracking
- Anomaly detection for underperforming units
- Professional charts and visualizations
- Export capabilities for reports