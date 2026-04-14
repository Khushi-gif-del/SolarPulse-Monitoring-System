# SolarPulse AI - Sample Data Generation Summary

## ✅ Step 6 Complete: Sample Data for All Sites

### **Data Generation Results:**

#### **📊 Generation Data**
- **Total Records**: 1,202 generation records
- **Sites Covered**: 15 sites
- **Time Period**: 90 days of daily data per site
- **Data Columns**: 
  - site_id
  - site_name
  - date
  - actual_generation_kwh
  - expected_generation_kwh
  - performance_ratio

#### **⚡ Optimizer Data**
- **Total Records**: 127,400 optimizer records
- **Sites Covered**: 15 sites
- **Time Period**: 7 days of hourly data per site
- **Data Columns**:
  - site_id
  - optimizer_id (Following 2:1 logic: "Inverter X String Y.Z")
  - date
  - generation_wh
  - voltage_v
  - current_a

#### **🔌 Inverter Metrics Data**
- **Total Records**: 1,550 inverter metric records
- **Sites Covered**: 15 sites
- **Time Period**: 30 days of daily data per site
- **Data Columns**:
  - site_id
  - inverter_id (Format: 7B148DFF-XB)
  - date
  - efficiency_percent
  - temperature_c
  - power_output_kw
  - status (Active/Warning)

### **Sites with Sample Data:**

1. **SE-2026-001** - SolarEdge Corporate HQ (150 kW)
2. **SE-2026-002** - SolarEdge Manufacturing Plant (250 kW)
3. **SE-2026-003** - SolarEdge R&D Center (85.5 kW)
4. **ABC123** - Stories Fashion Pvt. Ltd. (135 kW)
5. **SE-2026-008** - Jain Mission Hospital (150 kW)
6. **SE-2026-009** - Tech Park Bangalore (200 kW)
7. **SE-2026-010** - Green Valley School (75 kW)
8. **SE-2026-011** - Industrial Hub Chennai (300 kW)
9. **SE-2026-012** - Residential Complex Pune (120 kW)
10. **SE-2026-013** - Data Center Hyderabad (400 kW)
11. **SE-2026-014** - Shopping Mall Delhi (180 kW)
12. **SE-2026-015** - Agricultural Farm Coimbatore (95 kW)
13. **SE-2026-016** - IT Campus Kolkata (220 kW)
14. **SE-2026-017** - Manufacturing Unit Ahmedabad (280 kW)
15. **SE-2026-018** - Research Facility Jaipur (110 kW)

### **2:1 Optimizer Logic Implementation:**

- **String Configuration**: 2 strings per inverter
- **Panels per String**: 27 panels
- **Optimizers per String**: 14 optimizers (last optimizer handles 1 panel)
- **Optimizers per Inverter**: 28 optimizers (14 × 2)
- **Optimizer ID Format**: "Inverter X String Y.Z"
  - X = Inverter number
  - Y = String number (1 or 2)
  - Z = Optimizer number within string (1-14)

### **Data Quality Features:**

✅ **Realistic Generation Patterns**: Based on capacity and weather variations
✅ **Time-Based Optimizer Data**: Hourly data only during daylight hours (6 AM - 6 PM)
✅ **Performance Variation**: Random weather factors (0.7 - 1.3 multiplier)
✅ **Voltage Stability**: Around 38.5V with realistic variation (±2V)
✅ **Current Calculations**: Properly calculated from power and voltage
✅ **Inverter Efficiency**: Realistic range (95-99%)
✅ **Status Indicators**: Mostly Active with occasional Warning states

### **Data Files Generated:**

1. `data/generation_data.csv` - Daily generation data
2. `data/optimizer_data.csv` - Hourly optimizer performance data
3. `data/inverter_metrics.csv` - Daily inverter metrics

### **Usage:**

The sample data is now available for:
- **Site Insights Page**: Periodic AC Energy graphs
- **Optimizer Analysis Page**: Individual optimizer performance tracking
- **Panel Layout Page**: Visual representation with real data
- **Dashboard Page**: Fleet-wide performance metrics

### **Next Steps:**

All sites now have comprehensive sample data that can be used throughout the application. The data follows realistic patterns and the 2:1 optimizer logic as requested.

---

**Generated on**: April 11, 2026
**Total Sites**: 15 active sites
**Data Records**: 130,152 total records across all datasets
