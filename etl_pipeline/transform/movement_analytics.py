"""
Movement Analytics Module
Calculates comprehensive movement analytics including:
- Average daily movement per product
- Peak periods identification
- Movement trends (daily, weekly, monthly)
- Seasonal patterns detection
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from scipy import stats
from scipy.signal import find_peaks
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class MovementAnalytics:
    """
    Calculate comprehensive movement analytics for inventory
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Movement Analytics calculator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.analytics_config = config.get('analytics', {}).get('movement', {})
        
        # Configuration parameters
        self.peak_threshold = self.analytics_config.get('peak_threshold_percentile', 90)
        self.seasonality_window = self.analytics_config.get('seasonality_window_days', 30)
        self.trend_window = self.analytics_config.get('trend_window_days', 7)
        
        logger.info("Movement Analytics calculator initialized")
    
    def calculate_all_analytics(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate all movement analytics
        
        Args:
            data: Dictionary containing extracted data
            
        Returns:
            DataFrame with all movement analytics
        """
        logger.info("Starting movement analytics calculation")
        
        try:
            # Validate required data
            self._validate_data(data)
            
            # Calculate individual analytics
            daily_movement = self.calculate_daily_movement(data)
            peak_periods = self.identify_peak_periods(data)
            trends = self.calculate_movement_trends(data)
            seasonality = self.detect_seasonal_patterns(data)
            velocity = self.calculate_movement_velocity(data)
            patterns = self.analyze_movement_patterns(data)
            forecasts = self.generate_movement_forecast(data)
            
            # Combine all analytics
            combined_analytics = self._combine_analytics(
                daily_movement,
                peak_periods,
                trends,
                seasonality,
                velocity,
                patterns,
                forecasts
            )
            
            logger.info(f"Movement analytics calculated: {len(combined_analytics)} records")
            return combined_analytics
            
        except Exception as e:
            logger.error(f"Error calculating movement analytics: {str(e)}")
            raise
    
    def _validate_data(self, data: Dict[str, pd.DataFrame]):
        """Validate required data exists"""
        if 'movements' not in data:
            raise ValueError("Required table 'movements' not found in data")
        
        if data['movements'].empty:
            raise ValueError("Movements data is empty")
        
        required_cols = ['product_id', 'quantity', 'timestamp']
        missing_cols = set(required_cols) - set(data['movements'].columns)
        
        if missing_cols:
            raise ValueError(f"Missing required columns in movements: {missing_cols}")
    
    def calculate_daily_movement(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate average daily movement statistics per product
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with daily movement metrics
        """
        logger.info("Calculating daily movement statistics")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            movements['date'] = movements['timestamp'].dt.date
            
            # Daily aggregation per product
            daily_agg = movements.groupby(['product_id', 'date']).agg({
                'quantity': ['sum', 'count', 'mean'],
                'movement_id': 'count'
            }).reset_index()
            
            daily_agg.columns = ['product_id', 'date', 'total_quantity', 'transaction_count', 'avg_quantity_per_transaction', 'movement_count']
            
            # Calculate statistics per product
            daily_stats = daily_agg.groupby('product_id').agg({
                'total_quantity': ['mean', 'std', 'min', 'max', 'median'],
                'transaction_count': ['mean', 'sum'],
                'movement_count': 'sum'
            }).reset_index()
            
            daily_stats.columns = [
                'product_id', 
                'avg_daily_quantity', 
                'std_daily_quantity',
                'min_daily_quantity',
                'max_daily_quantity',
                'median_daily_quantity',
                'avg_daily_transactions',
                'total_transactions',
                'total_movements'
            ]
            
            # Calculate coefficient of variation (volatility measure)
            daily_stats['movement_volatility'] = np.where(
                daily_stats['avg_daily_quantity'] > 0,
                (daily_stats['std_daily_quantity'] / daily_stats['avg_daily_quantity']) * 100,
                0
            )
            
            # Classify movement consistency
            daily_stats['movement_consistency'] = pd.cut(
                daily_stats['movement_volatility'],
                bins=[-np.inf, 20, 50, 100, np.inf],
                labels=['Very Consistent', 'Consistent', 'Variable', 'Highly Variable']
            )
            
            # Calculate active days
            active_days = daily_agg.groupby('product_id')['date'].nunique().reset_index()
            active_days.columns = ['product_id', 'active_days']
            
            daily_stats = daily_stats.merge(active_days, on='product_id', how='left')
            
            # Calculate movement frequency (movements per active day)
            daily_stats['movement_frequency'] = daily_stats['total_movements'] / daily_stats['active_days']
            
            daily_stats['calculation_date'] = datetime.now()
            
            logger.info(f"Daily movement calculated for {len(daily_stats)} products")
            return daily_stats
            
        except Exception as e:
            logger.error(f"Error calculating daily movement: {str(e)}")
            raise
    
    def identify_peak_periods(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Identify peak movement periods (hours, days, weeks)
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with peak period analysis
        """
        logger.info("Identifying peak periods")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Extract time components
            movements['hour'] = movements['timestamp'].dt.hour
            movements['day_of_week'] = movements['timestamp'].dt.day_name()
            movements['week'] = movements['timestamp'].dt.isocalendar().week
            movements['month'] = movements['timestamp'].dt.month
            movements['month_name'] = movements['timestamp'].dt.month_name()
            
            peak_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                # Hourly peaks
                hourly = product_movements.groupby('hour')['quantity'].sum()
                peak_hour = hourly.idxmax() if not hourly.empty else None
                peak_hour_quantity = hourly.max() if not hourly.empty else 0
                
                # Daily peaks (day of week)
                daily = product_movements.groupby('day_of_week')['quantity'].sum()
                peak_day = daily.idxmax() if not daily.empty else None
                peak_day_quantity = daily.max() if not daily.empty else 0
                
                # Weekly peaks
                weekly = product_movements.groupby('week')['quantity'].sum()
                peak_week = weekly.idxmax() if not weekly.empty else None
                peak_week_quantity = weekly.max() if not weekly.empty else 0
                
                # Monthly peaks
                monthly = product_movements.groupby('month_name')['quantity'].sum()
                peak_month = monthly.idxmax() if not monthly.empty else None
                peak_month_quantity = monthly.max() if not monthly.empty else 0
                
                # Calculate peak threshold (90th percentile by default)
                threshold = product_movements['quantity'].quantile(self.peak_threshold / 100)
                peak_count = len(product_movements[product_movements['quantity'] >= threshold])
                
                peak_analysis.append({
                    'product_id': product_id,
                    'peak_hour': peak_hour,
                    'peak_hour_quantity': peak_hour_quantity,
                    'peak_day_of_week': peak_day,
                    'peak_day_quantity': peak_day_quantity,
                    'peak_week': peak_week,
                    'peak_week_quantity': peak_week_quantity,
                    'peak_month': peak_month,
                    'peak_month_quantity': peak_month_quantity,
                    'peak_threshold': threshold,
                    'peak_occurrences': peak_count,
                    'total_movements': len(product_movements)
                })
            
            peak_df = pd.DataFrame(peak_analysis)
            
            # Calculate peak intensity
            peak_df['peak_intensity'] = np.where(
                peak_df['total_movements'] > 0,
                (peak_df['peak_occurrences'] / peak_df['total_movements']) * 100,
                0
            )
            
            # Classify peak pattern
            peak_df['peak_pattern'] = pd.cut(
                peak_df['peak_intensity'],
                bins=[-np.inf, 5, 15, 30, np.inf],
                labels=['Stable', 'Moderate Peaks', 'High Peaks', 'Extreme Peaks']
            )
            
            peak_df['calculation_date'] = datetime.now()
            
            logger.info(f"Peak periods identified for {len(peak_df)} products")
            return peak_df
            
        except Exception as e:
            logger.error(f"Error identifying peak periods: {str(e)}")
            raise
    
    def calculate_movement_trends(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate movement trends (daily, weekly, monthly)
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with trend analysis
        """
        logger.info("Calculating movement trends")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            movements['date'] = movements['timestamp'].dt.date
            
            trend_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                # Daily trend
                daily = product_movements.groupby('date')['quantity'].sum().reset_index()
                daily = daily.sort_values('date')
                
                if len(daily) > 1:
                    # Calculate trend using linear regression
                    x = np.arange(len(daily))
                    y = daily['quantity'].values
                    
                    # Daily trend
                    slope_daily, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                    trend_direction_daily = 'Increasing' if slope_daily > 0 else 'Decreasing' if slope_daily < 0 else 'Stable'
                    
                    # Weekly trend
                    if len(daily) >= 7:
                        weekly = daily.set_index('date').resample('W')['quantity'].sum().reset_index()
                        if len(weekly) > 1:
                            x_weekly = np.arange(len(weekly))
                            y_weekly = weekly['quantity'].values
                            slope_weekly, _, r_value_weekly, _, _ = stats.linregress(x_weekly, y_weekly)
                            trend_direction_weekly = 'Increasing' if slope_weekly > 0 else 'Decreasing' if slope_weekly < 0 else 'Stable'
                        else:
                            slope_weekly = 0
                            r_value_weekly = 0
                            trend_direction_weekly = 'Insufficient Data'
                    else:
                        slope_weekly = 0
                        r_value_weekly = 0
                        trend_direction_weekly = 'Insufficient Data'
                    
                    # Monthly trend
                    if len(daily) >= 30:
                        monthly = daily.set_index('date').resample('M')['quantity'].sum().reset_index()
                        if len(monthly) > 1:
                            x_monthly = np.arange(len(monthly))
                            y_monthly = monthly['quantity'].values
                            slope_monthly, _, r_value_monthly, _, _ = stats.linregress(x_monthly, y_monthly)
                            trend_direction_monthly = 'Increasing' if slope_monthly > 0 else 'Decreasing' if slope_monthly < 0 else 'Stable'
                        else:
                            slope_monthly = 0
                            r_value_monthly = 0
                            trend_direction_monthly = 'Insufficient Data'
                    else:
                        slope_monthly = 0
                        r_value_monthly = 0
                        trend_direction_monthly = 'Insufficient Data'
                    
                    # Calculate growth rate
                    recent_avg = daily.tail(7)['quantity'].mean()
                    older_avg = daily.head(7)['quantity'].mean()
                    growth_rate = ((recent_avg - older_avg) / older_avg * 100) if older_avg > 0 else 0
                    
                else:
                    slope_daily = slope_weekly = slope_monthly = 0
                    r_value = r_value_weekly = r_value_monthly = 0
                    trend_direction_daily = trend_direction_weekly = trend_direction_monthly = 'Insufficient Data'
                    growth_rate = 0
                
                trend_analysis.append({
                    'product_id': product_id,
                    'daily_trend_slope': slope_daily,
                    'daily_trend_direction': trend_direction_daily,
                    'daily_trend_strength': abs(r_value),
                    'weekly_trend_slope': slope_weekly,
                    'weekly_trend_direction': trend_direction_weekly,
                    'weekly_trend_strength': abs(r_value_weekly),
                    'monthly_trend_slope': slope_monthly,
                    'monthly_trend_direction': trend_direction_monthly,
                    'monthly_trend_strength': abs(r_value_monthly),
                    'growth_rate_pct': growth_rate,
                    'data_points': len(daily)
                })
            
            trend_df = pd.DataFrame(trend_analysis)
            
            # Overall trend classification
            trend_df['overall_trend'] = trend_df.apply(
                lambda row: self._classify_overall_trend(row), axis=1
            )
            
            trend_df['calculation_date'] = datetime.now()
            
            logger.info(f"Movement trends calculated for {len(trend_df)} products")
            return trend_df
            
        except Exception as e:
            logger.error(f"Error calculating movement trends: {str(e)}")
            raise
    
    def _classify_overall_trend(self, row) -> str:
        """Classify overall trend based on multiple timeframes"""
        trends = [row['daily_trend_direction'], row['weekly_trend_direction'], row['monthly_trend_direction']]
        
        if trends.count('Increasing') >= 2:
            return 'Strong Upward Trend'
        elif trends.count('Decreasing') >= 2:
            return 'Strong Downward Trend'
        elif trends.count('Increasing') == 1 and trends.count('Decreasing') == 0:
            return 'Moderate Upward Trend'
        elif trends.count('Decreasing') == 1 and trends.count('Increasing') == 0:
            return 'Moderate Downward Trend'
        else:
            return 'Mixed/Stable Trend'
    
    def detect_seasonal_patterns(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Detect seasonal patterns in movements
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with seasonality analysis
        """
        logger.info("Detecting seasonal patterns")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Extract seasonal components
            movements['quarter'] = movements['timestamp'].dt.quarter
            movements['month'] = movements['timestamp'].dt.month
            movements['week_of_year'] = movements['timestamp'].dt.isocalendar().week
            movements['day_of_week'] = movements['timestamp'].dt.dayofweek
            movements['is_weekend'] = movements['day_of_week'].isin([5, 6])
            
            seasonality_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                # Quarterly seasonality
                quarterly = product_movements.groupby('quarter')['quantity'].agg(['sum', 'mean', 'std'])
                quarterly_cv = quarterly['std'].mean() / quarterly['mean'].mean() if quarterly['mean'].mean() > 0 else 0
                peak_quarter = quarterly['sum'].idxmax() if not quarterly.empty else None
                
                # Monthly seasonality
                monthly = product_movements.groupby('month')['quantity'].agg(['sum', 'mean', 'std'])
                monthly_cv = monthly['std'].mean() / monthly['mean'].mean() if monthly['mean'].mean() > 0 else 0
                peak_month = monthly['sum'].idxmax() if not monthly.empty else None
                
                # Weekly seasonality
                weekly = product_movements.groupby('week_of_year')['quantity'].agg(['sum', 'mean', 'std'])
                weekly_cv = weekly['std'].mean() / weekly['mean'].mean() if weekly['mean'].mean() > 0 else 0
                
                # Day of week seasonality
                dow = product_movements.groupby('day_of_week')['quantity'].agg(['sum', 'mean'])
                peak_day = dow['sum'].idxmax() if not dow.empty else None
                
                # Weekend vs weekday comparison
                weekend_avg = product_movements[product_movements['is_weekend']]['quantity'].mean()
                weekday_avg = product_movements[~product_movements['is_weekend']]['quantity'].mean()
                weekend_factor = weekend_avg / weekday_avg if weekday_avg > 0 else 1
                
                # Detect seasonality strength
                seasonality_score = (quarterly_cv + monthly_cv + weekly_cv) / 3
                
                seasonality_analysis.append({
                    'product_id': product_id,
                    'has_seasonality': seasonality_score > 0.3,
                    'seasonality_score': seasonality_score,
                    'peak_quarter': peak_quarter,
                    'peak_month': peak_month,
                    'peak_day_of_week': peak_day,
                    'quarterly_coefficient_variation': quarterly_cv,
                    'monthly_coefficient_variation': monthly_cv,
                    'weekly_coefficient_variation': weekly_cv,
                    'weekend_factor': weekend_factor,
                    'weekend_avg_quantity': weekend_avg,
                    'weekday_avg_quantity': weekday_avg
                })
            
            seasonality_df = pd.DataFrame(seasonality_analysis)
            
            # Classify seasonality strength
            seasonality_df['seasonality_strength'] = pd.cut(
                seasonality_df['seasonality_score'],
                bins=[-np.inf, 0.3, 0.6, 1.0, np.inf],
                labels=['No Seasonality', 'Weak', 'Moderate', 'Strong']
            )
            
            # Classify weekend pattern
            seasonality_df['weekend_pattern'] = np.where(
                seasonality_df['weekend_factor'] > 1.2,
                'Weekend Peak',
                np.where(
                    seasonality_df['weekend_factor'] < 0.8,
                    'Weekday Peak',
                    'Balanced'
                )
            )
            
            seasonality_df['calculation_date'] = datetime.now()
            
            logger.info(f"Seasonal patterns detected for {len(seasonality_df)} products")
            return seasonality_df
            
        except Exception as e:
            logger.error(f"Error detecting seasonal patterns: {str(e)}")
            raise
    
    def calculate_movement_velocity(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate movement velocity (speed of inventory turnover)
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with velocity metrics
        """
        logger.info("Calculating movement velocity")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            
            # Sort by timestamp
            movements = movements.sort_values('timestamp')
            
            velocity_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                if len(product_movements) > 1:
                    # Calculate time between movements
                    product_movements['time_diff'] = product_movements['timestamp'].diff()
                    product_movements['hours_between_movements'] = product_movements['time_diff'].dt.total_seconds() / 3600
                    
                    avg_hours = product_movements['hours_between_movements'].mean()
                    min_hours = product_movements['hours_between_movements'].min()
                    max_hours = product_movements['hours_between_movements'].max()
                    
                    # Calculate velocity score (movements per day)
                    total_days = (product_movements['timestamp'].max() - product_movements['timestamp'].min()).days or 1
                    velocity_score = len(product_movements) / total_days
                    
                    # Calculate quantity velocity (units per day)
                    total_quantity = product_movements['quantity'].sum()
                    quantity_velocity = total_quantity / total_days
                    
                else:
                    avg_hours = min_hours = max_hours = 0
                    velocity_score = 0
                    quantity_velocity = 0
                
                velocity_analysis.append({
                    'product_id': product_id,
                    'avg_hours_between_movements': avg_hours,
                    'min_hours_between_movements': min_hours,
                    'max_hours_between_movements': max_hours,
                    'movements_per_day': velocity_score,
                    'quantity_per_day': quantity_velocity,
                    'total_movements': len(product_movements)
                })
            
            velocity_df = pd.DataFrame(velocity_analysis)
            
            # Classify velocity
            velocity_df['velocity_class'] = pd.cut(
                velocity_df['movements_per_day'],
                bins=[-np.inf, 0.1, 0.5, 2, np.inf],
                labels=['Very Slow', 'Slow', 'Moderate', 'Fast']
            )
            
            velocity_df['calculation_date'] = datetime.now()
            
            logger.info(f"Movement velocity calculated for {len(velocity_df)} products")
            return velocity_df
            
        except Exception as e:
            logger.error(f"Error calculating movement velocity: {str(e)}")
            raise
    
    def analyze_movement_patterns(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Analyze complex movement patterns (burst, regular, irregular)
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with pattern analysis
        """
        logger.info("Analyzing movement patterns")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            movements['date'] = movements['timestamp'].dt.date
            
            pattern_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                # Daily aggregation
                daily = product_movements.groupby('date')['quantity'].sum().values
                
                if len(daily) > 3:
                    # Calculate pattern metrics
                    mean_qty = np.mean(daily)
                    std_qty = np.std(daily)
                    cv = (std_qty / mean_qty * 100) if mean_qty > 0 else 0
                    
                    # Detect bursts (values > 2 std above mean)
                    burst_threshold = mean_qty + (2 * std_qty)
                    burst_count = np.sum(daily > burst_threshold)
                    burst_percentage = (burst_count / len(daily)) * 100
                    
                    # Regularity score (inverse of CV)
                    regularity_score = 100 - min(cv, 100)
                    
                    # Identify pattern type
                    if burst_percentage > 20:
                        pattern_type = 'Bursty'
                    elif cv < 30:
                        pattern_type = 'Regular'
                    elif cv < 70:
                        pattern_type = 'Moderately Irregular'
                    else:
                        pattern_type = 'Highly Irregular'
                    
                    # Calculate autocorrelation (day-to-day correlation)
                    if len(daily) > 1:
                        autocorr = np.corrcoef(daily[:-1], daily[1:])[0, 1]
                    else:
                        autocorr = 0
                    
                else:
                    cv = burst_percentage = regularity_score = autocorr = 0
                    pattern_type = 'Insufficient Data'
                
                pattern_analysis.append({
                    'product_id': product_id,
                    'pattern_type': pattern_type,
                    'coefficient_of_variation': cv,
                    'burst_percentage': burst_percentage,
                    'regularity_score': regularity_score,
                    'autocorrelation': autocorr,
                    'data_points': len(daily)
                })
            
            pattern_df = pd.DataFrame(pattern_analysis)
            pattern_df['calculation_date'] = datetime.now()
            
            logger.info(f"Movement patterns analyzed for {len(pattern_df)} products")
            return pattern_df
            
        except Exception as e:
            logger.error(f"Error analyzing movement patterns: {str(e)}")
            raise
    
    def generate_movement_forecast(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Generate simple movement forecasts using moving averages
        
        Args:
            data: Dictionary containing movements data
            
        Returns:
            DataFrame with forecast data
        """
        logger.info("Generating movement forecasts")
        
        try:
            movements = data['movements'].copy()
            movements['timestamp'] = pd.to_datetime(movements['timestamp'])
            movements['date'] = movements['timestamp'].dt.date
            
            forecast_analysis = []
            
            for product_id in movements['product_id'].unique():
                product_movements = movements[movements['product_id'] == product_id].copy()
                
                # Daily aggregation
                daily = product_movements.groupby('date')['quantity'].sum().reset_index()
                daily = daily.sort_values('date')
                
                if len(daily) >= 7:
                    # Calculate moving averages
                    ma_7 = daily['quantity'].rolling(window=7, min_periods=1).mean().iloc[-1]
                    ma_14 = daily['quantity'].rolling(window=min(14, len(daily)), min_periods=1).mean().iloc[-1]
                    ma_30 = daily['quantity'].rolling(window=min(30, len(daily)), min_periods=1).mean().iloc[-1]
                    
                    # Simple forecast (weighted average of moving averages)
                    forecast_next_day = (ma_7 * 0.5) + (ma_14 * 0.3) + (ma_30 * 0.2)
                    forecast_next_week = forecast_next_day * 7
                    forecast_next_month = forecast_next_day * 30
                    
                    # Confidence based on recent stability
                    recent_7 = daily.tail(7)['quantity'].values
                    forecast_confidence = 100 - min((np.std(recent_7) / np.mean(recent_7) * 100) if np.mean(recent_7) > 0 else 100, 100)
                    
                else:
                    ma_7 = ma_14 = ma_30 = daily['quantity'].mean() if not daily.empty else 0
                    forecast_next_day = ma_7
                    forecast_next_week = forecast_next_day * 7
                    forecast_next_month = forecast_next_day * 30
                    forecast_confidence = 50  # Low confidence
                
                forecast_analysis.append({
                    'product_id': product_id,
                    'ma_7_days': ma_7,
                    'ma_14_days': ma_14,
                    'ma_30_days': ma_30,
                    'forecast_next_day': forecast_next_day,
                    'forecast_next_week': forecast_next_week,
                    'forecast_next_month': forecast_next_month,
                    'forecast_confidence_pct': forecast_confidence,
                    'historical_days': len(daily)
                })
            
            forecast_df = pd.DataFrame(forecast_analysis)
            
            # Classify forecast reliability
            forecast_df['forecast_reliability'] = pd.cut(
                forecast_df['forecast_confidence_pct'],
                bins=[-np.inf, 50, 70, 85, 100],
                labels=['Low', 'Medium', 'High', 'Very High']
            )
            
            forecast_df['forecast_date'] = datetime.now()
            
            logger.info(f"Movement forecasts generated for {len(forecast_df)} products")
            return forecast_df
            
        except Exception as e:
            logger.error(f"Error generating movement forecasts: {str(e)}")
            raise
    
    def _combine_analytics(self, *analytics_dfs) -> pd.DataFrame:
        """
        Combine all analytics DataFrames into one comprehensive dataset
        
        Args:
            *analytics_dfs: Variable number of analytics DataFrames
            
        Returns:
            Combined DataFrame with all analytics
        """
        logger.info("Combining all movement analytics")
        
        try:
            combined = None
            
            for df in analytics_dfs:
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
                combined['analytics_version'] = '1.0'
                combined['calculated_at'] = datetime.now()
                
                logger.info(f"Combined analytics: {len(combined)} records with {len(combined.columns)} columns")
            
            return combined if combined is not None else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error combining analytics: {str(e)}")
            raise


if __name__ == "__main__":
    # Example usage for testing
    import yaml
    
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Create sample data for testing
    sample_movements = pd.DataFrame({
        'movement_id': range(1, 101),
        'product_id': ['P001'] * 50 + ['P002'] * 50,
        'warehouse_id': ['W001'] * 100,
        'quantity': np.random.randint(5, 50, 100),
        'movement_type': ['sale'] * 80 + ['inbound'] * 20,
        'timestamp': pd.date_range(start='2024-01-01', periods=100, freq='D')
    })
    
    data = {
        'movements': sample_movements
    }
    
    # Calculate analytics
    calculator = MovementAnalytics(config)
    analytics = calculator.calculate_all_analytics(data)
    
    print("\nMovement Analytics Sample:")
    print(analytics.head())
    print(f"\nTotal analytics calculated: {len(analytics)}")