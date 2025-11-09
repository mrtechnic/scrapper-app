"""Test suite for scheduler and change detection"""
import pytest
from unittest.mock import AsyncMock, patch, Mock
from datetime import datetime

from src.scheduler.detector import ChangeDetector
from src.scheduler.report import ReportGenerator
from src.models.changelog import ChangeType


class TestChangeDetector:
    """Test ChangeDetector class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.detector = ChangeDetector()
    
    def test_compare_books_no_changes(self):
        """Test comparing identical books"""
        old_book = {
            'name': 'Test Book',
            'price_incl_tax': 10.0,
            'price_excl_tax': 9.0,
            'rating': 4
        }
        new_book = old_book.copy()
        
        has_changes, changed_fields, old_vals, new_vals = self.detector.compare_books(old_book, new_book)
        
        assert not has_changes
        assert len(changed_fields) == 0
    
    def test_compare_books_with_changes(self):
        """Test comparing books with changes"""
        old_book = {
            'name': 'Test Book',
            'price_incl_tax': 10.0,
            'price_excl_tax': 9.0,
            'rating': 4
        }
        new_book = {
            'name': 'Test Book',
            'price_incl_tax': 12.0,
            'price_excl_tax': 11.0,
            'rating': 5
        }
        
        has_changes, changed_fields, old_vals, new_vals = self.detector.compare_books(old_book, new_book)
        
        assert has_changes
        assert 'price_incl_tax' in changed_fields
        assert 'price_excl_tax' in changed_fields
        assert 'rating' in changed_fields
        assert old_vals['price_incl_tax'] == 10.0
        assert new_vals['price_incl_tax'] == 12.0
    
    def test_determine_change_type_price(self):
        """Test change type determination for price changes"""
        changed_fields = ['price_incl_tax']
        
        change_type = self.detector.determine_change_type(changed_fields)
        
        assert change_type == ChangeType.PRICE_CHANGE
    
    def test_determine_change_type_availability(self):
        """Test change type determination for availability changes"""
        changed_fields = ['availability']
        
        change_type = self.detector.determine_change_type(changed_fields)
        
        assert change_type == ChangeType.AVAILABILITY_CHANGE
    
    def test_determine_change_type_other(self):
        """Test change type determination for other changes"""
        changed_fields = ['name', 'description']
        
        change_type = self.detector.determine_change_type(changed_fields)
        
        assert change_type == ChangeType.FIELD_UPDATE
    
    @pytest.mark.asyncio
    async def test_log_change(self):
        """Test logging changes"""
        with patch('src.scheduler.detector.db') as mock_db:
            mock_db.insert_changelog = AsyncMock(return_value='123')
            
            await self.detector.log_change(
                book_id='book123',
                book_name='Test Book',
                change_type=ChangeType.PRICE_CHANGE,
                changed_fields=['price_incl_tax'],
                old_values={'price_incl_tax': 10.0},
                new_values={'price_incl_tax': 12.0},
                source_url='http://test.com'
            )
            
            mock_db.insert_changelog.assert_called_once()


class TestReportGenerator:
    """Test ReportGenerator class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.generator = ReportGenerator(output_dir="test_reports")
    
    def test_generate_json_report(self):
        """Test JSON report generation"""
        test_data = {
            'total_changes': 10,
            'new_books': 5,
            'price_changes': 3
        }
        
        filepath = self.generator.generate_json_report(test_data, filename="test.json")
        
        assert filepath is not None
        assert 'test.json' in filepath
        
        # Clean up
        import os
        if os.path.exists(filepath):
            os.remove(filepath)
    
    def test_generate_csv_report(self):
        """Test CSV report generation"""
        test_changes = [
            {
                'timestamp': datetime.utcnow(),
                'book_name': 'Test Book',
                'change_type': 'price_change',
                'changed_fields': ['price_incl_tax'],
                'old_values': {'price_incl_tax': 10.0},
                'new_values': {'price_incl_tax': 12.0}
            }
        ]
        
        filepath = self.generator.generate_csv_report(test_changes, filename="test.csv")
        
        assert filepath is not None
        assert 'test.csv' in filepath
        
        # Clean up
        import os
        if os.path.exists(filepath):
            os.remove(filepath)
    
    def test_generate_summary_report(self):
        """Test summary report generation"""
        summary = {
            'total_changes': 10,
            'new_books': 5,
            'price_changes': 3,
            'availability_changes': 2,
            'other_updates': 0,
            'period_hours': 24,
            'changes': []
        }
        
        report_text = self.generator.generate_summary_report(summary)
        
        assert 'Total Changes: 10' in report_text
        assert 'New Books: 5' in report_text
        assert 'Price Changes: 3' in report_text


@pytest.mark.asyncio
class TestScheduler:
    """Test scheduler functionality"""
    
    async def test_scheduler_initialization(self):
        """Test scheduler initialization"""
        from src.scheduler.scheduler import CrawlerScheduler
        
        scheduler = CrawlerScheduler()
        
        assert scheduler is not None
        assert not scheduler.is_running
    
    async def test_get_job_status(self):
        """Test getting job status"""
        from src.scheduler.scheduler import CrawlerScheduler
        
        scheduler = CrawlerScheduler()
        status = scheduler.get_job_status()
        
        assert 'running' in status
        assert 'enabled' in status
        assert 'schedule' in status

