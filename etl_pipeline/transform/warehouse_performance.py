"""
Warehouse Performance Module
Calculates comprehensive warehouse performance metrics including:
- Utilization rate per warehouse
- In/Out efficiency
- Transfer patterns between warehouses
- Geographic distribution optimization
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class WarehousePerformance:
    """
    Calculate comprehensive warehouse performance metrics
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Warehouse Performance calculator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.performance_config = config.get('metrics', {}).get('warehouse', {})
        
        # Configuration parameters
        self.utilization_threshold = self.performance_config.get('utilization_threshold_pct', 85)
        self.efficiency_window_days = self.performance_config.get('efficiency_window_days', 30)
        
        logger.info("Warehouse Performance calculator initialized")
    
    def calculate_all_metrics(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate all warehouse performance metrics
        
        Args:
            data: Dictionary containing extracted data
            
        Returns:
            DataFrame with all warehouse performance metrics
        """
        logger.info("Starting warehouse performance calculation")
        
        try:
            # Validate required data
            self._validate_data(data)
            
            # Calculate individual metrics
            utilization = self.calculate_utilization_rate(data)
            efficiency = self.calculate_inout_efficiency(data)
            transfers = self.analyze_transfer_patterns(data)
            distribution = self.analyze_geographic_distribution(data)
            capacity = self.analyze_capacity_utilization(data)
            throughput = self.calculate_throughput_metrics(data)
            performance_score = self.calculate_performance_score(data)
            
            # Combine all metrics
            combined_metrics = self._combine_metrics(
                utilization,
                efficiency,
                transfers,
                distribution,
                capacity,
                throughput,
                performance_score
            )
            
            logger.info(f"Warehouse performance calculated: {len(combined_metrics)} records")
            return combined_metrics
            
        except Exception as e:
            logger.error(f"Error calculating warehouse performance: {str(e)}")
            raise
    
    def _validate_data(self, data: Dict[str, pd.DataFrame]):
        """Validate required data exists"""
        required_tables = ['warehouses', 'inventory', 'movements']
        
        for table in required_tables:
            if table not in data:
                logger.warning(f"Table '{table}' not found in data")
    
    def calculate_utilization_rate(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate warehouse utilization rate
        Utilization = (Used Capacity / Total Capacity) * 100
        
        Args:
            data: Dictionary containing warehouse and inventory data
            
        Returns:
            DataFrame with utilization metrics
        """
        logger.info("Calculating warehouse utilization rate")
        
        try:
            warehouses = data.get('warehouses', pd.DataFrame()).copy()
            inventory = data.get('inventory', pd.DataFrame()).copy()
            
            if warehouses.empty:
                logger.warning("Warehouses data is empty, creating default")
                unique_warehouses = inventory['warehouse_id'].unique() if not inventory.empty else []
                warehouses = pd.DataFrame({
                    'warehouse_id': unique_warehouses,
                    'capacity': 10000  # Default capacity
                })
            
            # Calculate current inventory per warehouse
            current_inventory = inventory.groupby('warehouse_id').agg({
                'quantity': 'sum',
                'value': 'sum'
            }).reset_index()
            current_inventory.columns = ['warehouse_id', 'current_quantity', 'current_value']
            
            # Merge with warehouse data
            utilization = warehouses.merge(current_inventory, on='warehouse_id', how='left')
            utilization[['current_quantity', 'current_value']] = utilization[['current_quantity', 'current_value']].fillna(0)
            
            # Calculate utilization rate
            if 'capacity' in utilization.columns:
                utilization['utilization_rate_pct'] = np.where(
                    utilization['capacity'] > 0,
                    (utilization['current_quantity'] / utilization['capacity']) * 100,
                    0
                )
            else:
                # If no capacity column, assume 10000 as default
                utilization['capacity'] = 10000
                utilization['utilization_rate_pct'] = (utilization['current_quantity'] / 10000) * 100
            
            # Calculate available capacity
            utilization['available_capacity'] = utilization['capacity'] - utilization['current_quantity']
            utilization['available_capacity_pct'] = 100 - utilization['utilization_rate_pct']
            
            # Classify utilization status
            utilization['utilization_status'] = pd.cut(
                utilization['utilization_rate_pct'],
                bins=[-np.inf, 50, 75, 90, 100, np.inf],
                labels=['Underutilized', 'Normal', 'High', 'Critical', 'Overcapacity']
            )
            
            # Calculate value density (value per unit capacity)
            utilization['value_density'] = np.where(
                utilization['capacity'] > 0,
                utilization['current_value'] / utilization['capacity'],
                0
            )
            
            utilization['calculation_date'] = datetime.now()
            
            logger.info(f"Utilization calculated for {len(utilization)} warehouses")
            return utilization
            
        except Exception as e:
            logger.error(f"Error calculating utilization rate: {str(e)}")
            raise
    
    def calculate_inout_efficiency(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate inbound/outbound efficiency metrics
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with efficiency metrics
        """
        logger.info("Calculating in/out efficiency")
        
        try:
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if movements.empty:
                logger.warning("Movements data is empty")
                return pd.DataFrame()
            
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            movements['date'] = movements['timestamp'].dt.date
            
            # Separate inbound and outbound movements
            movements['movement_category'] = movements['movement_type'].str.lower().apply(
                lambda x: 'inbound' if x in ['inbound', 'purchase', 'transfer_in', 'return'] 
                else 'outbound' if x in ['outbound', 'sale', 'transfer_out'] 
                else 'other'
            )
            
            # Daily aggregation per warehouse
            daily_movements = movements.groupby(['warehouse_id', 'date', 'movement_category']).agg({
                'quantity': 'sum',
                'movement_id': 'count'
            }).reset_index()
            daily_movements.columns = ['warehouse_id', 'date', 'movement_category', 'total_quantity', 'transaction_count']
            
            # Pivot to get inbound and outbound in separate columns
            pivot_data = daily_movements.pivot_table(
                index=['warehouse_id', 'date'],
                columns='movement_category',
                values=['total_quantity', 'transaction_count'],
                fill_value=0
            ).reset_index()
            
            # Flatten column names
            pivot_data.columns = ['_'.join(col).strip('_') if col[1] else col[0] for col in pivot_data.columns.values]
            
            # Calculate efficiency metrics per warehouse
            efficiency = pivot_data.groupby('warehouse_id').agg({
                'total_quantity_inbound': 'sum',
                'total_quantity_outbound': 'sum',
                'transaction_count_inbound': 'sum',
                'transaction_count_outbound': 'sum'
            }).reset_index()
            
            # Calculate throughput
            efficiency['total_throughput'] = efficiency['total_quantity_inbound'] + efficiency['total_quantity_outbound']
            
            # Calculate average quantities per transaction
            efficiency['avg_inbound_per_transaction'] = np.where(
                efficiency['transaction_count_inbound'] > 0,
                efficiency['total_quantity_inbound'] / efficiency['transaction_count_inbound'],
                0
            )
            
            efficiency['avg_outbound_per_transaction'] = np.where(
                efficiency['transaction_count_outbound'] > 0,
                efficiency['total_quantity_outbound'] / efficiency['transaction_count_outbound'],
                0
            )
            
            # Calculate in/out ratio
            efficiency['inout_ratio'] = np.where(
                efficiency['total_quantity_outbound'] > 0,
                efficiency['total_quantity_inbound'] / efficiency['total_quantity_outbound'],
                np.inf
            )
            
            # Classify balance status
            efficiency['balance_status'] = np.where(
                efficiency['inout_ratio'] > 1.2,
                'Accumulating',
                np.where(
                    efficiency['inout_ratio'] < 0.8,
                    'Depleting',
                    'Balanced'
                )
            )
            
            # Calculate processing efficiency (transactions per day)
            date_range = (movements['timestamp'].max() - movements['timestamp'].min()).days or 1
            efficiency['transactions_per_day'] = (efficiency['transaction_count_inbound'] + efficiency['transaction_count_outbound']) / date_range
            efficiency['quantity_per_day'] = efficiency['total_throughput'] / date_range
            
            # Efficiency score (0-100)
            max_throughput = efficiency['total_throughput'].max()
            efficiency['efficiency_score'] = np.where(
                max_throughput > 0,
                (efficiency['total_throughput'] / max_throughput) * 100,
                0
            )
            
            efficiency['calculation_date'] = datetime.now()
            
            logger.info(f"Efficiency calculated for {len(efficiency)} warehouses")
            return efficiency
            
        except Exception as e:
            logger.error(f"Error calculating in/out efficiency: {str(e)}")
            raise
    
    def analyze_transfer_patterns(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Analyze transfer patterns between warehouses
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with transfer pattern analysis
        """
        logger.info("Analyzing transfer patterns")
        
        try:
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if movements.empty:
                logger.warning("Movements data is empty")
                return pd.DataFrame()
            
            # Filter transfer movements
            transfers = movements[
                movements['movement_type'].str.lower().isin(['transfer_in', 'transfer_out', 'transfer'])
            ].copy()
            
            if transfers.empty:
                logger.warning("No transfer movements found")
                return pd.DataFrame()
            
            # Analyze transfers by source and destination
            if 'source_warehouse_id' in transfers.columns and 'destination_warehouse_id' in transfers.columns:
                transfer_patterns = transfers.groupby(['source_warehouse_id', 'destination_warehouse_id']).agg({
                    'quantity': ['sum', 'mean', 'count'],
                    'movement_id': 'count'
                }).reset_index()
                
                transfer_patterns.columns = ['source_warehouse', 'destination_warehouse', 'total_quantity', 'avg_quantity', 'quantity_count', 'transfer_count']
            else:
                # Fallback: analyze by warehouse_id and movement_type
                transfer_out = transfers[transfers['movement_type'].str.lower() == 'transfer_out'].copy()
                transfer_in = transfers[transfers['movement_type'].str.lower() == 'transfer_in'].copy()
                
                transfer_patterns = pd.DataFrame()
                
                # Aggregate transfers per warehouse
                if not transfer_out.empty:
                    out_summary = transfer_out.groupby('warehouse_id').agg({
                        'quantity': ['sum', 'count']
                    }).reset_index()
                    out_summary.columns = ['warehouse_id', 'total_transfer_out', 'transfer_out_count']
                    transfer_patterns = out_summary
                
                if not transfer_in.empty:
                    in_summary = transfer_in.groupby('warehouse_id').agg({
                        'quantity': ['sum', 'count']
                    }).reset_index()
                    in_summary.columns = ['warehouse_id', 'total_transfer_in', 'transfer_in_count']
                    
                    if transfer_patterns.empty:
                        transfer_patterns = in_summary
                    else:
                        transfer_patterns = transfer_patterns.merge(in_summary, on='warehouse_id', how='outer')
                
                transfer_patterns = transfer_patterns.fillna(0)
            
            # Calculate transfer frequency
            if 'timestamp' in transfers.columns:
                transfers['timestamp'] = pd.to_datetime(transfers['timestamp'])
                date_range = (transfers['timestamp'].max() - transfers['timestamp'].min()).days or 1
                
                if 'source_warehouse' in transfer_patterns.columns:
                    # Per route frequency
                    transfer_patterns['transfers_per_day'] = transfer_patterns['transfer_count'] / date_range
                else:
                    # Per warehouse frequency
                    if 'transfer_out_count' in transfer_patterns.columns:
                        transfer_patterns['transfers_out_per_day'] = transfer_patterns['transfer_out_count'] / date_range
                    if 'transfer_in_count' in transfer_patterns.columns:
                        transfer_patterns['transfers_in_per_day'] = transfer_patterns['transfer_in_count'] / date_range
            
            # Identify major transfer routes (top 80% of volume)
            if 'total_quantity' in transfer_patterns.columns:
                transfer_patterns = transfer_patterns.sort_values('total_quantity', ascending=False)
                transfer_patterns['cumulative_pct'] = (transfer_patterns['total_quantity'].cumsum() / transfer_patterns['total_quantity'].sum()) * 100
                transfer_patterns['is_major_route'] = transfer_patterns['cumulative_pct'] <= 80
            
            transfer_patterns['calculation_date'] = datetime.now()
            
            logger.info(f"Transfer patterns analyzed: {len(transfer_patterns)} routes/warehouses")
            return transfer_patterns
            
        except Exception as e:
            logger.error(f"Error analyzing transfer patterns: {str(e)}")
            raise
    
    def analyze_geographic_distribution(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Analyze geographic distribution and optimization opportunities
        
        Args:
            data: Dictionary containing warehouse and inventory data
            
        Returns:
            DataFrame with geographic distribution analysis
        """
        logger.info("Analyzing geographic distribution")
        
        try:
            warehouses = data.get('warehouses', pd.DataFrame()).copy()
            inventory = data.get('inventory', pd.DataFrame()).copy()
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if warehouses.empty:
                logger.warning("Warehouses data is empty")
                return pd.DataFrame()
            
            # Calculate inventory distribution
            inventory_dist = inventory.groupby('warehouse_id').agg({
                'quantity': 'sum',
                'value': 'sum'
            }).reset_index()
            inventory_dist.columns = ['warehouse_id', 'total_inventory_qty', 'total_inventory_value']
            
            # Merge with warehouse data
            distribution = warehouses.merge(inventory_dist, on='warehouse_id', how='left')
            distribution[['total_inventory_qty', 'total_inventory_value']] = distribution[['total_inventory_qty', 'total_inventory_value']].fillna(0)
            
            # Calculate distribution percentages
            total_qty = distribution['total_inventory_qty'].sum()
            total_value = distribution['total_inventory_value'].sum()
            
            distribution['qty_distribution_pct'] = np.where(
                total_qty > 0,
                (distribution['total_inventory_qty'] / total_qty) * 100,
                0
            )
            
            distribution['value_distribution_pct'] = np.where(
                total_value > 0,
                (distribution['total_inventory_value'] / total_value) * 100,
                0
            )
            
            # Calculate demand by warehouse (from movements)
            if not movements.empty:
                movements['timestamp'] = pd.to_datetime(movements['timestamp'])
                date_range = (movements['timestamp'].max() - movements['timestamp'].min()).days or 1
                
                demand = movements[
                    movements['movement_type'].str.lower().isin(['sale', 'outbound'])
                ].groupby('warehouse_id').agg({
                    'quantity': 'sum'
                }).reset_index()
                demand.columns = ['warehouse_id', 'total_demand']
                demand['daily_demand'] = demand['total_demand'] / date_range
                
                distribution = distribution.merge(demand, on='warehouse_id', how='left')
                distribution[['total_demand', 'daily_demand']] = distribution[['total_demand', 'daily_demand']].fillna(0)
                
                # Calculate inventory-to-demand ratio
                distribution['inventory_to_demand_ratio'] = np.where(
                    distribution['total_demand'] > 0,
                    distribution['total_inventory_qty'] / distribution['total_demand'],
                    np.inf
                )
                
                # Days of supply
                distribution['days_of_supply'] = np.where(
                    distribution['daily_demand'] > 0,
                    distribution['total_inventory_qty'] / distribution['daily_demand'],
                    999
                )
            
            # Geographic concentration (Herfindahl index)
            if len(distribution) > 1:
                herfindahl_qty = (distribution['qty_distribution_pct'] ** 2).sum()
                herfindahl_value = (distribution['value_distribution_pct'] ** 2).sum()
                
                # Normalize to 0-100 scale
                n = len(distribution)
                concentration_qty = ((herfindahl_qty - (10000 / n)) / (10000 - (10000 / n))) * 100 if n > 1 else 0
                concentration_value = ((herfindahl_value - (10000 / n)) / (10000 - (10000 / n))) * 100 if n > 1 else 0
            else:
                concentration_qty = concentration_value = 100
            
            # Add concentration metrics to each warehouse
            distribution['qty_concentration_index'] = concentration_qty
            distribution['value_concentration_index'] = concentration_value
            
            # Classify distribution status
            distribution['distribution_status'] = pd.cut(
                distribution['qty_distribution_pct'],
                bins=[-np.inf, 5, 15, 30, np.inf],
                labels=['Minor', 'Secondary', 'Major', 'Primary']
            )
            
            distribution['calculation_date'] = datetime.now()
            
            logger.info(f"Geographic distribution analyzed for {len(distribution)} warehouses")
            return distribution
            
        except Exception as e:
            logger.error(f"Error analyzing geographic distribution: {str(e)}")
            raise
    
    def analyze_capacity_utilization(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Analyze capacity utilization over time
        
        Args:
            data: Dictionary containing warehouse and inventory data
            
        Returns:
            DataFrame with capacity utilization trends
        """
        logger.info("Analyzing capacity utilization")
        
        try:
            warehouses = data.get('warehouses', pd.DataFrame()).copy()
            inventory = data.get('inventory', pd.DataFrame()).copy()
            
            if warehouses.empty or inventory.empty:
                logger.warning("Insufficient data for capacity analysis")
                return pd.DataFrame()
            
            # Current utilization
            current_util = inventory.groupby('warehouse_id').agg({
                'quantity': 'sum'
            }).reset_index()
            
            capacity_analysis = warehouses.merge(current_util, on='warehouse_id', how='left')
            capacity_analysis['quantity'] = capacity_analysis['quantity'].fillna(0)
            
            # Set default capacity if not present
            if 'capacity' not in capacity_analysis.columns:
                capacity_analysis['capacity'] = 10000
            
            # Calculate utilization metrics
            capacity_analysis['current_utilization_pct'] = np.where(
                capacity_analysis['capacity'] > 0,
                (capacity_analysis['quantity'] / capacity_analysis['capacity']) * 100,
                0
            )
            
            # Calculate headroom
            capacity_analysis['headroom_units'] = capacity_analysis['capacity'] - capacity_analysis['quantity']
            capacity_analysis['headroom_pct'] = 100 - capacity_analysis['current_utilization_pct']
            
            # Risk assessment
            capacity_analysis['capacity_risk'] = np.where(
                capacity_analysis['current_utilization_pct'] > 95,
                'Critical - Immediate Expansion Needed',
                np.where(
                    capacity_analysis['current_utilization_pct'] > 85,
                    'High - Plan Expansion',
                    np.where(
                        capacity_analysis['current_utilization_pct'] > 70,
                        'Medium - Monitor',
                        'Low - Adequate Capacity'
                    )
                )
            )
            
            # Efficiency classification
            capacity_analysis['capacity_efficiency'] = pd.cut(
                capacity_analysis['current_utilization_pct'],
                bins=[-np.inf, 30, 60, 85, 95, np.inf],
                labels=['Underutilized', 'Below Optimal', 'Optimal', 'Near Capacity', 'Overcapacity']
            )
            
            capacity_analysis['calculation_date'] = datetime.now()
            
            logger.info(f"Capacity utilization analyzed for {len(capacity_analysis)} warehouses")
            return capacity_analysis
            
        except Exception as e:
            logger.error(f"Error analyzing capacity utilization: {str(e)}")
            raise
    
    def calculate_throughput_metrics(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate warehouse throughput metrics
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with throughput metrics
        """
        logger.info("Calculating throughput metrics")
        
        try:
            movements = data.get('movements', pd.DataFrame()).copy()
            
            if movements.empty:
                logger.warning("Movements data is empty")
                return pd.DataFrame()
            
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Calculate date range
            date_range = (movements['timestamp'].max() - movements['timestamp'].min()).days or 1
            
            # Throughput metrics per warehouse
            throughput = movements.groupby('warehouse_id').agg({
                'quantity': 'sum',
                'movement_id': 'count'
            }).reset_index()
            throughput.columns = ['warehouse_id', 'total_quantity', 'total_transactions']
            
            # Calculate rates
            throughput['daily_throughput_qty'] = throughput['total_quantity'] / date_range
            throughput['daily_throughput_transactions'] = throughput['total_transactions'] / date_range
            throughput['weekly_throughput_qty'] = throughput['daily_throughput_qty'] * 7
            throughput['monthly_throughput_qty'] = throughput['daily_throughput_qty'] * 30
            
            # Average per transaction
            throughput['avg_qty_per_transaction'] = np.where(
                throughput['total_transactions'] > 0,
                throughput['total_quantity'] / throughput['total_transactions'],
                0
            )
            
            # Classify throughput level
            max_throughput = throughput['daily_throughput_qty'].max()
            throughput['throughput_level'] = pd.cut(
                throughput['daily_throughput_qty'],
                bins=[-np.inf, max_throughput * 0.25, max_throughput * 0.5, max_throughput * 0.75, np.inf],
                labels=['Low', 'Medium', 'High', 'Very High']
            )
            
            throughput['calculation_date'] = datetime.now()
            
            logger.info(f"Throughput calculated for {len(throughput)} warehouses")
            return throughput
            
        except Exception as e:
            logger.error(f"Error calculating throughput metrics: {str(e)}")
            raise
    
    def calculate_performance_score(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate overall warehouse performance score
        
        Args:
            data: Dictionary containing all warehouse data
            
        Returns:
            DataFrame with performance scores
        """
        logger.info("Calculating warehouse performance scores")
        
        try:
            warehouses = data.get('warehouses', pd.DataFrame()).copy()
            
            if warehouses.empty:
                logger.warning("Warehouses data is empty")
                return pd.DataFrame()
            
            # Get other metrics for scoring
            utilization = self.calculate_utilization_rate(data)
            efficiency = self.calculate_inout_efficiency(data)
            throughput = self.calculate_throughput_metrics(data)
            
            # Start with warehouse IDs
            performance = pd.DataFrame({'warehouse_id': warehouses['warehouse_id'].unique()})
            
            # Merge metrics
            if not utilization.empty:
                performance = performance.merge(
                    utilization[['warehouse_id', 'utilization_rate_pct']], 
                    on='warehouse_id', 
                    how='left'
                )
            
            if not efficiency.empty:
                performance = performance.merge(
                    efficiency[['warehouse_id', 'efficiency_score']], 
                    on='warehouse_id', 
                    how='left'
                )
            
            if not throughput.empty:
                # Normalize throughput to 0-100
                max_throughput = throughput['daily_throughput_qty'].max()
                throughput['throughput_score'] = np.where(
                    max_throughput > 0,
                    (throughput['daily_throughput_qty'] / max_throughput) * 100,
                    0
                )
                performance = performance.merge(
                    throughput[['warehouse_id', 'throughput_score']], 
                    on='warehouse_id', 
                    how='left'
                )
            
            # Fill missing values
            performance = performance.fillna(0)
            
            # Calculate composite score (weighted average)
            weights = {
                'utilization_rate_pct': 0.3,
                'efficiency_score': 0.4,
                'throughput_score': 0.3
            }
            
            performance['performance_score'] = 0
            for metric, weight in weights.items():
                if metric in performance.columns:
                    performance['performance_score'] += performance[metric] * weight
            
            # Normalize utilization (optimal is 75-85%)
            if 'utilization_rate_pct' in performance.columns:
                performance['utilization_score'] = performance['utilization_rate_pct'].apply(
                    lambda x: 100 if 75 <= x <= 85 
                    else 100 - abs(x - 80) if x < 75 
                    else 100 - (x - 85) * 2 if x > 85 
                    else 0
                )
                # Recalculate with adjusted utilization
                performance['performance_score'] = (
                    performance['utilization_score'] * 0.3 +
                    performance.get('efficiency_score', 0) * 0.4 +
                    performance.get('throughput_score', 0) * 0.3
                )
            
            # Grade performance
            performance['performance_grade'] = pd.cut(
                performance['performance_score'],
                bins=[-np.inf, 40, 60, 75, 90, 100],
                labels=['F', 'C', 'B', 'A', 'A+']
            )
            
            # Add recommendations
            performance['recommendation'] = performance.apply(
                lambda row: self._generate_recommendation(row), axis=1
            )
            
            performance['calculation_date'] = datetime.now()
            
            logger.info(f"Performance scores calculated for {len(performance)} warehouses")
            return performance
            
        except Exception as e:
            logger.error(f"Error calculating performance score: {str(e)}")
            raise