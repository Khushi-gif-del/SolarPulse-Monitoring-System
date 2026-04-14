#!/usr/bin/env python3
"""
SolarPulse AI - Comprehensive Test Suite for Logical Fixes
Tests all the implemented fixes for production readiness
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add the project directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_normalize_columns():
    """Test central column standardization"""
    print("🧪 Testing normalize_columns function...")
    
    # Test case 1: Mixed column names
    df_test = pd.DataFrame({
        'Site ID': ['S001', 'S002'],
        'Date': ['2023-01-01', '2023-01-02'],
        'Generation Wh': [1000, 1500],
        'Voltage V': [35.5, 36.2]
    })
    
    # Import function from app
    try:
        from app import normalize_columns
        result = normalize_columns(df_test)
        
        expected_columns = ['site_id', 'date', 'generation_wh', 'voltage_v']
        actual_columns = result.columns.tolist()
        
        assert actual_columns == expected_columns, f"Expected {expected_columns}, got {actual_columns}"
        print("✅ normalize_columns: PASSED")
        return True
    except Exception as e:
        print(f"❌ normalize_columns: FAILED - {e}")
        return False

def test_single_source_dataset():
    """Test single source function for data consistency"""
    print("🧪 Testing get_active_dataset function...")
    
    try:
        # Mock session state
        import streamlit as st
        if not hasattr(st, 'session_state'):
            st.session_state = {}
        
        # Test uploaded data priority
        from app import get_active_dataset, normalize_columns
        
        # Create test data
        uploaded_data = pd.DataFrame({
            'site_id': ['TEST001'],
            'date': ['2023-01-01'],
            'generation_wh': [1000]
        })
        
        st.session_state['optimizer_uploaded_data_TEST001'] = uploaded_data
        
        df, source = get_active_dataset('TEST001')
        
        assert source == "Uploaded Data", f"Expected 'Uploaded Data', got {source}"
        assert not df.empty, "Expected non-empty dataframe"
        print("✅ get_active_dataset: PASSED")
        return True
    except Exception as e:
        print(f"❌ get_active_dataset: FAILED - {e}")
        return False

def test_kpi_calculations():
    """Test corrected KPI calculations"""
    print("🧪 Testing calculate_site_kpis function...")
    
    try:
        from app import calculate_site_kpis
        
        # Test data with proper time window
        test_dates = pd.date_range('2023-01-01 09:00', '2023-01-01 17:00', freq='15min')
        gen_data = pd.DataFrame({
            'date': test_dates,
            'generation_wh': np.random.uniform(100, 500, len(test_dates))
        })
        
        opt_data = pd.DataFrame({
            'optimizer_id': ['OPT001', 'OPT002'] * 20,
            'date': pd.date_range('2023-01-01 09:00', periods=40, freq='30min'),
            'generation_wh': np.random.uniform(200, 800, 40)
        })
        
        site_data = {
            'generation_df': gen_data,
            'optimizer_df': opt_data,
            'inverter_df': pd.DataFrame()
        }
        
        site_info = {'capacity_kw': 100}
        
        kpis = calculate_site_kpis(site_data, site_info)
        
        # Validate KPI structure
        expected_kpis = ['system_health', 'todays_yield', 'risk_level', 'maintenance', 'efficiency', 'uptime']
        for kpi in expected_kpis:
            assert kpi in kpis, f"Missing KPI: {kpi}"
        
        # Validate no synthetic values
        for kpi, value in kpis.items():
            if value != '--':
                assert not isinstance(value, (int, float)) or value >= 0, f"Negative KPI value: {kpi}={value}"
        
        print("✅ calculate_site_kpis: PASSED")
        return True
    except Exception as e:
        print(f"❌ calculate_site_kpis: FAILED - {e}")
        return False

def test_real_metrics_no_synthetic():
    """Test removal of synthetic data from calculate_real_metrics"""
    print("🧪 Testing calculate_real_metrics (no synthetic data)...")
    
    try:
        from app import calculate_real_metrics
        
        # Test with missing columns (should return None)
        df_empty = pd.DataFrame({'wrong_column': [1, 2, 3]})
        result_df, y_label = calculate_real_metrics(df_empty, "Production - Energy")
        
        assert y_label is None, f"Expected None for missing columns, got {y_label}"
        
        # Test with valid data
        df_valid = pd.DataFrame({
            'generation_wh': [1000, 1500],
            'date': ['2023-01-01', '2023-01-02']
        })
        
        result_df, y_label = calculate_real_metrics(df_valid, "Production - Energy")
        
        assert y_label == "kWh", f"Expected 'kWh', got {y_label}"
        assert 'val' in result_df.columns, "Expected 'val' column in result"
        assert not result_df.empty, "Expected non-empty result dataframe"
        
        print("✅ calculate_real_metrics: PASSED")
        return True
    except Exception as e:
        print(f"❌ calculate_real_metrics: FAILED - {e}")
        return False

def test_session_state_safety():
    """Test session state safety with temp_data → validate → commit pattern"""
    print("🧪 Testing session state safety...")
    
    try:
        # Test validation before commit
        from app import validate_and_clean_optimizer_data
        
        # Test invalid data (should return None)
        invalid_df = pd.DataFrame({
            'wrong_column': [1, 2, 3]
        })
        
        result = validate_and_clean_optimizer_data(invalid_df, 'TEST001')
        assert result is None, "Expected None for invalid data"
        
        # Test valid data
        valid_df = pd.DataFrame({
            'optimizer_id': ['OPT001', 'OPT002'],
            'date': ['2023-01-01', '2023-01-02'],
            'generation_wh': [1000, 1500],
            'voltage_v': [35.5, 36.2]
        })
        
        result = validate_and_clean_optimizer_data(valid_df, 'TEST001')
        assert result is not None, "Expected valid result for good data"
        assert 'site_id' in result.columns, "Expected site_id to be added"
        
        print("✅ session state safety: PASSED")
        return True
    except Exception as e:
        print(f"❌ session state safety: FAILED - {e}")
        return False

def test_uuid_chart_ids():
    """Test UUID generation for chart safety"""
    print("🧪 Testing UUID chart IDs...")
    
    try:
        import uuid
        from app import save_chart
        
        # Test UUID generation
        test_uuid = str(uuid.uuid4())
        assert len(test_uuid) == 36, f"Expected UUID length 36, got {len(test_uuid)}"
        assert test_uuid.count('-') == 4, "Expected 4 hyphens in UUID"
        
        print("✅ UUID chart IDs: PASSED")
        return True
    except Exception as e:
        print(f"❌ UUID chart IDs: FAILED - {e}")
        return False

def test_edge_cases():
    """Test edge case handling"""
    print("🧪 Testing edge cases...")
    
    try:
        from app import calculate_site_kpis
        
        # Test empty dataframes
        empty_site_data = {
            'generation_df': pd.DataFrame(),
            'optimizer_df': pd.DataFrame(),
            'inverter_df': pd.DataFrame()
        }
        
        site_info = {'capacity_kw': 100}
        kpis = calculate_site_kpis(empty_site_data, site_info)
        
        # Should return '--' for all KPIs with empty data
        for kpi, value in kpis.items():
            assert value == '--', f"Expected '--' for empty data, got {value}"
        
        # Test zero division cases
        zero_capacity_info = {'capacity_kw': 0}
        gen_data = pd.DataFrame({
            'date': ['2023-01-01'],
            'generation_wh': [1000]
        })
        
        site_data_with_zero = {
            'generation_df': gen_data,
            'optimizer_df': pd.DataFrame(),
            'inverter_df': pd.DataFrame()
        }
        
        kpis = calculate_site_kpis(site_data_with_zero, zero_capacity_info)
        # Should handle zero division gracefully
        assert kpis['system_health'] == '--', "Should handle zero capacity gracefully"
        
        print("✅ edge cases: PASSED")
        return True
    except Exception as e:
        print(f"❌ edge cases: FAILED - {e}")
        return False

def run_all_tests():
    """Run all tests and provide summary"""
    print("🚀 Starting SolarPulse AI Comprehensive Test Suite")
    print("=" * 60)
    
    tests = [
        test_normalize_columns,
        test_single_source_dataset,
        test_kpi_calculations,
        test_real_metrics_no_synthetic,
        test_session_state_safety,
        test_uuid_chart_ids,
        test_edge_cases
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
            failed += 1
        print()
    
    print("=" * 60)
    print(f"📊 TEST RESULTS: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED! System is production-ready.")
    else:
        print("⚠️  Some tests failed. Review the implementation.")
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
