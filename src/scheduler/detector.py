"""Change detection logic for tracking book updates"""
from typing import Dict, Any, List, Optional, Set
from datetime import datetime

from src.utils.logger import logger
from src.utils.helpers import calculate_content_hash
from src.utils.database import db
from src.models.changelog import ChangeLogCreate, ChangeType


class ChangeDetector:
    """Detect and track changes in book data"""
    
    def __init__(self):
        self.stats = {
            'new_books': 0,
            'updated_books': 0,
            'unchanged_books': 0,
            'price_changes': 0,
            'availability_changes': 0,
            'total_changes': 0
        }
    
    def compare_books(self, old_book: Dict[str, Any], new_book: Dict[str, Any]) -> tuple[bool, List[str], Dict[str, Any], Dict[str, Any]]:
        """
        Compare two book versions and identify changes
        
        Args:
            old_book: Existing book data from database
            new_book: Newly crawled book data
            
        Returns:
            Tuple of (has_changes, changed_fields, old_values, new_values)
        """
        changed_fields = []
        old_values = {}
        new_values = {}
        
        # Fields to compare
        compare_fields = [
            'name', 'description', 'category',
            'price_excl_tax', 'price_incl_tax',
            'availability', 'num_reviews', 'rating', 'image_url'
        ]
        
        for field in compare_fields:
            old_val = old_book.get(field)
            new_val = new_book.get(field)
            
            # Handle None values and type differences
            if old_val != new_val:
                changed_fields.append(field)
                old_values[field] = old_val
                new_values[field] = new_val
        
        has_changes = len(changed_fields) > 0
        return has_changes, changed_fields, old_values, new_values
    
    def determine_change_type(self, changed_fields: List[str]) -> ChangeType:
        """
        Determine the primary type of change
        
        Args:
            changed_fields: List of fields that changed
            
        Returns:
            ChangeType enum value
        """
        if 'price_excl_tax' in changed_fields or 'price_incl_tax' in changed_fields:
            return ChangeType.PRICE_CHANGE
        elif 'availability' in changed_fields:
            return ChangeType.AVAILABILITY_CHANGE
        else:
            return ChangeType.FIELD_UPDATE
    
    async def detect_changes(self, new_books_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Detect changes between new crawl data and existing database records
        
        Args:
            new_books_data: List of newly crawled book data
            
        Returns:
            Statistics dictionary
        """
        logger.info(f"Starting change detection for {len(new_books_data)} books...")
        
        # Get all existing books from database
        existing_books = await db.get_all_books()
        existing_books_by_url = {book['source_url']: book for book in existing_books}
        
        logger.info(f"Found {len(existing_books)} existing books in database")
        
        # Track processed URLs
        processed_urls: Set[str] = set()
        
        for new_book in new_books_data:
            source_url = new_book['source_url']
            processed_urls.add(source_url)
            
            if source_url in existing_books_by_url:
                # Book exists - check for changes
                old_book = existing_books_by_url[source_url]
                
                # Quick check using content hash
                old_hash = old_book.get('content_hash', '')
                new_hash = new_book.get('content_hash', '')
                
                if old_hash == new_hash:
                    # No changes
                    self.stats['unchanged_books'] += 1
                    logger.debug(f"No changes for: {new_book['name']}")
                else:
                    # Content hash differs - find specific changes
                    has_changes, changed_fields, old_values, new_values = self.compare_books(old_book, new_book)
                    
                    if has_changes:
                        self.stats['updated_books'] += 1
                        self.stats['total_changes'] += len(changed_fields)
                        
                        # Track specific change types
                        if 'price_excl_tax' in changed_fields or 'price_incl_tax' in changed_fields:
                            self.stats['price_changes'] += 1
                        if 'availability' in changed_fields:
                            self.stats['availability_changes'] += 1
                        
                        # Log the change
                        change_type = self.determine_change_type(changed_fields)
                        await self.log_change(
                            book_id=old_book['_id'],
                            book_name=new_book['name'],
                            change_type=change_type,
                            changed_fields=changed_fields,
                            old_values=old_values,
                            new_values=new_values,
                            source_url=source_url
                        )
                        
                        # Update the book in database
                        from src.models.book import BookUpdate
                        update_data = BookUpdate(**{k: v for k, v in new_book.items() if k in changed_fields or k == 'content_hash'})
                        await db.update_book(source_url, update_data)
                        
                        logger.info(f"Updated book: {new_book['name']} - {len(changed_fields)} fields changed")
                    else:
                        self.stats['unchanged_books'] += 1
            else:
                # New book
                self.stats['new_books'] += 1
                
                # Log as new book
                await self.log_new_book(
                    book_name=new_book['name'],
                    source_url=source_url
                )
                
                logger.info(f"New book detected: {new_book['name']}")
        
        logger.info(f"Change detection completed:")
        logger.info(f"  New books: {self.stats['new_books']}")
        logger.info(f"  Updated books: {self.stats['updated_books']}")
        logger.info(f"  Unchanged books: {self.stats['unchanged_books']}")
        logger.info(f"  Price changes: {self.stats['price_changes']}")
        logger.info(f"  Availability changes: {self.stats['availability_changes']}")
        
        return self.stats
    
    async def log_change(
        self,
        book_id: str,
        book_name: str,
        change_type: ChangeType,
        changed_fields: List[str],
        old_values: Dict[str, Any],
        new_values: Dict[str, Any],
        source_url: str
    ):
        """
        Log a change to the database
        
        Args:
            book_id: ID of the book
            book_name: Name of the book
            change_type: Type of change
            changed_fields: List of changed fields
            old_values: Dictionary of old values
            new_values: Dictionary of new values
            source_url: URL of the book page
        """
        try:
            changelog = ChangeLogCreate(
                book_id=book_id,
                book_name=book_name,
                change_type=change_type,
                changed_fields=changed_fields,
                old_values=old_values,
                new_values=new_values,
                source_url=source_url
            )
            
            await db.insert_changelog(changelog)
            
        except Exception as e:
            logger.error(f"Error logging change: {e}")
    
    async def log_new_book(self, book_name: str, source_url: str):
        """
        Log a new book detection
        
        Args:
            book_name: Name of the new book
            source_url: URL of the book page
        """
        try:
            # Get the book ID from database
            book = await db.get_book_by_url(source_url)
            if book:
                changelog = ChangeLogCreate(
                    book_id=book['_id'],
                    book_name=book_name,
                    change_type=ChangeType.NEW_BOOK,
                    changed_fields=[],
                    old_values={},
                    new_values={'name': book_name},
                    source_url=source_url
                )
                
                await db.insert_changelog(changelog)
                
        except Exception as e:
            logger.error(f"Error logging new book: {e}")
    
    async def generate_change_summary(self, hours: int = 24) -> Dict[str, Any]:
        """
        Generate a summary of recent changes
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            Dictionary with change summary
        """
        from datetime import timedelta
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        changes = await db.get_recent_changes(hours=hours, limit=1000)
        
        summary = {
            'total_changes': len(changes),
            'new_books': 0,
            'price_changes': 0,
            'availability_changes': 0,
            'other_updates': 0,
            'period_hours': hours,
            'changes': []
        }
        
        for change in changes:
            change_type = change.get('change_type')
            
            if change_type == ChangeType.NEW_BOOK.value:
                summary['new_books'] += 1
            elif change_type == ChangeType.PRICE_CHANGE.value:
                summary['price_changes'] += 1
            elif change_type == ChangeType.AVAILABILITY_CHANGE.value:
                summary['availability_changes'] += 1
            else:
                summary['other_updates'] += 1
            
            summary['changes'].append({
                'book_name': change.get('book_name'),
                'change_type': change_type,
                'changed_fields': change.get('changed_fields', []),
                'timestamp': change.get('timestamp')
            })
        
        return summary

