# CSV Files to Replace - 10 New Sites Added

## Files Created with New Data:

### 1. sites_master_new.csv
- **Original sites**: 5 sites
- **New sites**: 10 additional sites
- **Total sites**: 18 sites
- **New site IDs**: SE-2026-009 through SE-2026-018
- **Locations**: Bangalore, Mysore, Chennai, Pune, Hyderabad, Delhi, Coimbatore, Kolkata, Ahmedabad, Jaipur

### 2. generation_data_new.csv
- **Contains**: Daily generation data for all 18 sites
- **Date range**: March 2024 - October 2024
- **Columns**: site_id, site_name, date, actual_generation_kwh, expected_generation_kwh, performance_ratio
- **Records**: ~300+ records covering all sites

### 3. maintenance_logs_new.csv
- **Contains**: Maintenance records for all 18 sites
- **Types**: Installation, Inspection, Cleaning
- **Columns**: site_id, date, maintenance_type, description, cost, technician
- **Records**: 54 records (3 per site)

### 4. optimizer_specs_new.csv
- **Contains**: Optimizer specifications for all sites
- **Total optimizers**: 54 optimizers (3 per site)
- **Columns**: optimizer_id, model, max_input_voltage, max_output_voltage, max_input_current, max_output_current, efficiency, temperature_range, warranty_years
- **Model**: P509 for all optimizers

### 5. optimizer_data_new.csv
- **Contains**: Hourly optimizer performance data
- **Date range**: Sample data from March-September 2024
- **Columns**: site_id, optimizer_id, date, generation_wh, voltage_v, current_a, temperature_c, efficiency_percent, status
- **Records**: ~200+ records across all sites

### 6. inverter_metrics_new.csv
- **Contains**: Hourly inverter performance data
- **Date range**: Sample data from March-September 2024
- **Columns**: site_id, site_name, date, power_kw, voltage, current, temperature, efficiency
- **Records**: ~200+ records across all sites

## Replacement Instructions:

1. **Backup existing files** (optional):
   ```bash
   cp data/sites_master.csv data/sites_master_backup.csv
   cp data/generation_data.csv data/generation_data_backup.csv
   cp data/maintenance_logs.csv data/maintenance_logs_backup.csv
   cp data/optimizer_specs.csv data/optimizer_specs_backup.csv
   cp data/optimizer_data.csv data/optimizer_data_backup.csv
   cp data/inverter_metrics.csv data/inverter_metrics_backup.csv
   ```

2. **Replace files**:
   ```bash
   cp data/sites_master_new.csv data/sites_master.csv
   cp data/generation_data_new.csv data/generation_data.csv
   cp data/maintenance_logs_new.csv data/maintenance_logs.csv
   cp data/optimizer_specs_new.csv data/optimizer_specs.csv
   cp data/optimizer_data_new.csv data/optimizer_data.csv
   cp data/inverter_metrics_new.csv data/inverter_metrics.csv
   ```

## New Sites Summary:

| Site ID | Site Name | Capacity (kW) | Location | Status |
|---------|-----------|----------------|----------|---------|
| SE-2026-009 | Tech Park Bangalore | 200.0 | Bangalore | Active |
| SE-2026-010 | Green Valley School | 75.0 | Mysore | Active |
| SE-2026-011 | Industrial Hub Chennai | 300.0 | Chennai | Active |
| SE-2026-012 | Residential Complex Pune | 120.0 | Pune | Active |
| SE-2026-013 | Data Center Hyderabad | 400.0 | Hyderabad | Active |
| SE-2026-014 | Shopping Mall Delhi | 180.0 | Delhi | Active |
| SE-2026-015 | Agricultural Farm Coimbatore | 95.0 | Coimbatore | Active |
| SE-2026-016 | IT Campus Kolkata | 220.0 | Kolkata | Active |
| SE-2026-017 | Manufacturing Unit Ahmedabad | 280.0 | Ahmedabad | Active |
| SE-2026-018 | Research Facility Jaipur | 110.0 | Jaipur | Active |

## Data Characteristics:

- **Random but realistic**: All data values are randomly generated but within realistic ranges
- **Consistent patterns**: Performance ratios, efficiency values, and generation patterns follow realistic solar generation behavior
- **Complete coverage**: Each new site has comprehensive data across all CSV files
- **Proper relationships**: Data relationships between files are maintained (site IDs match, etc.)

## Ready to Run:

After replacing the CSV files, the SolarPulse AI application will have:
- 18 total sites (5 original + 10 new)
- Complete dataset for all sites
- Realistic performance data
- Proper maintenance records
- Full optimizer and inverter metrics

The application is ready to run with the expanded dataset!
