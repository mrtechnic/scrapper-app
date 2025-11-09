"""Report generation for change summaries"""
import json
import csv
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime

from src.utils.logger import logger


class ReportGenerator:
    """Generate reports in various formats"""
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_json_report(self, data: Dict[str, Any], filename: Optional[str] = None) -> str:
        """
        Generate JSON report
        
        Args:
            data: Report data
            filename: Output filename (auto-generated if None)
            
        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"change_report_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            
            logger.info(f"JSON report generated: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error generating JSON report: {e}")
            raise
    
    def generate_csv_report(self, changes: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """
        Generate CSV report of changes
        
        Args:
            changes: List of change records
            filename: Output filename (auto-generated if None)
            
        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"change_report_{timestamp}.csv"
        
        filepath = self.output_dir / filename
        
        try:
            if not changes:
                logger.warning("No changes to write to CSV")
                return str(filepath)
            
            # Define CSV columns
            columns = ['timestamp', 'book_name', 'change_type', 'changed_fields', 'old_values', 'new_values']
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=columns)
                writer.writeheader()
                
                for change in changes:
                    row = {
                        'timestamp': change.get('timestamp', ''),
                        'book_name': change.get('book_name', ''),
                        'change_type': change.get('change_type', ''),
                        'changed_fields': ', '.join(change.get('changed_fields', [])),
                        'old_values': json.dumps(change.get('old_values', {})),
                        'new_values': json.dumps(change.get('new_values', {}))
                    }
                    writer.writerow(row)
            
            logger.info(f"CSV report generated: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error generating CSV report: {e}")
            raise
    
    def generate_summary_report(self, summary: Dict[str, Any]) -> str:
        """
        Generate human-readable summary report
        
        Args:
            summary: Summary data
            
        Returns:
            Report text
        """
        lines = [
            "=" * 60,
            "BOOK CRAWLER - CHANGE SUMMARY REPORT",
            "=" * 60,
            "",
            f"Report Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Period: Last {summary.get('period_hours', 24)} hours",
            "",
            "SUMMARY:",
            "-" * 60,
            f"Total Changes: {summary.get('total_changes', 0)}",
            f"New Books: {summary.get('new_books', 0)}",
            f"Price Changes: {summary.get('price_changes', 0)}",
            f"Availability Changes: {summary.get('availability_changes', 0)}",
            f"Other Updates: {summary.get('other_updates', 0)}",
            "",
        ]
        
        if summary.get('changes'):
            lines.append("RECENT CHANGES:")
            lines.append("-" * 60)
            
            for i, change in enumerate(summary['changes'][:20], 1):  # Show top 20
                lines.append(f"{i}. {change.get('book_name', 'Unknown')}")
                lines.append(f"   Type: {change.get('change_type', 'Unknown')}")
                lines.append(f"   Fields: {', '.join(change.get('changed_fields', []))}")
                lines.append(f"   Time: {change.get('timestamp', '')}")
                lines.append("")
        
        lines.append("=" * 60)
        
        return "\n".join(lines)

