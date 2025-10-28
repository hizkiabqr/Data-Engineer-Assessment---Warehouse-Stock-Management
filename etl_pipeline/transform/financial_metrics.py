"""
Financial Metrics Module
Calculates comprehensive financial metrics including:
- Inventory value over time
- Holding cost calculation
- Stock-out cost estimation
- ABC analysis (Pareto classification)
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class FinancialMetrics:
    """
    Calculate comprehensive financial metrics for inventory
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Financial Metrics calculator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.financial_config = config.get('metrics', {}).get('financial', {})
        
        # Configuration parameters
        self.holding_cost_rate = self.financial_config.get('holding_cost_annual_rate', 0.25)
        self.stockout_cost_multiplier = self.financial_config.get('stockout_cost_multiplier', 2.0)
        self.abc_thresholds = self.financial_config.get('abc_thresholds', {'A': 80, 'B': 95, 'C': 100})
        
        logger.info("Financial Metrics calculator initialized")
    
    def calculate_all_metrics(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate all financial metrics
        
        Args:
            data: Dictionary containing extracted data
            
        Returns:
            DataFrame with all financial metrics
        """
        logger.info("Starting financial metrics calculation")
        
        try:
            # Validate required data
            self._validate_data(data)
            
            # Calculate individual metrics
            inventory_value = self.calculate_inventory_value_over_time(data)
            holding_costs = self.calculate_holding_costs(data)
            stockout_costs = self.estimate_stockout_costs(data)
            abc_analysis = self.perform_abc_analysis(data)
            roi_metrics = self.calculate_inventory_roi(data)
            turnover_financial = self.calculate_financial_turnover(data)
            carrying_costs = self.calculate_carrying_costs(data)
            
            # Combine all metrics
            combined_metrics = self._combine_metrics(
                inventory_value,
                holding_costs,
                stockout_costs,
                abc_analysis,
                roi_metrics,
                turnover_financial,
                carrying_costs
            )
            
            logger.info(f"Financial metrics calculated: {len(combined_metrics)} records")
            return combined_metrics
            
        except Exception as e:
            logger.error(f"Error calculating financial metrics: {str(e)}")
            raise
    
    def _validate_data(self, data: Dict[str, pd.DataFrame]):
        """Validate required data exists"""
        required_tables = ['inventory', 'products']
        
        for table in required_tables:
            if table not in data:
                logger.warning(f"Table '{table}' not found in data")
    
    def calculate_inventory_value_over_time(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate inventory value trends over time
        
        Args:
            data: Dictionary containing inventory and products data
            
        Returns:
            DataFrame with inventory value metrics
        """
        logger.info("Calculating inventory value over time")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if inventory.empty:
                logger.warning("Inventory data is empty")
                return pd.DataFrame()
            
            # Merge with products to get unit costs
            if not products.empty and 'unit_cost' in products.columns:
                inventory = inventory.merge(
                    products[['product_id', 'unit_cost', 'unit_price']], 
                    on='product_id', 
                    how='left'
                )
            else:
                inventory['unit_cost'] = 10  # Default cost
                inventory['unit_price'] = 15  # Default price
            
            # Calculate current inventory value
            inventory['inventory_cost_value'] = inventory['quantity'] * inventory['unit_cost']
            inventory['inventory_retail_value'] = inventory['quantity'] * inventory.get('unit_price', inventory['unit_cost'] * 1.5)
            
            # Aggregate by product
            value_metrics = inventory.groupby('product_id').agg({
                'quantity': 'sum',
                'inventory_cost_value': 'sum',
                'inventory_retail_value': 'sum',
                'unit_cost': 'first',
                'unit_price': 'first'
            }).reset_index()
            
            # Calculate potential profit
            value_metrics['potential_profit'] = value_metrics['inventory_retail_value'] - value_metrics['inventory_cost_value']
            value_metrics['profit_margin_pct'] = np.where(
                value_metrics['inventory_retail_value'] > 0,
                (value_metrics['potential_profit'] / value_metrics['inventory_retail_value']) * 100,
                0
            )
            
            # Calculate value concentration
            total_value = value_metrics['inventory_cost_value'].sum()
            value_metrics['value_share_pct'] = np.where(
                total_value > 0,
                (value_metrics['inventory_cost_value'] / total_value) * 100,
                0
            )
            
            # Historical value trend (if movements data available)
            if not movements.empty and 'timestamp' in movements.columns:
                movements['timestamp'] = pd.to_datetime(movements['timestamp'])
                
                # Calculate value changes over last 30, 60, 90 days
                current_date = movements['timestamp'].max()
                
                for days in [30, 60, 90]:
                    past_date = current_date - timedelta(days=days)
                    past_movements = movements[movements['timestamp'] >= past_date]
                    
                    if not past_movements.empty:
                        past_value = past_movements.groupby('product_id').agg({
                            'quantity': 'sum'
                        }).reset_index()
                        
                        # This is simplified - in real scenario, track inventory snapshots
                        value_metrics[f'movement_value_{days}d'] = value_metrics['inventory_cost_value']
            
            value_metrics['calculation_date'] = datetime.now()
            
            logger.info(f"Inventory value calculated for {len(value_metrics)} products")
            return value_metrics
            
        except Exception as e:
            logger.error(f"Error calculating inventory value: {str(e)}")
            raise
    
    def calculate_holding_costs(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate inventory holding costs
        Holding Cost = Avg Inventory Value × Holding Cost Rate × Time Period
        
        Args:
            data: Dictionary containing inventory data
            
        Returns:
            DataFrame with holding cost metrics
        """
        logger.info("Calculating holding costs")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if inventory.empty:
                logger.warning("Inventory data is empty")
                return pd.DataFrame()
            
            # Get unit costs
            if not products.empty and 'unit_cost' in products.columns:
                inventory = inventory.merge(
                    products[['product_id', 'unit_cost']], 
                    on='product_id', 
                    how='left'
                )
            else:
                inventory['unit_cost'] = 10
            
            inventory['inventory_value'] = inventory['quantity'] * inventory['unit_cost']
            
            carrying = inventory.groupby('product_id').agg({
                'inventory_value': 'mean',
                'quantity': 'mean',
                'unit_cost': 'first'
            }).reset_index()
            
            # Holding costs (storage, insurance, taxes)
            carrying['holding_cost_annual'] = carrying['inventory_value'] * self.holding_cost_rate
            
            # Opportunity cost (capital tied up)
            opportunity_rate = 0.10  # 10% opportunity cost
            carrying['opportunity_cost_annual'] = carrying['inventory_value'] * opportunity_rate
            
            # Risk costs (obsolescence, damage, theft - estimate 5%)
            risk_rate = 0.05
            carrying['risk_cost_annual'] = carrying['inventory_value'] * risk_rate
            
            # Total carrying cost
            carrying['total_carrying_cost_annual'] = (
                carrying['holding_cost_annual'] + 
                carrying['opportunity_cost_annual'] + 
                carrying['risk_cost_annual']
            )
            
            # Calculate as percentage of inventory value
            carrying['carrying_cost_pct'] = np.where(
                carrying['inventory_value'] > 0,
                (carrying['total_carrying_cost_annual'] / carrying['inventory_value']) * 100,
                0
            )
            
            # Monthly and daily costs
            carrying['total_carrying_cost_monthly'] = carrying['total_carrying_cost_annual'] / 12
            carrying['total_carrying_cost_daily'] = carrying['total_carrying_cost_annual'] / 365
            
            carrying['calculation_date'] = datetime.now()
            
            logger.info(f"Carrying costs calculated for {len(carrying)} products")
            return carrying
            
        except Exception as e:
            logger.error(f"Error calculating carrying costs: {str(e)}")
            raise
    
    def _combine_metrics(self, *metrics_dfs) -> pd.DataFrame:
        """
        Combine all metric DataFrames into one comprehensive dataset
        
        Args:
            *metrics_dfs: Variable number of metric DataFrames
            
        Returns:
            Combined DataFrame with all metrics
        """
        logger.info("Combining all financial metrics")
        
        try:
            combined = None
            
            for df in metrics_dfs:
                if df is not None and not df.empty:
                    if combined is None:
                        combined = df.copy()
                    else:
                        # Merge on product_id
                        combined = combined.merge(df, on='product_id', how='outer', suffixes=('', '_dup'))
                        
                        # Remove duplicate columns
                        dup_cols = [col for col in combined.columns if col.endswith('_dup')]
                        combined = combined.drop(columns=dup_cols)
            
            if combined is not None:
                # Add metadata
                combined['metrics_version'] = '1.0'
                combined['calculated_at'] = datetime.now()
                
                logger.info(f"Combined metrics: {len(combined)} records with {len(combined.columns)} columns")
            
            return combined if combined is not None else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error combining metrics: {str(e)}")
            raise


if __name__ == "__main__":
    # Example usage for testing
    import yaml
    
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Create sample data for testing
    sample_inventory = pd.DataFrame({
        'product_id': ['P001', 'P002', 'P003'],
        'warehouse_id': ['W001', 'W001', 'W002'],
        'quantity': [100, 50, 200],
        'updated_at': [datetime.now()] * 3
    })
    
    sample_products = pd.DataFrame({
        'product_id': ['P001', 'P002', 'P003'],
        'product_name': ['Product A', 'Product B', 'Product C'],
        'category': ['Electronics', 'Electronics', 'Furniture'],
        'unit_cost': [10, 15, 25],
        'unit_price': [15, 22, 35]
    })
    
    sample_movements = pd.DataFrame({
        'movement_id': range(1, 21),
        'product_id': ['P001'] * 10 + ['P002'] * 10,
        'warehouse_id': ['W001'] * 20,
        'quantity': [5, 8, 10, 7, 6, 9, 12, 8, 5, 10, 3, 5, 4, 6, 3, 7, 5, 4, 6, 5],
        'movement_type': ['sale'] * 20,
        'timestamp': pd.date_range(start='2024-01-01', periods=20, freq='W')
    })
    
    data = {
        'inventory': sample_inventory,
        'products': sample_products,
        'movements': sample_movements
    }
    
    # Calculate metrics
    calculator = FinancialMetrics(config)
    metrics = calculator.calculate_all_metrics(data)
    
    print("\nFinancial Metrics Sample:")
    print(metrics.head())
    print(f"\nTotal metrics calculated: {len(metrics)}")
            if not products.empty and 'unit_cost' in products.columns:
                inventory = inventory.merge(
                    products[['product_id', 'unit_cost']], 
                    on='product_id', 
                    how='left'
                )
            else:
                inventory['unit_cost'] = 10
            
            # Calculate inventory value
            inventory['inventory_value'] = inventory['quantity'] * inventory['unit_cost']
            
            # Aggregate by product
            holding = inventory.groupby('product_id').agg({
                'quantity': 'mean',
                'inventory_value': 'mean',
                'unit_cost': 'first'
            }).reset_index()
            
            holding.columns = ['product_id', 'avg_quantity', 'avg_inventory_value', 'unit_cost']
            
            # Calculate holding costs (daily, monthly, annual)
            holding['daily_holding_cost'] = holding['avg_inventory_value'] * (self.holding_cost_rate / 365)
            holding['monthly_holding_cost'] = holding['daily_holding_cost'] * 30
            holding['annual_holding_cost'] = holding['avg_inventory_value'] * self.holding_cost_rate
            
            # Calculate holding cost per unit
            holding['holding_cost_per_unit_annual'] = holding['unit_cost'] * self.holding_cost_rate
            holding['holding_cost_per_unit_daily'] = holding['holding_cost_per_unit_annual'] / 365
            
            # Calculate days in stock (if movements available)
            if not movements.empty and 'timestamp' in movements.columns:
                movements['timestamp'] = pd.to_datetime(movements['timestamp'])
                
                # Calculate average days between movements
                movements_sorted = movements.sort_values(['product_id', 'timestamp'])
                movements_sorted['days_between'] = movements_sorted.groupby('product_id')['timestamp'].diff().dt.days
                
                avg_days = movements_sorted.groupby('product_id')['days_between'].mean().reset_index()
                avg_days.columns = ['product_id', 'avg_days_in_stock']
                
                holding = holding.merge(avg_days, on='product_id', how='left')
                holding['avg_days_in_stock'] = holding['avg_days_in_stock'].fillna(30)
                
                # Calculate actual holding cost based on days in stock
                holding['actual_holding_cost'] = holding['avg_inventory_value'] * (self.holding_cost_rate / 365) * holding['avg_days_in_stock']
            
            # Classify holding cost impact
            holding['holding_cost_impact'] = pd.cut(
                holding['annual_holding_cost'],
                bins=[-np.inf, 100, 500, 2000, np.inf],
                labels=['Low', 'Medium', 'High', 'Very High']
            )
            
            holding['calculation_date'] = datetime.now()
            
            logger.info(f"Holding costs calculated for {len(holding)} products")
            return holding
            
        except Exception as e:
            logger.error(f"Error calculating holding costs: {str(e)}")
            raise
    
    def estimate_stockout_costs(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Estimate stock-out costs based on lost sales
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with stockout cost estimates
        """
        logger.info("Estimating stockout costs")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            
            if movements.empty:
                logger.warning("Movements data is empty")
                return pd.DataFrame()
            
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Identify potential stockouts (zero inventory periods)
            inventory_by_date = inventory.copy()
            if 'updated_at' in inventory_by_date.columns:
                inventory_by_date['date'] = pd.to_datetime(inventory_by_date['updated_at']).dt.date
            else:
                inventory_by_date['date'] = datetime.now().date()
            
            # Find products with zero or low inventory
            low_stock = inventory[inventory['quantity'] <= 0].copy()
            
            # Calculate average daily demand
            outbound = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
            
            if not outbound.empty:
                date_range = (outbound['timestamp'].max() - outbound['timestamp'].min()).days or 1
                
                daily_demand = outbound.groupby('product_id').agg({
                    'quantity': 'sum'
                }).reset_index()
                daily_demand['avg_daily_demand'] = daily_demand['quantity'] / date_range
                daily_demand.columns = ['product_id', 'total_demand', 'avg_daily_demand']
                
                # Get unit prices
                if not products.empty and 'unit_price' in products.columns:
                    daily_demand = daily_demand.merge(
                        products[['product_id', 'unit_price', 'unit_cost']], 
                        on='product_id', 
                        how='left'
                    )
                else:
                    daily_demand['unit_price'] = 15
                    daily_demand['unit_cost'] = 10
                
                # Calculate potential lost sales for stockout products
                stockout_costs = daily_demand.copy()
                
                # Estimate stockout days (simplified: assume 7 days)
                stockout_costs['estimated_stockout_days'] = 7
                
                # Calculate lost revenue
                stockout_costs['lost_revenue'] = (
                    stockout_costs['avg_daily_demand'] * 
                    stockout_costs['estimated_stockout_days'] * 
                    stockout_costs['unit_price']
                )
                
                # Calculate lost profit
                stockout_costs['lost_profit'] = (
                    stockout_costs['avg_daily_demand'] * 
                    stockout_costs['estimated_stockout_days'] * 
                    (stockout_costs['unit_price'] - stockout_costs['unit_cost'])
                )
                
                # Add opportunity cost (customer dissatisfaction)
                stockout_costs['opportunity_cost'] = stockout_costs['lost_revenue'] * self.stockout_cost_multiplier
                
                # Total stockout cost
                stockout_costs['total_stockout_cost'] = stockout_costs['lost_profit'] + stockout_costs['opportunity_cost']
                
                # Calculate stockout risk score
                current_inventory = inventory.groupby('product_id')['quantity'].sum().reset_index()
                stockout_costs = stockout_costs.merge(current_inventory, on='product_id', how='left')
                stockout_costs['quantity'] = stockout_costs['quantity'].fillna(0)
                
                # Days of supply
                stockout_costs['days_of_supply'] = np.where(
                    stockout_costs['avg_daily_demand'] > 0,
                    stockout_costs['quantity'] / stockout_costs['avg_daily_demand'],
                    999
                )
                
                # Stockout risk
                stockout_costs['stockout_risk'] = np.where(
                    stockout_costs['days_of_supply'] < 7,
                    'High',
                    np.where(
                        stockout_costs['days_of_supply'] < 14,
                        'Medium',
                        'Low'
                    )
                )
                
                # Annual stockout cost estimate (assume 4 stockouts per year for high-risk items)
                stockout_costs['annual_stockout_cost_estimate'] = np.where(
                    stockout_costs['stockout_risk'] == 'High',
                    stockout_costs['total_stockout_cost'] * 4,
                    np.where(
                        stockout_costs['stockout_risk'] == 'Medium',
                        stockout_costs['total_stockout_cost'] * 2,
                        stockout_costs['total_stockout_cost']
                    )
                )
            else:
                stockout_costs = pd.DataFrame()
            
            if not stockout_costs.empty:
                stockout_costs['calculation_date'] = datetime.now()
            
            logger.info(f"Stockout costs estimated for {len(stockout_costs)} products")
            return stockout_costs
            
        except Exception as e:
            logger.error(f"Error estimating stockout costs: {str(e)}")
            raise
    
    def perform_abc_analysis(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Perform ABC analysis (Pareto classification)
        A items: Top 80% of value
        B items: Next 15% of value
        C items: Remaining 5% of value
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with ABC classification
        """
        logger.info("Performing ABC analysis")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if inventory.empty:
                logger.warning("Inventory data is empty")
                return pd.DataFrame()
            
            # Get unit costs and prices
            if not products.empty:
                if 'unit_cost' in products.columns:
                    inventory = inventory.merge(
                        products[['product_id', 'unit_cost', 'product_name', 'category']], 
                        on='product_id', 
                        how='left'
                    )
                else:
                    inventory = inventory.merge(
                        products[['product_id', 'product_name', 'category']], 
                        on='product_id', 
                        how='left'
                    )
                    inventory['unit_cost'] = 10
            else:
                inventory['unit_cost'] = 10
                inventory['product_name'] = inventory['product_id']
                inventory['category'] = 'Unknown'
            
            # Calculate inventory value
            inventory['inventory_value'] = inventory['quantity'] * inventory['unit_cost']
            
            # Calculate annual usage value (if movements available)
            if not movements.empty:
                movements['timestamp'] = pd.to_datetime(movements['timestamp'])
                
                # Calculate date range
                date_range = (movements['timestamp'].max() - movements['timestamp'].min()).days or 365
                
                # Get sales/outbound movements
                sales = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
                
                annual_usage = sales.groupby('product_id').agg({
                    'quantity': 'sum'
                }).reset_index()
                
                # Annualize
                annual_usage['annual_quantity'] = (annual_usage['quantity'] / date_range) * 365
                annual_usage.columns = ['product_id', 'period_quantity', 'annual_quantity']
                
                # Merge with inventory
                abc_data = inventory.groupby('product_id').agg({
                    'quantity': 'sum',
                    'inventory_value': 'sum',
                    'unit_cost': 'first',
                    'product_name': 'first',
                    'category': 'first'
                }).reset_index()
                
                abc_data = abc_data.merge(annual_usage, on='product_id', how='left')
                abc_data['annual_quantity'] = abc_data['annual_quantity'].fillna(0)
                
                # Calculate annual usage value
                abc_data['annual_usage_value'] = abc_data['annual_quantity'] * abc_data['unit_cost']
            else:
                # Use current inventory value as proxy
                abc_data = inventory.groupby('product_id').agg({
                    'quantity': 'sum',
                    'inventory_value': 'sum',
                    'unit_cost': 'first',
                    'product_name': 'first',
                    'category': 'first'
                }).reset_index()
                
                abc_data['annual_usage_value'] = abc_data['inventory_value']
            
            # Sort by annual usage value
            abc_data = abc_data.sort_values('annual_usage_value', ascending=False)
            
            # Calculate cumulative percentage
            total_value = abc_data['annual_usage_value'].sum()
            abc_data['cumulative_value'] = abc_data['annual_usage_value'].cumsum()
            abc_data['cumulative_pct'] = (abc_data['cumulative_value'] / total_value) * 100 if total_value > 0 else 0
            
            # Assign ABC classification
            abc_data['abc_class'] = np.where(
                abc_data['cumulative_pct'] <= self.abc_thresholds['A'],
                'A',
                np.where(
                    abc_data['cumulative_pct'] <= self.abc_thresholds['B'],
                    'B',
                    'C'
                )
            )
            
            # Calculate value contribution
            abc_data['value_contribution_pct'] = np.where(
                total_value > 0,
                (abc_data['annual_usage_value'] / total_value) * 100,
                0
            )
            
            # Add rank
            abc_data['value_rank'] = range(1, len(abc_data) + 1)
            
            # Calculate category ABC summary
            category_abc = abc_data.groupby(['category', 'abc_class']).agg({
                'product_id': 'count',
                'annual_usage_value': 'sum'
            }).reset_index()
            category_abc.columns = ['category', 'abc_class', 'product_count', 'total_value']
            
            # Add category summary to main data
            abc_data = abc_data.merge(
                category_abc.groupby('category').agg({
                    'total_value': 'sum'
                }).reset_index(),
                on='category',
                how='left',
                suffixes=('', '_category')
            )
            
            # Management recommendations
            abc_data['management_strategy'] = abc_data['abc_class'].map({
                'A': 'Tight control, frequent review, close monitoring',
                'B': 'Moderate control, regular review',
                'C': 'Simple controls, periodic review'
            })
            
            abc_data['reorder_strategy'] = abc_data['abc_class'].map({
                'A': 'Continuous review, low safety stock',
                'B': 'Periodic review, moderate safety stock',
                'C': 'Periodic review, high safety stock, bulk orders'
            })
            
            abc_data['calculation_date'] = datetime.now()
            
            # Log summary
            abc_summary = abc_data.groupby('abc_class').agg({
                'product_id': 'count',
                'annual_usage_value': 'sum',
                'value_contribution_pct': 'sum'
            }).reset_index()
            
            logger.info("\nABC Analysis Summary:")
            for _, row in abc_summary.iterrows():
                logger.info(f"Class {row['abc_class']}: {row['product_id']} products ({row['value_contribution_pct']:.1f}% of value)")
            
            return abc_data
            
        except Exception as e:
            logger.error(f"Error performing ABC analysis: {str(e)}")
            raise
    
    def calculate_inventory_roi(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate inventory return on investment
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with ROI metrics
        """
        logger.info("Calculating inventory ROI")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if inventory.empty or movements.empty:
                logger.warning("Insufficient data for ROI calculation")
                return pd.DataFrame()
            
            # Get costs and prices
            if not products.empty and 'unit_cost' in products.columns:
                inventory = inventory.merge(
                    products[['product_id', 'unit_cost', 'unit_price']], 
                    on='product_id', 
                    how='left'
                )
            else:
                inventory['unit_cost'] = 10
                inventory['unit_price'] = 15
            
            # Calculate inventory investment
            inventory['inventory_investment'] = inventory['quantity'] * inventory['unit_cost']
            
            inv_investment = inventory.groupby('product_id').agg({
                'inventory_investment': 'sum',
                'quantity': 'sum',
                'unit_cost': 'first',
                'unit_price': 'first'
            }).reset_index()
            
            # Calculate sales revenue
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            sales = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
            
            if not sales.empty:
                # Merge with unit price
                if 'unit_price' not in sales.columns:
                    sales = sales.merge(
                        inv_investment[['product_id', 'unit_price', 'unit_cost']], 
                        on='product_id', 
                        how='left'
                    )
                
                sales['revenue'] = sales['quantity'] * sales['unit_price']
                sales['cost'] = sales['quantity'] * sales['unit_cost']
                sales['profit'] = sales['revenue'] - sales['cost']
                
                sales_summary = sales.groupby('product_id').agg({
                    'revenue': 'sum',
                    'cost': 'sum',
                    'profit': 'sum',
                    'quantity': 'sum'
                }).reset_index()
                
                sales_summary.columns = ['product_id', 'total_revenue', 'total_cost', 'total_profit', 'units_sold']
                
                # Merge with inventory investment
                roi_data = inv_investment.merge(sales_summary, on='product_id', how='left')
                roi_data[['total_revenue', 'total_cost', 'total_profit', 'units_sold']] = roi_data[['total_revenue', 'total_cost', 'total_profit', 'units_sold']].fillna(0)
                
                # Calculate ROI
                roi_data['roi_pct'] = np.where(
                    roi_data['inventory_investment'] > 0,
                    (roi_data['total_profit'] / roi_data['inventory_investment']) * 100,
                    0
                )
                
                # Calculate profit margin
                roi_data['profit_margin_pct'] = np.where(
                    roi_data['total_revenue'] > 0,
                    (roi_data['total_profit'] / roi_data['total_revenue']) * 100,
                    0
                )
                
                # Calculate inventory turnover value
                roi_data['inventory_turnover_value'] = np.where(
                    roi_data['inventory_investment'] > 0,
                    roi_data['total_cost'] / roi_data['inventory_investment'],
                    0
                )
                
                # Classify ROI performance
                roi_data['roi_performance'] = pd.cut(
                    roi_data['roi_pct'],
                    bins=[-np.inf, 0, 50, 100, 200, np.inf],
                    labels=['Loss', 'Low', 'Moderate', 'Good', 'Excellent']
                )
                
                roi_data['calculation_date'] = datetime.now()
            else:
                roi_data = inv_investment
                roi_data['roi_pct'] = 0
            
            logger.info(f"ROI calculated for {len(roi_data)} products")
            return roi_data
            
        except Exception as e:
            logger.error(f"Error calculating inventory ROI: {str(e)}")
            raise
    
    def calculate_financial_turnover(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate financial turnover metrics
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with financial turnover metrics
        """
        logger.info("Calculating financial turnover")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if inventory.empty or movements.empty:
                logger.warning("Insufficient data for financial turnover")
                return pd.DataFrame()
            
            # Get unit costs
            if not products.empty and 'unit_cost' in products.columns:
                inventory = inventory.merge(
                    products[['product_id', 'unit_cost']], 
                    on='product_id', 
                    how='left'
                )
            else:
                inventory['unit_cost'] = 10
            
            # Calculate average inventory value
            inventory['inventory_value'] = inventory['quantity'] * inventory['unit_cost']
            
            avg_inv_value = inventory.groupby('product_id').agg({
                'inventory_value': 'mean',
                'unit_cost': 'first'
            }).reset_index()
            
            # Calculate COGS
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            sales = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
            
            if not sales.empty:
                sales = sales.merge(
                    avg_inv_value[['product_id', 'unit_cost']], 
                    on='product_id', 
                    how='left'
                )
                
                sales['cogs'] = sales['quantity'] * sales['unit_cost']
                
                cogs_summary = sales.groupby('product_id').agg({
                    'cogs': 'sum'
                }).reset_index()
                
                # Merge and calculate turnover
                turnover = avg_inv_value.merge(cogs_summary, on='product_id', how='left')
                turnover['cogs'] = turnover['cogs'].fillna(0)
                
                # Financial turnover ratio
                turnover['financial_turnover_ratio'] = np.where(
                    turnover['inventory_value'] > 0,
                    turnover['cogs'] / turnover['inventory_value'],
                    0
                )
                
                # Days sales of inventory
                turnover['days_sales_inventory'] = np.where(
                    turnover['cogs'] > 0,
                    (turnover['inventory_value'] / turnover['cogs']) * 365,
                    999
                )
                
                turnover['calculation_date'] = datetime.now()
            else:
                turnover = avg_inv_value
                turnover['financial_turnover_ratio'] = 0
            
            logger.info(f"Financial turnover calculated for {len(turnover)} products")
            return turnover
            
        except Exception as e:
            logger.error(f"Error calculating financial turnover: {str(e)}")
            raise
    
    def calculate_carrying_costs(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate total carrying costs (holding + opportunity + risk)
        
        Args:
            data: Dictionary containing inventory data
            
        Returns:
            DataFrame with carrying cost breakdown
        """
        logger.info("Calculating carrying costs")
        
        try:
            inventory = data.get('inventory', pd.DataFrame()).copy()
            products = data.get('products', pd.DataFrame()).copy()
            
            if inventory.empty:
                logger.warning("Inventory data is empty")
                return pd.DataFrame()
            
            # Get unit costs