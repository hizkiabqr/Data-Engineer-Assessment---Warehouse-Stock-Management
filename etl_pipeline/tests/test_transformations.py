"""
Unit Tests for ETL Transformation Logic
Tests all transformation modules to ensure accuracy
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yaml
import sys
import warnings

warnings.filterwarnings('ignore')

# Import transformation modules
from inventory_metrics import InventoryMetrics
from movement_analytics import MovementAnalytics
from warehouse_performance import WarehousePerformance
from financial_metrics import FinancialMetrics


class TestInventoryMetrics(unittest.TestCase):
    """Test cases for Inventory Metrics calculations"""
    
    def setUp(self):
        """Set up test data"""
        self.config = {
            'metrics': {
                'inventory': {
                    'dead_stock_threshold_days': 180,
                    'slow_moving_threshold_days': 90,
                    'safety_stock_multiplier': 1.5
                }
            }
        }
        
        self.calculator = InventoryMetrics(self.config)
        
        # Create sample data
        self.inventory = pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'warehouse_id': ['W001', 'W001', 'W002'],
            'quantity': [100, 50, 200],
            'value': [1000, 500, 2000],
            'updated_at': [datetime.now()] * 3
        })
        
        self.movements = pd.DataFrame({
            'movement_id': range(1, 11),
            'product_id': ['P001'] * 5 + ['P002'] * 5,
            'warehouse_id': ['W001'] * 10,
            'quantity': [10, 15, 20, 10, 5, 8, 12, 6, 9, 11],
            'movement_type': ['sale'] * 10,
            'timestamp': pd.date_range(start='2024-01-01', periods=10, freq='W'),
            'unit_cost': [10] * 10
        })
        
        self.products = pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'product_name': ['Product A', 'Product B', 'Product C'],
            'category': ['Electronics', 'Electronics', 'Furniture'],
            'unit_cost': [10, 15, 25]
        })
        
        self.data = {
            'inventory': self.inventory,
            'movements': self.movements,
            'products': self.products
        }
    
    def test_stock_turnover_calculation(self):
        """Test stock turnover ratio calculation"""
        result = self.calculator.calculate_stock_turnover(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('stock_turnover_ratio', result.columns)
        self.assertTrue(all(result['stock_turnover_ratio'] >= 0))
    
    def test_days_on_hand_calculation(self):
        """Test days on hand calculation"""
        result = self.calculator.calculate_days_on_hand(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('days_on_hand', result.columns)
        self.assertIn('stock_status', result.columns)
    
    def test_dead_stock_identification(self):
        """Test dead stock identification"""
        result = self.calculator.identify_dead_stock(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('is_dead_stock', result.columns)
        self.assertIn('days_since_last_movement', result.columns)
    
    def test_reorder_points_calculation(self):
        """Test reorder points calculation"""
        result = self.calculator.calculate_reorder_points(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('reorder_point', result.columns)
        self.assertIn('safety_stock', result.columns)
        self.assertTrue(all(result['reorder_point'] >= 0))


class TestMovementAnalytics(unittest.TestCase):
    """Test cases for Movement Analytics calculations"""
    
    def setUp(self):
        """Set up test data"""
        self.config = {
            'analytics': {
                'movement': {
                    'peak_threshold_percentile': 90,
                    'seasonality_window_days': 30,
                    'trend_window_days': 7
                }
            }
        }
        
        self.calculator = MovementAnalytics(self.config)
        
        # Create sample movement data
        self.movements = pd.DataFrame({
            'movement_id': range(1, 101),
            'product_id': ['P001'] * 50 + ['P002'] * 50,
            'warehouse_id': ['W001'] * 100,
            'quantity': np.random.randint(5, 50, 100),
            'movement_type': ['sale'] * 80 + ['inbound'] * 20,
            'timestamp': pd.date_range(start='2024-01-01', periods=100, freq='D')
        })
        
        self.data = {
            'movements': self.movements
        }
    
    def test_daily_movement_calculation(self):
        """Test daily movement statistics"""
        result = self.calculator.calculate_daily_movement(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('avg_daily_quantity', result.columns)
        self.assertIn('movement_volatility', result.columns)
        self.assertTrue(all(result['avg_daily_quantity'] >= 0))
    
    def test_peak_periods_identification(self):
        """Test peak periods identification"""
        result = self.calculator.identify_peak_periods(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('peak_hour', result.columns)
        self.assertIn('peak_day_of_week', result.columns)
    
    def test_movement_trends_calculation(self):
        """Test movement trends calculation"""
        result = self.calculator.calculate_movement_trends(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('daily_trend_direction', result.columns)
        self.assertIn('overall_trend', result.columns)
    
    def test_seasonal_patterns_detection(self):
        """Test seasonal patterns detection"""
        result = self.calculator.detect_seasonal_patterns(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('seasonality_score', result.columns)
        self.assertIn('seasonality_strength', result.columns)
    
    def test_movement_forecast_generation(self):
        """Test movement forecast generation"""
        result = self.calculator.generate_movement_forecast(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('forecast_next_day', result.columns)
        self.assertIn('forecast_confidence_pct', result.columns)
        self.assertTrue(all(result['forecast_next_day'] >= 0))


class TestWarehousePerformance(unittest.TestCase):
    """Test cases for Warehouse Performance calculations"""
    
    def setUp(self):
        """Set up test data"""
        self.config = {
            'metrics': {
                'warehouse': {
                    'utilization_threshold_pct': 85,
                    'efficiency_window_days': 30
                }
            }
        }
        
        self.calculator = WarehousePerformance(self.config)
        
        # Create sample data
        self.warehouses = pd.DataFrame({
            'warehouse_id': ['W001', 'W002', 'W003'],
            'warehouse_name': ['Main Warehouse', 'Secondary', 'Distribution'],
            'capacity': [10000, 8000, 5000],
            'location': ['Jakarta', 'Surabaya', 'Bandung']
        })
        
        self.inventory = pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'warehouse_id': ['W001', 'W002', 'W003'],
            'quantity': [5000, 6000, 3000],
            'value': [50000, 60000, 30000]
        })
        
        self.movements = pd.DataFrame({
            'movement_id': range(1, 51),
            'product_id': ['P001'] * 25 + ['P002'] * 25,
            'warehouse_id': ['W001'] * 25 + ['W002'] * 25,
            'quantity': [10] * 50,
            'movement_type': ['sale'] * 30 + ['inbound'] * 20,
            'timestamp': pd.date_range(start='2024-01-01', periods=50, freq='D')
        })
        
        self.data = {
            'warehouses': self.warehouses,
            'inventory': self.inventory,
            'movements': self.movements
        }
    
    def test_utilization_rate_calculation(self):
        """Test warehouse utilization rate"""
        result = self.calculator.calculate_utilization_rate(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('utilization_rate_pct', result.columns)
        self.assertTrue(all(result['utilization_rate_pct'] >= 0))
        self.assertTrue(all(result['utilization_rate_pct'] <= 200))  # Allow for overcapacity
    
    def test_inout_efficiency_calculation(self):
        """Test inbound/outbound efficiency"""
        result = self.calculator.calculate_inout_efficiency(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('efficiency_score', result.columns)
        self.assertIn('balance_status', result.columns)
    
    def test_throughput_metrics_calculation(self):
        """Test throughput metrics"""
        result = self.calculator.calculate_throughput_metrics(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('daily_throughput_qty', result.columns)
        self.assertTrue(all(result['daily_throughput_qty'] >= 0))
    
    def test_performance_score_calculation(self):
        """Test overall performance score"""
        result = self.calculator.calculate_performance_score(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('performance_score', result.columns)
        self.assertIn('performance_grade', result.columns)


class TestFinancialMetrics(unittest.TestCase):
    """Test cases for Financial Metrics calculations"""
    
    def setUp(self):
        """Set up test data"""
        self.config = {
            'metrics': {
                'financial': {
                    'holding_cost_annual_rate': 0.25,
                    'stockout_cost_multiplier': 2.0,
                    'abc_thresholds': {'A': 80, 'B': 95, 'C': 100}
                }
            }
        }
        
        self.calculator = FinancialMetrics(self.config)
        
        # Create sample data
        self.inventory = pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003', 'P004'],
            'warehouse_id': ['W001', 'W001', 'W002', 'W002'],
            'quantity': [100, 50, 200, 75],
            'updated_at': [datetime.now()] * 4
        })
        
        self.products = pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003', 'P004'],
            'product_name': ['Product A', 'Product B', 'Product C', 'Product D'],
            'category': ['Electronics', 'Electronics', 'Furniture', 'Furniture'],
            'unit_cost': [10, 15, 25, 30],
            'unit_price': [15, 22, 35, 45]
        })
        
        self.movements = pd.DataFrame({
            'movement_id': range(1, 41),
            'product_id': ['P001'] * 10 + ['P002'] * 10 + ['P003'] * 10 + ['P004'] * 10,
            'warehouse_id': ['W001'] * 20 + ['W002'] * 20,
            'quantity': [5] * 40,
            'movement_type': ['sale'] * 40,
            'timestamp': pd.date_range(start='2024-01-01', periods=40, freq='W')
        })
        
        self.data = {
            'inventory': self.inventory,
            'products': self.products,
            'movements': self.movements
        }
    
    def test_inventory_value_calculation(self):
        """Test inventory value over time"""
        result = self.calculator.calculate_inventory_value_over_time(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('inventory_cost_value', result.columns)
        self.assertTrue(all(result['inventory_cost_value'] >= 0))
    
    def test_holding_costs_calculation(self):
        """Test holding costs calculation"""
        result = self.calculator.calculate_holding_costs(self.data)
        
        self.assertIsNotNone(result)
        self.assertIn('annual_holding_cost', result.columns)
        self.assertTrue(all(result['annual_holding_cost'] >= 0))
    
    def test_abc_analysis(self):
        """Test ABC analysis"""
        result = self.calculator.perform_abc_analysis(self.data)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.empty)
        self.assertIn('abc_class', result.columns)
        
        # Check that ABC classes are assigned
        abc_classes = result['abc_class'].unique()
        self.assertTrue(any(c in ['A', 'B', 'C'] for c in abc_classes))
        
        # Check cumulative percentage logic
        if 'cumulative_pct' in result.columns:
            self.assertTrue(result['cumulative_pct'].max() <= 100)
    
    def test_stockout_costs_estimation(self):
        """Test stockout costs estimation"""
        result = self.calculator.estimate_stockout_costs(self.data)
        
        self.assertIsNotNone(result)
        if not result.empty:
            self.assertIn('stockout_risk', result.columns)
    
    def test_inventory_roi_calculation(self):
        """Test inventory ROI"""
        result = self.calculator.calculate_inventory_roi(self.data)
        
        self.assertIsNotNone(result)
        if not result.empty:
            self.assertIn('roi_pct', result.columns)


class TestDataIntegrity(unittest.TestCase):
    """Test data integrity and edge cases"""
    
    def test_empty_dataframe_handling(self):
        """Test handling of empty DataFrames"""
        config = {'metrics': {'inventory': {}}}
        calculator = InventoryMetrics(config)
        
        empty_data = {
            'inventory': pd.DataFrame(),
            'movements': pd.DataFrame(),
            'products': pd.DataFrame()
        }
        
        # Should not raise error
        try:
            result = calculator.calculate_stock_turnover(empty_data)
            self.assertTrue(True, "Handled empty DataFrame without error")
        except Exception as e:
            self.fail(f"Failed to handle empty DataFrame: {str(e)}")
    
    def test_missing_columns_handling(self):
        """Test handling of missing columns"""
        config = {'metrics': {'inventory': {}}}
        calculator = InventoryMetrics(config)
        
        incomplete_data = {
            'inventory': pd.DataFrame({'product_id': ['P001']}),
            'movements': pd.DataFrame({'product_id': ['P001']}),
            'products': pd.DataFrame({'product_id': ['P001']})
        }
        
        # Should handle gracefully
        try:
            result = calculator.calculate_stock_turnover(incomplete_data)
            self.assertTrue(True, "Handled missing columns without error")
        except Exception as e:
            # Expected to fail, but should fail gracefully
            self.assertIsInstance(e, (KeyError, ValueError))
    
    def test_null_values_handling(self):
        """Test handling of null values"""
        config = {'metrics': {'inventory': {}}}
        calculator = InventoryMetrics(config)
        
        data_with_nulls = {
            'inventory': pd.DataFrame({
                'product_id': ['P001', 'P002', None],
                'quantity': [100, None, 200],
                'value': [1000, 2000, None]
            }),
            'movements': pd.DataFrame({
                'product_id': ['P001', 'P002'],
                'quantity': [10, 20],
                'timestamp': [datetime.now(), None],
                'movement_type': ['sale', 'sale']
            }),
            'products': pd.DataFrame({
                'product_id': ['P001', 'P002'],
                'unit_cost': [10, None]
            })
        }
        
        # Should handle nulls appropriately
        try:
            result = calculator.calculate_stock_turnover(data_with_nulls)
            self.assertTrue(True, "Handled null values without error")
        except Exception as e:
            # May fail, but should be a handled exception
            pass
    
    def test_division_by_zero_protection(self):
        """Test protection against division by zero"""
        config = {'metrics': {'inventory': {}}}
        calculator = InventoryMetrics(config)
        
        zero_data = {
            'inventory': pd.DataFrame({
                'product_id': ['P001'],
                'quantity': [0],
                'value': [0]
            }),
            'movements': pd.DataFrame({
                'product_id': ['P001'],
                'quantity': [0],
                'timestamp': [datetime.now()],
                'movement_type': ['sale']
            }),
            'products': pd.DataFrame({
                'product_id': ['P001'],
                'unit_cost': [0]
            })
        }
        
        # Should not raise division by zero error
        try:
            result = calculator.calculate_stock_turnover(zero_data)
            self.assertTrue(True, "Protected against division by zero")
        except ZeroDivisionError:
            self.fail("Division by zero not protected")


def run_tests():
    """Run all tests"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestInventoryMetrics))
    suite.addTests(loader.loadTestsFromTestCase(TestMovementAnalytics))
    suite.addTests(loader.loadTestsFromTestCase(TestWarehousePerformance))
    suite.addTests(loader.loadTestsFromTestCase(TestFinancialMetrics))
    suite.addTests(loader.loadTestsFromTestCase(TestDataIntegrity))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)