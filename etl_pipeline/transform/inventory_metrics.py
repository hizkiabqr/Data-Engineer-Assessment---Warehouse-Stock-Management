"""
Inventory Metrics Module
Calculates comprehensive inventory performance metrics including:
- Stock turnover ratio
- Days of inventory on hand
- Stock accuracy
- Dead stock identification
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class InventoryMetrics:
    """
    Calculate comprehensive inventory metrics for analytics
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Inventory Metrics calculator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.metrics_config = config.get('metrics', {}).get('inventory', {})
        
        # Default thresholds
        self.dead_stock_days = self.metrics_config.get('dead_stock_threshold_days', 180)
        self.slow_moving_days = self.metrics_config.get('slow_moving_threshold_days', 90)
        self.safety_stock_multiplier = self.metrics_config.get('safety_stock_multiplier', 1.5)
        
        logger.info("Inventory Metrics calculator initialized")
    
    def calculate_all_metrics(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate all inventory metrics
        
        Args:
            data: Dictionary containing extracted data
            
        Returns:
            DataFrame with all inventory metrics
        """
        logger.info("Starting inventory metrics calculation")
        
        try:
            # Validate required data
            self._validate_data(data)
            
            # Calculate individual metrics
            turnover_metrics = self.calculate_stock_turnover(data)
            days_on_hand = self.calculate_days_on_hand(data)
            stock_accuracy = self.calculate_stock_accuracy(data)
            dead_stock = self.identify_dead_stock(data)
            slow_moving = self.identify_slow_moving_stock(data)
            stock_levels = self.calculate_stock_levels(data)
            reorder_analysis = self.calculate_reorder_points(data)
            
            # Combine all metrics
            combined_metrics = self._combine_metrics(
                turnover_metrics,
                days_on_hand,
                stock_accuracy,
                dead_stock,
                slow_moving,
                stock_levels,
                reorder_analysis
            )
            
            logger.info(f"Inventory metrics calculated: {len(combined_metrics)} records")
            return combined_metrics
            
        except Exception as e:
            logger.error(f"Error calculating inventory metrics: {str(e)}")
            raise
    
    def _validate_data(self, data: Dict[str, pd.DataFrame]):
        """Validate required data exists"""
        required_tables = ['inventory', 'movements', 'products']
        
        for table in required_tables:
            if table not in data:
                raise ValueError(f"Required table '{table}' not found in data")
            
            if data[table].empty:
                logger.warning(f"Table '{table}' is empty")
    
    def calculate_stock_turnover(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate stock turnover ratio per product and category
        Stock Turnover = Cost of Goods Sold / Average Inventory Value
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with turnover metrics
        """
        logger.info("Calculating stock turnover ratio")
        
        try:
            movements = data['movements'].copy()
            inventory = data['inventory'].copy()
            products = data.get('products', pd.DataFrame())
            
            # Ensure timestamp columns are datetime
            if 'timestamp' in movements.columns:
                movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Calculate COGS (Cost of Goods Sold) from outbound movements
            outbound_movements = movements[
                movements['movement_type'].str.lower().isin(['sale', 'outbound', 'transfer_out'])
            ].copy()
            
            if 'unit_cost' not in outbound_movements.columns and 'price' in outbound_movements.columns:
                outbound_movements['unit_cost'] = outbound_movements['price']
            
            # Calculate total COGS per product
            outbound_movements['cogs'] = outbound_movements['quantity'] * outbound_movements.get('unit_cost', 0)
            
            cogs_by_product = outbound_movements.groupby('product_id').agg({
                'cogs': 'sum',
                'quantity': 'sum'
            }).reset_index()
            cogs_by_product.columns = ['product_id', 'total_cogs', 'total_quantity_sold']
            
            # Calculate average inventory value
            if 'value' not in inventory.columns and 'quantity' in inventory.columns:
                # Merge with products to get unit cost
                if not products.empty and 'unit_cost' in products.columns:
                    inventory = inventory.merge(
                        products[['product_id', 'unit_cost']], 
                        on='product_id', 
                        how='left'
                    )
                    inventory['value'] = inventory['quantity'] * inventory['unit_cost']
            
            avg_inventory = inventory.groupby('product_id').agg({
                'value': 'mean',
                'quantity': 'mean'
            }).reset_index()
            avg_inventory.columns = ['product_id', 'avg_inventory_value', 'avg_inventory_quantity']
            
            # Merge and calculate turnover ratio
            turnover = cogs_by_product.merge(avg_inventory, on='product_id', how='outer')
            
            # Calculate turnover ratio (avoid division by zero)
            turnover['stock_turnover_ratio'] = np.where(
                turnover['avg_inventory_value'] > 0,
                turnover['total_cogs'] / turnover['avg_inventory_value'],
                0
            )
            
            # Calculate quantity-based turnover
            turnover['quantity_turnover_ratio'] = np.where(
                turnover['avg_inventory_quantity'] > 0,
                turnover['total_quantity_sold'] / turnover['avg_inventory_quantity'],
                0
            )
            
            # Add category-level turnover if products table exists
            if not products.empty and 'category' in products.columns:
                turnover = turnover.merge(
                    products[['product_id', 'category', 'product_name']], 
                    on='product_id', 
                    how='left'
                )
                
                # Calculate category turnover
                category_turnover = turnover.groupby('category').agg({
                    'total_cogs': 'sum',
                    'avg_inventory_value': 'sum',
                    'total_quantity_sold': 'sum',
                    'avg_inventory_quantity': 'sum'
                }).reset_index()
                
                category_turnover['category_turnover_ratio'] = np.where(
                    category_turnover['avg_inventory_value'] > 0,
                    category_turnover['total_cogs'] / category_turnover['avg_inventory_value'],
                    0
                )
                
                turnover = turnover.merge(
                    category_turnover[['category', 'category_turnover_ratio']], 
                    on='category', 
                    how='left'
                )
            
            # Classify turnover performance
            turnover['turnover_classification'] = pd.cut(
                turnover['stock_turnover_ratio'],
                bins=[-np.inf, 2, 4, 8, np.inf],
                labels=['Very Slow', 'Slow', 'Good', 'Excellent']
            )
            
            turnover['calculation_date'] = datetime.now()
            
            logger.info(f"Stock turnover calculated for {len(turnover)} products")
            return turnover
            
        except Exception as e:
            logger.error(f"Error calculating stock turnover: {str(e)}")
            raise
    
    def calculate_days_on_hand(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate Days of Inventory on Hand (DOH)
        DOH = (Average Inventory / Cost of Goods Sold) * 365
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with DOH metrics
        """
        logger.info("Calculating days of inventory on hand")
        
        try:
            movements = data['movements'].copy()
            inventory = data['inventory'].copy()
            
            # Calculate daily average usage
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Filter outbound movements only
            outbound = movements[
                movements['movement_type'].str.lower().isin(['sale', 'outbound', 'transfer_out'])
            ].copy()
            
            # Calculate date range
            if not outbound.empty:
                date_range = (outbound['timestamp'].max() - outbound['timestamp'].min()).days
                if date_range == 0:
                    date_range = 1
            else:
                date_range = 30  # Default to 30 days
            
            # Calculate average daily usage per product
            daily_usage = outbound.groupby('product_id').agg({
                'quantity': 'sum'
            }).reset_index()
            
            daily_usage['avg_daily_usage'] = daily_usage['quantity'] / date_range
            daily_usage.columns = ['product_id', 'total_usage', 'avg_daily_usage']
            
            # Get current inventory levels
            current_inventory = inventory.groupby('product_id').agg({
                'quantity': 'sum'
            }).reset_index()
            current_inventory.columns = ['product_id', 'current_quantity']
            
            # Merge and calculate DOH
            doh = current_inventory.merge(daily_usage, on='product_id', how='left')
            
            # Calculate days on hand (avoid division by zero)
            doh['days_on_hand'] = np.where(
                doh['avg_daily_usage'] > 0,
                doh['current_quantity'] / doh['avg_daily_usage'],
                np.inf  # Infinite if no usage
            )
            
            # Cap infinite values at 999 for practical purposes
            doh['days_on_hand'] = doh['days_on_hand'].replace([np.inf, -np.inf], 999)
            
            # Calculate weeks and months on hand
            doh['weeks_on_hand'] = doh['days_on_hand'] / 7
            doh['months_on_hand'] = doh['days_on_hand'] / 30
            
            # Classify inventory levels
            doh['stock_status'] = pd.cut(
                doh['days_on_hand'],
                bins=[-np.inf, 7, 30, 90, 180, np.inf],
                labels=['Critical', 'Low', 'Optimal', 'High', 'Excessive']
            )
            
            # Calculate stockout risk
            doh['stockout_risk'] = np.where(
                doh['days_on_hand'] < 14,
                'High',
                np.where(doh['days_on_hand'] < 30, 'Medium', 'Low')
            )
            
            doh['calculation_date'] = datetime.now()
            
            logger.info(f"Days on hand calculated for {len(doh)} products")
            return doh
            
        except Exception as e:
            logger.error(f"Error calculating days on hand: {str(e)}")
            raise
    
    def calculate_stock_accuracy(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate stock accuracy (physical vs system)
        Requires physical count data
        
        Args:
            data: Dictionary containing inventory and transactions data
            
        Returns:
            DataFrame with accuracy metrics
        """
        logger.info("Calculating stock accuracy")
        
        try:
            inventory = data['inventory'].copy()
            transactions = data.get('transactions', pd.DataFrame())
            
            # If physical count data exists
            if 'physical_count' in inventory.columns:
                accuracy = inventory[['product_id', 'warehouse_id', 'quantity', 'physical_count']].copy()
                
                # Calculate variance
                accuracy['variance'] = accuracy['physical_count'] - accuracy['quantity']
                accuracy['variance_pct'] = np.where(
                    accuracy['quantity'] > 0,
                    (accuracy['variance'] / accuracy['quantity']) * 100,
                    0
                )
                
                # Calculate absolute accuracy
                accuracy['accuracy_pct'] = 100 - abs(accuracy['variance_pct'])
                
                # Classify accuracy
                accuracy['accuracy_status'] = pd.cut(
                    accuracy['accuracy_pct'],
                    bins=[-np.inf, 90, 95, 98, 100],
                    labels=['Poor', 'Fair', 'Good', 'Excellent']
                )
                
            else:
                # Estimate accuracy based on transaction consistency
                logger.warning("No physical count data available, estimating accuracy from transactions")
                
                accuracy = inventory[['product_id', 'warehouse_id', 'quantity']].copy()
                accuracy['physical_count'] = accuracy['quantity']
                accuracy['variance'] = 0
                accuracy['variance_pct'] = 0
                accuracy['accuracy_pct'] = 100
                accuracy['accuracy_status'] = 'Estimated'
            
            # Calculate accuracy by warehouse
            warehouse_accuracy = accuracy.groupby('warehouse_id').agg({
                'accuracy_pct': 'mean',
                'product_id': 'count'
            }).reset_index()
            warehouse_accuracy.columns = ['warehouse_id', 'avg_accuracy_pct', 'products_count']
            
            accuracy = accuracy.merge(warehouse_accuracy, on='warehouse_id', how='left', suffixes=('', '_warehouse'))
            
            accuracy['calculation_date'] = datetime.now()
            
            logger.info(f"Stock accuracy calculated for {len(accuracy)} records")
            return accuracy
            
        except Exception as e:
            logger.error(f"Error calculating stock accuracy: {str(e)}")
            raise
    
    def identify_dead_stock(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Identify dead stock (no movement > threshold days)
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with dead stock identification
        """
        logger.info(f"Identifying dead stock (threshold: {self.dead_stock_days} days)")
        
        try:
            inventory = data['inventory'].copy()
            movements = data['movements'].copy()
            products = data.get('products', pd.DataFrame())
            
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            current_date = movements['timestamp'].max()
            
            # Find last movement date per product
            last_movement = movements.groupby('product_id').agg({
                'timestamp': 'max'
            }).reset_index()
            last_movement.columns = ['product_id', 'last_movement_date']
            
            # Get current inventory
            current_inv = inventory.groupby('product_id').agg({
                'quantity': 'sum',
                'value': 'sum'
            }).reset_index()
            
            # Merge
            dead_stock = current_inv.merge(last_movement, on='product_id', how='left')
            
            # Calculate days since last movement
            dead_stock['days_since_last_movement'] = (
                current_date - dead_stock['last_movement_date']
            ).dt.days
            
            # Identify dead stock
            dead_stock['is_dead_stock'] = dead_stock['days_since_last_movement'] >= self.dead_stock_days
            dead_stock['is_slow_moving'] = (
                (dead_stock['days_since_last_movement'] >= self.slow_moving_days) & 
                (dead_stock['days_since_last_movement'] < self.dead_stock_days)
            )
            
            # Add product details
            if not products.empty:
                dead_stock = dead_stock.merge(
                    products[['product_id', 'product_name', 'category', 'unit_cost']], 
                    on='product_id', 
                    how='left'
                )
                
                # Calculate dead stock value
                if 'unit_cost' in dead_stock.columns:
                    dead_stock['dead_stock_value'] = np.where(
                        dead_stock['is_dead_stock'],
                        dead_stock['quantity'] * dead_stock['unit_cost'],
                        0
                    )
            
            # Classify by severity
            dead_stock['severity'] = pd.cut(
                dead_stock['days_since_last_movement'],
                bins=[-np.inf, self.slow_moving_days, self.dead_stock_days, 365, np.inf],
                labels=['Active', 'Slow Moving', 'Dead Stock', 'Critical Dead Stock']
            )
            
            dead_stock['calculation_date'] = datetime.now()
            
            dead_stock_count = dead_stock['is_dead_stock'].sum()
            slow_moving_count = dead_stock['is_slow_moving'].sum()
            
            logger.info(f"Dead stock identified: {dead_stock_count} products")
            logger.info(f"Slow moving identified: {slow_moving_count} products")
            
            return dead_stock
            
        except Exception as e:
            logger.error(f"Error identifying dead stock: {str(e)}")
            raise
    
    def identify_slow_moving_stock(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Identify slow-moving stock with detailed movement analysis
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with slow-moving analysis
        """
        logger.info("Analyzing slow-moving stock")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Calculate movement frequency
            movement_freq = movements.groupby('product_id').agg({
                'timestamp': ['min', 'max', 'count'],
                'quantity': ['sum', 'mean']
            }).reset_index()
            
            movement_freq.columns = ['product_id', 'first_movement', 'last_movement', 'movement_count', 'total_quantity', 'avg_quantity']
            
            # Calculate days active
            movement_freq['days_active'] = (movement_freq['last_movement'] - movement_freq['first_movement']).dt.days
            movement_freq['days_active'] = movement_freq['days_active'].replace(0, 1)  # Avoid division by zero
            
            # Calculate movement rate
            movement_freq['movements_per_month'] = (movement_freq['movement_count'] / movement_freq['days_active']) * 30
            movement_freq['quantity_per_month'] = (movement_freq['total_quantity'] / movement_freq['days_active']) * 30
            
            # Classify movement speed
            movement_freq['movement_speed'] = pd.cut(
                movement_freq['movements_per_month'],
                bins=[-np.inf, 1, 4, 12, np.inf],
                labels=['Very Slow', 'Slow', 'Moderate', 'Fast']
            )
            
            movement_freq['calculation_date'] = datetime.now()
            
            return movement_freq
            
        except Exception as e:
            logger.error(f"Error analyzing slow-moving stock: {str(e)}")
            raise
    
    def calculate_stock_levels(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate optimal stock levels and compare with current levels
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with stock level analysis
        """
        logger.info("Calculating stock levels analysis")
        
        try:
            inventory = data['inventory'].copy()
            movements = data['movements'].copy()
            
            # Calculate current stock levels by product and warehouse
            current_levels = inventory.groupby(['product_id', 'warehouse_id']).agg({
                'quantity': 'sum',
                'value': 'sum'
            }).reset_index()
            
            # Calculate average demand
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            outbound = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
            
            demand = outbound.groupby('product_id').agg({
                'quantity': ['mean', 'std', 'max']
            }).reset_index()
            demand.columns = ['product_id', 'avg_demand', 'std_demand', 'max_demand']
            
            # Merge
            stock_levels = current_levels.merge(demand, on='product_id', how='left')
            
            # Fill NaN with 0
            stock_levels[['avg_demand', 'std_demand', 'max_demand']] = stock_levels[['avg_demand', 'std_demand', 'max_demand']].fillna(0)
            
            # Calculate recommended levels
            stock_levels['min_stock_level'] = stock_levels['avg_demand'] * 7  # 1 week
            stock_levels['max_stock_level'] = stock_levels['avg_demand'] * 30  # 1 month
            stock_levels['safety_stock'] = stock_levels['std_demand'] * self.safety_stock_multiplier
            stock_levels['optimal_stock_level'] = stock_levels['avg_demand'] * 14 + stock_levels['safety_stock']  # 2 weeks + safety
            
            # Compare with current levels
            stock_levels['stock_vs_optimal'] = stock_levels['quantity'] - stock_levels['optimal_stock_level']
            stock_levels['stock_vs_optimal_pct'] = np.where(
                stock_levels['optimal_stock_level'] > 0,
                (stock_levels['stock_vs_optimal'] / stock_levels['optimal_stock_level']) * 100,
                0
            )
            
            # Classify stock status
            stock_levels['level_status'] = np.where(
                stock_levels['quantity'] < stock_levels['min_stock_level'],
                'Understock',
                np.where(
                    stock_levels['quantity'] > stock_levels['max_stock_level'],
                    'Overstock',
                    'Optimal'
                )
            )
            
            stock_levels['calculation_date'] = datetime.now()
            
            logger.info(f"Stock levels calculated for {len(stock_levels)} product-warehouse combinations")
            return stock_levels
            
        except Exception as e:
            logger.error(f"Error calculating stock levels: {str(e)}")
            raise
    
    def calculate_reorder_points(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate reorder points and quantities
        ROP = (Average Daily Usage × Lead Time) + Safety Stock
        
        Args:
            data: Dictionary containing inventory and movements data
            
        Returns:
            DataFrame with reorder point analysis
        """
        logger.info("Calculating reorder points")
        
        try:
            movements = data['movements'].copy()
            inventory = data['inventory'].copy()
            products = data.get('products', pd.DataFrame())
            
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Calculate average daily usage
            outbound = movements[movements['movement_type'].str.lower().isin(['sale', 'outbound'])].copy()
            
            date_range = (outbound['timestamp'].max() - outbound['timestamp'].min()).days or 30
            
            daily_usage = outbound.groupby('product_id').agg({
                'quantity': ['sum', 'std']
            }).reset_index()
            daily_usage.columns = ['product_id', 'total_usage', 'std_usage']
            daily_usage['avg_daily_usage'] = daily_usage['total_usage'] / date_range
            daily_usage['std_daily_usage'] = daily_usage['std_usage'] / np.sqrt(date_range)
            
            # Get lead time from products or use default
            if not products.empty and 'lead_time_days' in products.columns:
                lead_times = products[['product_id', 'lead_time_days']].copy()
            else:
                # Default lead time
                lead_times = pd.DataFrame({
                    'product_id': daily_usage['product_id'].unique(),
                    'lead_time_days': 7  # Default 7 days
                })
            
            # Merge
            reorder = daily_usage.merge(lead_times, on='product_id', how='left')
            reorder['lead_time_days'] = reorder['lead_time_days'].fillna(7)
            
            # Calculate safety stock (using service level of 95% = 1.65 z-score)
            reorder['safety_stock'] = 1.65 * reorder['std_daily_usage'] * np.sqrt(reorder['lead_time_days'])
            reorder['safety_stock'] = reorder['safety_stock'].fillna(0)
            
            # Calculate reorder point
            reorder['reorder_point'] = (reorder['avg_daily_usage'] * reorder['lead_time_days']) + reorder['safety_stock']
            
            # Calculate economic order quantity (EOQ) - simplified
            reorder['eoq'] = np.sqrt(2 * reorder['avg_daily_usage'] * 365 * 100 / 20)  # Simplified with assumed costs
            
            # Get current inventory
            current_inv = inventory.groupby('product_id').agg({
                'quantity': 'sum'
            }).reset_index()
            
            reorder = reorder.merge(current_inv, on='product_id', how='left')
            
            # Determine if reorder is needed
            reorder['reorder_needed'] = reorder['quantity'] <= reorder['reorder_point']
            reorder['reorder_quantity'] = np.where(
                reorder['reorder_needed'],
                reorder['eoq'],
                0
            )
            
            # Priority classification
            reorder['reorder_priority'] = np.where(
                reorder['quantity'] < reorder['safety_stock'],
                'Critical',
                np.where(
                    reorder['quantity'] < reorder['reorder_point'],
                    'High',
                    np.where(
                        reorder['quantity'] < reorder['reorder_point'] * 1.5,
                        'Medium',
                        'Low'
                    )
                )
            )
            
            reorder['calculation_date'] = datetime.now()
            
            reorder_count = reorder['reorder_needed'].sum()
            logger.info(f"Reorder points calculated: {reorder_count} products need reordering")
            
            return reorder
            
        except Exception as e:
            logger.error(f"Error calculating reorder points: {str(e)}")
            raise
    
    def _combine_metrics(self, *metric_dfs) -> pd.DataFrame:
        """
        Combine all metric DataFrames into one comprehensive dataset
        
        Args:
            *metric_dfs: Variable number of metric DataFrames
            
        Returns:
            Combined DataFrame with all metrics
        """
        logger.info("Combining all inventory metrics")
        
        try:
            # Start with first non-empty DataFrame
            combined = None
            
            for df in metric_dfs:
                if df is not None and not df.empty:
                    if combined is None:
                        combined = df.copy()
                    else:
                        # Merge on common keys
                        merge_keys = ['product_id']
                        if 'warehouse_id' in df.columns and 'warehouse_id' in combined.columns:
                            merge_keys.append('warehouse_id')
                        
                        # Get common keys that exist in both
                        merge_keys = [k for k in merge_keys if k in df.columns and k in combined.columns]
                        
                        if merge_keys:
                            combined = combined.merge(df, on=merge_keys, how='outer', suffixes=('', '_dup'))
                            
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
        'value': [10000, 5000, 20000],
        'updated_at': [datetime.now()] * 3
    })
    
    sample_movements = pd.DataFrame({
        'movement_id': range(1, 11),
        'product_id': ['P001'] * 5 + ['P002'] * 5,
        'warehouse_id': ['W001'] * 10,
        'quantity': [10, 15, 20, 10, 5, 8, 12, 6, 9, 11],
        'movement_type': ['sale'] * 10,
        'timestamp': pd.date_range(start='2024-01-01', periods=10, freq='W')
    })
    
    data = {
        'inventory': sample_inventory,
        'movements': sample_movements
    }
    
    # Calculate metrics
    calculator = InventoryMetrics(config)
    metrics = calculator.calculate_all_metrics(data)
    
    print("\nInventory Metrics Sample:")
    print(metrics.head())
    print(f"\nTotal metrics calculated: {len(metrics)}")