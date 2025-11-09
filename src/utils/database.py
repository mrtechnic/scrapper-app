"""MongoDB database connection and operations"""
import asyncio
from typing import Optional, List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import IndexModel, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
from datetime import datetime

from src.config.settings import settings
from src.utils.logger import logger
from src.models.book import Book, BookCreate, BookUpdate
from src.models.changelog import ChangeLog, ChangeLogCreate


class Database:
    """MongoDB database manager"""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        
    async def connect(self):
        """Establish database connection and create indexes"""
        try:
            self.client = AsyncIOMotorClient(settings.mongodb_uri)
            self.db = self.client[settings.mongodb_db_name]
            
            # Test connection
            await self.client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB: {settings.mongodb_db_name}")
            
            # Create indexes
            await self._create_indexes()
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    async def _create_indexes(self):
        """Create database indexes for efficient querying"""
        try:
            # Books collection indexes
            books_indexes = [
                IndexModel([("source_url", ASCENDING)], unique=True, name="source_url_unique"),
                IndexModel([("category", ASCENDING)], name="category_idx"),
                IndexModel([("price_incl_tax", ASCENDING)], name="price_idx"),
                IndexModel([("rating", DESCENDING)], name="rating_idx"),
                IndexModel([("num_reviews", DESCENDING)], name="reviews_idx"),
                IndexModel([("crawl_timestamp", DESCENDING)], name="crawl_timestamp_idx"),
                IndexModel([("content_hash", ASCENDING)], name="content_hash_idx"),
                IndexModel([
                    ("category", ASCENDING),
                    ("price_incl_tax", ASCENDING),
                    ("rating", DESCENDING)
                ], name="category_price_rating_idx"),
            ]
            await self.db.books.create_indexes(books_indexes)
            logger.info("Created indexes for books collection")
            
            # Change logs collection indexes
            changelog_indexes = [
                IndexModel([("book_id", ASCENDING)], name="book_id_idx"),
                IndexModel([("timestamp", DESCENDING)], name="timestamp_idx"),
                IndexModel([("change_type", ASCENDING)], name="change_type_idx"),
                IndexModel([
                    ("book_id", ASCENDING),
                    ("timestamp", DESCENDING)
                ], name="book_timestamp_idx"),
            ]
            await self.db.changelogs.create_indexes(changelog_indexes)
            logger.info("Created indexes for changelogs collection")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
    
    # Books operations
    async def insert_book(self, book_data: BookCreate) -> Optional[str]:
        """
        Insert a new book into the database
        
        Args:
            book_data: Book data to insert
            
        Returns:
            Inserted book ID or None if failed
        """
        try:
            book_dict = book_data.model_dump(by_alias=True, exclude=['id'])
            book_dict['crawl_timestamp'] = datetime.utcnow()
            
            result = await self.db.books.insert_one(book_dict)
            logger.info(f"Inserted book: {book_data.name} (ID: {result.inserted_id})")
            return str(result.inserted_id)
        except DuplicateKeyError:
            logger.warning(f"Book already exists: {book_data.source_url}")
            return None
        except Exception as e:
            logger.error(f"Error inserting book: {e}")
            return None
    
    async def update_book(self, source_url: str, update_data: BookUpdate) -> bool:
        """
        Update an existing book
        
        Args:
            source_url: Source URL of the book to update
            update_data: Updated book data
            
        Returns:
            True if updated, False otherwise
        """
        try:
            update_dict = update_data.model_dump(exclude_unset=True, by_alias=True)
            if not update_dict:
                return False
            
            update_dict['crawl_timestamp'] = datetime.utcnow()
            
            result = await self.db.books.update_one(
                {"source_url": source_url},
                {"$set": update_dict}
            )
            
            if result.modified_count > 0:
                logger.info(f"Updated book: {source_url}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error updating book: {e}")
            return False
    
    async def get_book_by_url(self, source_url: str) -> Optional[Dict[str, Any]]:
        """
        Get book by source URL
        
        Args:
            source_url: Source URL of the book
            
        Returns:
            Book document or None
        """
        try:
            book = await self.db.books.find_one({"source_url": source_url})
            if book:
                book['_id'] = str(book['_id'])
            return book
        except Exception as e:
            logger.error(f"Error getting book: {e}")
            return None
    
    async def get_book_by_id(self, book_id: str) -> Optional[Dict[str, Any]]:
        """
        Get book by ID
        
        Args:
            book_id: Book ID
            
        Returns:
            Book document or None
        """
        try:
            from bson import ObjectId
            book = await self.db.books.find_one({"_id": ObjectId(book_id)})
            if book:
                book['_id'] = str(book['_id'])
            return book
        except Exception as e:
            logger.error(f"Error getting book by ID: {e}")
            return None
    
    async def get_all_books(self) -> List[Dict[str, Any]]:
        """
        Get all books from database
        
        Returns:
            List of book documents
        """
        try:
            books = []
            async for book in self.db.books.find():
                book['_id'] = str(book['_id'])
                books.append(book)
            return books
        except Exception as e:
            logger.error(f"Error getting all books: {e}")
            return []
    
    async def query_books(
        self,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        rating: Optional[int] = None,
        sort_by: str = "name",
        sort_order: int = ASCENDING,
        skip: int = 0,
        limit: int = 20
    ) -> tuple[List[Dict[str, Any]], int]:
        """
        Query books with filters and pagination
        
        Args:
            category: Filter by category
            min_price: Minimum price (inclusive)
            max_price: Maximum price (inclusive)
            rating: Filter by rating
            sort_by: Field to sort by
            sort_order: Sort order (ASCENDING or DESCENDING)
            skip: Number of documents to skip
            limit: Maximum number of documents to return
            
        Returns:
            Tuple of (books list, total count)
        """
        try:
            # Build query filter
            query = {}
            if category:
                query['category'] = category
            if min_price is not None or max_price is not None:
                query['price_incl_tax'] = {}
                if min_price is not None:
                    query['price_incl_tax']['$gte'] = min_price
                if max_price is not None:
                    query['price_incl_tax']['$lte'] = max_price
            if rating is not None:
                query['rating'] = rating
            
            # Get total count
            total = await self.db.books.count_documents(query)
            
            # Get paginated results
            cursor = self.db.books.find(query).sort(sort_by, sort_order).skip(skip).limit(limit)
            books = []
            async for book in cursor:
                book['_id'] = str(book['_id'])
                books.append(book)
            
            return books, total
        except Exception as e:
            logger.error(f"Error querying books: {e}")
            return [], 0
    
    async def store_raw_html(self, source_url: str, html_content: str) -> bool:
        """
        Store raw HTML snapshot for a book
        
        Args:
            source_url: Source URL of the book
            html_content: Raw HTML content
            
        Returns:
            True if stored, False otherwise
        """
        try:
            result = await self.db.books.update_one(
                {"source_url": source_url},
                {"$set": {"raw_html": html_content}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error storing raw HTML: {e}")
            return False
    
    # Changelog operations
    async def insert_changelog(self, changelog_data: ChangeLogCreate) -> Optional[str]:
        """
        Insert a new changelog entry
        
        Args:
            changelog_data: Changelog data to insert
            
        Returns:
            Inserted changelog ID or None if failed
        """
        try:
            changelog_dict = changelog_data.model_dump(by_alias=True)
            changelog_dict['timestamp'] = datetime.utcnow()
            
            result = await self.db.changelogs.insert_one(changelog_dict)
            logger.info(f"Inserted changelog for book: {changelog_data.book_name}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error inserting changelog: {e}")
            return None
    
    async def get_changelogs(
        self,
        book_id: Optional[str] = None,
        change_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 50
    ) -> tuple[List[Dict[str, Any]], int]:
        """
        Query changelogs with filters and pagination
        
        Args:
            book_id: Filter by book ID
            change_type: Filter by change type
            start_date: Filter by start date
            end_date: Filter by end date
            skip: Number of documents to skip
            limit: Maximum number of documents to return
            
        Returns:
            Tuple of (changelogs list, total count)
        """
        try:
            # Build query filter
            query = {}
            if book_id:
                query['book_id'] = book_id
            if change_type:
                query['change_type'] = change_type
            if start_date or end_date:
                query['timestamp'] = {}
                if start_date:
                    query['timestamp']['$gte'] = start_date
                if end_date:
                    query['timestamp']['$lte'] = end_date
            
            # Get total count
            total = await self.db.changelogs.count_documents(query)
            
            # Get paginated results
            cursor = self.db.changelogs.find(query).sort("timestamp", DESCENDING).skip(skip).limit(limit)
            changelogs = []
            async for log in cursor:
                log['_id'] = str(log['_id'])
                changelogs.append(log)
            
            return changelogs, total
        except Exception as e:
            logger.error(f"Error querying changelogs: {e}")
            return [], 0
    
    async def get_recent_changes(self, hours: int = 24, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recent changes within specified hours
        
        Args:
            hours: Number of hours to look back
            limit: Maximum number of changes to return
            
        Returns:
            List of recent changes
        """
        try:
            from datetime import timedelta
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            cursor = self.db.changelogs.find(
                {"timestamp": {"$gte": cutoff_time}}
            ).sort("timestamp", DESCENDING).limit(limit)
            
            changes = []
            async for log in cursor:
                log['_id'] = str(log['_id'])
                changes.append(log)
            
            return changes
        except Exception as e:
            logger.error(f"Error getting recent changes: {e}")
            return []


# Global database instance
db = Database()

