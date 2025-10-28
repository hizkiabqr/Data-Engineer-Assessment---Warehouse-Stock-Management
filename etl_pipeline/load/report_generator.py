"""
Report Generator Module
Generates automated reports in various formats:
- HTML reports with charts
- PDF reports
- Excel workbooks with multiple sheets
"""

import pandas as pd
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generate automated reports from analytics data
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Report Generator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.report_config = config.get('reports', {})
        
        # Output directory
        self.reports_dir = Path(self.report_config.get('output_dir', 'reports'))
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Report Generator initialized")
    
    def generate_html_report(self, data: Dict[str, pd.DataFrame]) -> str:
        """
        Generate HTML report with embedded charts
        
        Args:
            data: Dictionary of analytics DataFrames
            
        Returns:
            Path to generated HTML report
        """
        logger.info("Generating HTML report")
        
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = self.reports_dir / f"inventory_analytics_report_{timestamp}.html"
            
            html_content = self._build_html_report(data)
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"HTML report generated: {report_file}")
            return str(report_file)
            
        except Exception as e:
            logger.error(f"Error generating HTML report: {str(e)}")
            raise
    
    def _build_html_report(self, data: Dict[str, pd.DataFrame]) -> str:
        """Build HTML report content"""
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Inventory Analytics Report - {datetime.now().strftime('%Y-%m-%d')}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
            border-left: 4px solid #3498db;
            padding-left: 15px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .summary-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .summary-card.green {{
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        }}
        .summary-card.orange {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}
        .summary-card.blue {{
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }}
        .summary-card h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            opacity: 0.9;
        }}
        .summary-card .value {{
            font-size: 32px;
            font-weight: bold;
            margin: 0;
        }}
        .summary-card .subtitle {{
            font-size: 12px;
            opacity: 0.8;
            margin-top: 5px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background-color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        th {{
            background-color: #3498db;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }}
        td {{
            padding: 10px 12px;
            border-bottom: 1px solid #ecf0f1;
        }}
        tr:hover {{
            background-color: #f8f9fa;
        }}
        .metric-good {{
            color: #27ae60;
            font-weight: bold;
        }}
        .metric-warning {{
            color: #f39c12;
            font-weight: bold;
        }}
        .metric-danger {{
            color: #e74c3c;
            font-weight: bold;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
            text-align: center;
            color: #7f8c8d;
            font-size: 12px;
        }}
        .chart-container {{
            margin: 20px 0;
            padding: 20px;
            background-color: #f8f9fa;
            border-radius: 8px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Inventory Analytics Report</h1>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        
        {self._generate_executive_summary(data)}
        
        {self._generate_inventory_section(data)}
        
        {self._generate_movement_section(data)}
        
        {self._generate_warehouse_section(data)}
        
        {self._generate_financial_section(data)}
        
        <div class="footer">
            <p>ETL Pipeline v1.0 | Inventory Analytics System</p>
            <p>This report was automatically generated by the ETL pipeline</p>
        </div>
    </div>
</body>
</html>
"""
        return html
    
    def _generate_executive_summary(self, data: Dict[str, pd.DataFrame]) -> str:
        """Generate executive summary section"""
        
        inventory_metrics = data.get('inventory_metrics', pd.DataFrame())
        movement_analytics = data.get('movement_analytics', pd.DataFrame())
        warehouse_performance = data.get('warehouse_performance', pd.DataFrame())
        financial_metrics = data.get('financial_metrics', pd.DataFrame())
        
        # Calculate key metrics
        total_products = len(inventory_metrics) if not inventory_metrics.empty else 0
        
        avg_turnover = inventory_metrics['stock_turnover_ratio'].mean() if 'stock_turnover_ratio' in inventory_metrics.columns else 0
        
        dead_stock_count = inventory_metrics['is_dead_stock'].sum() if 'is_dead_stock' in inventory_metrics.columns else 0
        
        total_inventory_value = financial_metrics['inventory_cost_value'].sum() if 'inventory_cost_value' in financial_metrics.columns else 0
        
        html = f"""
        <h2>Executive Summary</h2>
        <div class="summary-grid">
            <div class="summary-card blue">
                <h3>Total Products</h3>
                <p class="value">{total_products:,}</p>
                <p class="subtitle">Active SKUs</p>
            </div>
            <div class="summary-card green">
                <h3>Avg Stock Turnover</h3>
                <p class="value">{avg_turnover:.2f}x</p>
                <p class="subtitle">Annual turnover ratio</p>
            </div>
            <div class="summary-card orange">
                <h3>Dead Stock Items</h3>
                <p class="value">{dead_stock_count:,}</p>
                <p class="subtitle">No movement >180 days</p>
            </div>
            <div class="summary-card">
                <h3>Total Inventory Value</h3>
                <p class="value">${total_inventory_value:,.0f}</p>
                <p class="subtitle">At cost</p>
            </div>
        </div>
        """
        
        return html
    
    def _generate_inventory_section(self, data: Dict[str, pd.DataFrame]) -> str:
        """Generate inventory metrics section"""
        
        inventory_metrics = data.get('inventory_metrics', pd.DataFrame())
        
        if inventory_metrics.empty:
            return "<h2>Inventory Metrics</h2><p>No inventory metrics available.</p>"
        
        # Top 10 products by turnover
        top_turnover = inventory_metrics.nlargest(10, 'stock_turnover_ratio') if 'stock_turnover_ratio' in inventory_metrics.columns else pd.DataFrame()
        
        # Dead stock items
        dead_stock = inventory_metrics[inventory_metrics['is_dead_stock'] == True] if 'is_dead_stock' in inventory_metrics.columns else pd.DataFrame()
        
        html = f"""
        <h2>📦 Inventory Metrics</h2>
        
        <h3>Top 10 Products by Turnover Ratio</h3>
        {self._dataframe_to_html_table(top_turnover[['product_id', 'stock_turnover_ratio', 'days_on_hand', 'turnover_classification']].head(10) if not top_turnover.empty else pd.DataFrame())}
        
        <h3>Dead Stock Alert ({len(dead_stock)} items)</h3>
        {self._dataframe_to_html_table(dead_stock[['product_id', 'days_since_last_movement', 'quantity', 'severity']].head(20) if not dead_stock.empty and 'days_since_last_movement' in dead_stock.columns else pd.DataFrame())}
        """
        
        return html
    
    def _generate_movement_section(self, data: Dict[str, pd.DataFrame]) -> str:
        """Generate movement analytics section"""
        
        movement_analytics = data.get('movement_analytics', pd.DataFrame())
        
        if movement_analytics.empty:
            return "<h2>Movement Analytics</h2><p>No movement analytics available.</p>"
        
        # Top movers
        top_movers = movement_analytics.nlargest(10, 'avg_daily_quantity') if 'avg_daily_quantity' in movement_analytics.columns else pd.DataFrame()
        
        html = f"""
        <h2>📈 Movement Analytics</h2>
        
        <h3>Top 10 Fast-Moving Products</h3>
        {self._dataframe_to_html_table(top_movers[['product_id', 'avg_daily_quantity', 'movement_volatility', 'overall_trend']].head(10) if not top_movers.empty else pd.DataFrame())}
        
        <h3>Movement Trends Summary</h3>
        {self._generate_trend_summary(movement_analytics)}
        """
        
        return html
    
    def _generate_warehouse_section(self, data: Dict[str, pd.DataFrame]) -> str:
        """Generate warehouse performance section"""
        
        warehouse_performance = data.get('warehouse_performance', pd.DataFrame())
        
        if warehouse_performance.empty:
            return "<h2>Warehouse Performance</h2><p>No warehouse performance data available.</p>"
        
        html = f"""
        <h2>🏭 Warehouse Performance</h2>
        
        <h3>Warehouse Utilization</h3>
        {self._dataframe_to_html_table(warehouse_performance[['warehouse_id', 'utilization_rate_pct', 'utilization_status', 'efficiency_score', 'performance_grade']].head(20) if 'utilization_rate_pct' in warehouse_performance.columns else pd.DataFrame())}
        """
        
        return html
    
    def _generate_financial_section(self, data: Dict[str, pd.DataFrame]) -> str:
        """Generate financial metrics section"""
        
        financial_metrics = data.get('financial_metrics', pd.DataFrame())
        
        if financial_metrics.empty:
            return "<h2>Financial Metrics</h2><p>No financial metrics available.</p>"
        
        # ABC Classification summary
        abc_summary = financial_metrics.groupby('abc_class').agg({
            'product_id': 'count',
            'inventory_cost_value': 'sum',
            'value_contribution_pct': 'sum'
        }).reset_index() if 'abc_class' in financial_metrics.columns else pd.DataFrame()
        
        # Top value items
        top_value = financial_metrics.nlargest(10, 'inventory_cost_value') if 'inventory_cost_value' in financial_metrics.columns else pd.DataFrame()
        
        html = f"""
        <h2>💰 Financial Metrics</h2>
        
        <h3>ABC Classification Summary</h3>
        {self._dataframe_to_html_table(abc_summary)}
        
        <h3>Top 10 Products by Inventory Value</h3>
        {self._dataframe_to_html_table(top_value[['product_id', 'inventory_cost_value', 'abc_class', 'annual_holding_cost']].head(10) if not top_value.empty else pd.DataFrame())}
        """
        
        return html
    
    def _generate_trend_summary(self, df: pd.DataFrame) -> str:
        """Generate trend summary"""
        if 'overall_trend' not in df.columns:
            return "<p>No trend data available.</p>"
        
        trend_counts = df['overall_trend'].value_counts().to_dict()
        
        html = "<table><tr><th>Trend</th><th>Count</th></tr>"
        for trend, count in trend_counts.items():
            html += f"<tr><td>{trend}</td><td>{count}</td></tr>"
        html += "</table>"
        
        return html
    
    def _dataframe_to_html_table(self, df: pd.DataFrame) -> str:
        """Convert DataFrame to HTML table"""
        if df.empty:
            return "<p><em>No data available</em></p>"
        
        # Limit to first 20 rows for readability
        df = df.head(20)
        
        html = "<table>\n<tr>"
        
        # Headers
        for col in df.columns:
            html += f"<th>{col.replace('_', ' ').title()}</th>"
        html += "</tr>\n"
        
        # Rows
        for _, row in df.iterrows():
            html += "<tr>"
            for col in df.columns:
                value = row[col]
                
                # Format value
                if pd.isna(value):
                    formatted_value = "N/A"
                elif isinstance(value, (int, float)):
                    if abs(value) >= 1000:
                        formatted_value = f"{value:,.2f}"
                    else:
                        formatted_value = f"{value:.2f}"
                else:
                    formatted_value = str(value)
                
                # Apply styling based on value
                css_class = ""
                if isinstance(value, (int, float)):
                    if value < 0:
                        css_class = "metric-danger"
                    elif value > 100 and 'pct' in col:
                        css_class = "metric-warning"
                
                html += f"<td class='{css_class}'>{formatted_value}</td>"
            html += "</tr>\n"
        
        html += "</table>"
        
        return html
    
    def generate_pdf_report(self, data: Dict[str, pd.DataFrame]) -> str:
        """
        Generate PDF report
        Note: This is a placeholder. Full implementation would require reportlab or weasyprint
        
        Args:
            data: Dictionary of analytics DataFrames
            
        Returns:
            Path to generated PDF report
        """
        logger.info("Generating PDF report")
        
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = self.reports_dir / f"inventory_analytics_report_{timestamp}.pdf"
            
            # For now, we'll create a simple text-based PDF using reportlab if available
            try:
                from reportlab.lib.pagesizes import letter, A4
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.lib.units import inch
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
                from reportlab.lib import colors
                
                doc = SimpleDocTemplate(str(report_file), pagesize=A4)
                story = []
                styles = getSampleStyleSheet()
                
                # Title
                title = Paragraph(f"<b>Inventory Analytics Report</b><br/>{datetime.now().strftime('%Y-%m-%d')}", styles['Title'])
                story.append(title)
                story.append(Spacer(1, 0.2*inch))
                
                # Executive Summary
                story.append(Paragraph("<b>Executive Summary</b>", styles['Heading1']))
                
                inventory_metrics = data.get('inventory_metrics', pd.DataFrame())
                if not inventory_metrics.empty:
                    summary_text = f"""
                    Total Products: {len(inventory_metrics)}<br/>
                    Avg Stock Turnover: {inventory_metrics['stock_turnover_ratio'].mean():.2f}x<br/>
                    Dead Stock Items: {inventory_metrics['is_dead_stock'].sum() if 'is_dead_stock' in inventory_metrics.columns else 0}
                    """
                    story.append(Paragraph(summary_text, styles['Normal']))
                
                story.append(Spacer(1, 0.3*inch))
                
                # Add tables for each section
                for section_name, df in data.items():
                    if not df.empty:
                        story.append(Paragraph(f"<b>{section_name.replace('_', ' ').title()}</b>", styles['Heading2']))
                        
                        # Convert first 10 rows to table
                        table_data = [df.columns.tolist()] + df.head(10).values.tolist()
                        t = Table(table_data)
                        t.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                            ('FONTSIZE', (0, 0), (-1, 0), 10),
                            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                            ('GRID', (0, 0), (-1, -1), 1, colors.black)
                        ]))
                        story.append(t)
                        story.append(Spacer(1, 0.2*inch))
                
                # Build PDF
                doc.build(story)
                
                logger.info(f"PDF report generated: {report_file}")
                return str(report_file)
                
            except ImportError:
                logger.warning("reportlab not installed. Creating HTML instead of PDF.")
                # Fallback to HTML
                return self.generate_html_report(data)
            
        except Exception as e:
            logger.error(f"Error generating PDF report: {str(e)}")
            raise
    
    def generate_excel_report(self, data: Dict[str, pd.DataFrame]) -> str:
        """
        Generate Excel report with multiple sheets
        
        Args:
            data: Dictionary of analytics DataFrames
            
        Returns:
            Path to generated Excel report
        """
        logger.info("Generating Excel report")
        
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = self.reports_dir / f"inventory_analytics_report_{timestamp}.xlsx"
            
            with pd.ExcelWriter(report_file, engine='openpyxl') as writer:
                # Executive Summary Sheet
                summary_data = self._create_executive_summary_data(data)
                summary_data.to_excel(writer, sheet_name='Executive Summary', index=False)
                
                # Individual metric sheets
                for sheet_name, df in data.items():
                    if not df.empty:
                        # Truncate sheet name to 31 characters (Excel limit)
                        clean_sheet_name = sheet_name.replace('_', ' ').title()[:31]
                        df.to_excel(writer, sheet_name=clean_sheet_name, index=False)
                
                # Format worksheets
                self._format_excel_worksheets(writer)
            
            logger.info(f"Excel report generated: {report_file}")
            return str(report_file)
            
        except Exception as e:
            logger.error(f"Error generating Excel report: {str(e)}")
            raise
    
    def _create_executive_summary_data(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create executive summary data for Excel"""
        
        summary_rows = []
        
        summary_rows.append({
            'Metric': 'Report Generated',
            'Value': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'Category': 'General'
        })
        
        # Inventory metrics
        inventory_metrics = data.get('inventory_metrics', pd.DataFrame())
        if not inventory_metrics.empty:
            summary_rows.append({
                'Metric': 'Total Products',
                'Value': len(inventory_metrics),
                'Category': 'Inventory'
            })
            
            if 'stock_turnover_ratio' in inventory_metrics.columns:
                summary_rows.append({
                    'Metric': 'Average Stock Turnover Ratio',
                    'Value': f"{inventory_metrics['stock_turnover_ratio'].mean():.2f}",
                    'Category': 'Inventory'
                })
            
            if 'is_dead_stock' in inventory_metrics.columns:
                summary_rows.append({
                    'Metric': 'Dead Stock Items',
                    'Value': inventory_metrics['is_dead_stock'].sum(),
                    'Category': 'Inventory'
                })
        
        # Financial metrics
        financial_metrics = data.get('financial_metrics', pd.DataFrame())
        if not financial_metrics.empty:
            if 'inventory_cost_value' in financial_metrics.columns:
                summary_rows.append({
                    'Metric': 'Total Inventory Value',
                    'Value': f"${financial_metrics['inventory_cost_value'].sum():,.2f}",
                    'Category': 'Financial'
                })
            
            if 'annual_holding_cost' in financial_metrics.columns:
                summary_rows.append({
                    'Metric': 'Total Annual Holding Cost',
                    'Value': f"${financial_metrics['annual_holding_cost'].sum():,.2f}",
                    'Category': 'Financial'
                })
        
        return pd.DataFrame(summary_rows)
    
    def _format_excel_worksheets(self, writer):
        """Format Excel worksheets with styling"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment
            
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                
                # Format header row
                for cell in worksheet[1]:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center")
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(cell.value)
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        except Exception as e:
            logger.warning(f"Could not format Excel worksheets: {str(e)}")


if __name__ == "__main__":
    # Example usage
    import yaml
    
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Create sample data
    sample_data = {
        'inventory_metrics': pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'stock_turnover_ratio': [4.5, 3.2, 2.1],
            'days_on_hand': [45, 60, 90],
            'is_dead_stock': [False, False, True],
            'turnover_classification': ['Good', 'Moderate', 'Slow']
        })
    }
    
    # Generate reports
    generator = ReportGenerator(config)
    
    html_file = generator.generate_html_report(sample_data)
    print(f"HTML Report: {html_file}")
    
    excel_file = generator.generate_excel_report(sample_data)
    print(f"Excel Report: {excel_file}")