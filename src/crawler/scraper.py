"""Async web scraper for books.toscrape.com"""
import asyncio
from typing import Optional, List, Dict, Any
import httpx
from pathlib import Path
import json
from datetime import datetime

from src.config.settings import settings
from src.utils.logger import logger
from src.utils.helpers import calculate_content_hash
from src.utils.database import db
from src.crawler.parser import BookParser
from src.models.book import BookCreate


class BookScraper:
    """Async web scraper with retry logic and error handling"""
    
    def __init__(self):
        self.base_url = settings.base_url
        self.parser = BookParser(self.base_url)
        self.max_concurrent = settings.max_concurrent_requests
        self.timeout = settings.request_timeout
        self.retry_attempts = settings.retry_attempts
        self.retry_delay = settings.retry_delay
        self.checkpoint_file = Path("checkpoints/crawler_checkpoint.json")
        self.stats = {
            'total_books': 0,
            'new_books': 0,
            'failed_urls': [],
            'start_time': None,
            'end_time': None
        }
        
    async def fetch_with_retry(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        """
        Fetch URL with exponential backoff retry logic
        
        Args:
            client: HTTP client
            url: URL to fetch
            
        Returns:
            HTML content or None if all retries failed
        """
        for attempt in range(self.retry_attempts):
            try:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                logger.debug(f"Successfully fetched: {url}")
                return response.text
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error {e.response.status_code} for {url}, attempt {attempt + 1}/{self.retry_attempts}")
                if e.response.status_code == 404:
                    # Don't retry on 404
                    return None
            except httpx.RequestError as e:
                logger.warning(f"Request error for {url}: {e}, attempt {attempt + 1}/{self.retry_attempts}")
            except Exception as e:
                logger.error(f"Unexpected error fetching {url}: {e}")
                
            # Exponential backoff
            if attempt < self.retry_attempts - 1:
                wait_time = self.retry_delay * (2 ** attempt)
                logger.debug(f"Waiting {wait_time}s before retry...")
                await asyncio.sleep(wait_time)
        
        logger.error(f"Failed to fetch {url} after {self.retry_attempts} attempts")
        self.stats['failed_urls'].append(url)
        return None
    
    async def scrape_book(self, client: httpx.AsyncClient, book_url: str, semaphore: asyncio.Semaphore) -> Optional[Dict[str, Any]]:
        """
        Scrape a single book page
        
        Args:
            client: HTTP client
            book_url: URL of the book page
            semaphore: Semaphore to limit concurrent requests
            
        Returns:
            Book data dictionary or None
        """
        async with semaphore:
            html = await self.fetch_with_retry(client, book_url)
            if not html:
                return None
            
            # Parse book data
            book_data = self.parser.parse_book_detail_page(html, book_url)
            if not book_data:
                return None
            
            # Add raw HTML and content hash
            book_data['raw_html'] = html
            book_data['content_hash'] = calculate_content_hash(book_data)
            
            return book_data
    
    async def get_all_book_urls(self, client: httpx.AsyncClient) -> List[str]:
        """
        Get all book URLs from all pages
        
        Args:
            client: HTTP client
            
        Returns:
            List of all book URLs
        """
        all_book_urls = []
        current_url = f"{self.base_url}/catalogue/page-1.html"
        
        logger.info("Collecting all book URLs...")
        
        while current_url:
            html = await self.fetch_with_retry(client, current_url)
            if not html:
                break
            
            book_urls, next_url = self.parser.parse_book_listing_page(html)
            all_book_urls.extend(book_urls)
            
            logger.info(f"Found {len(book_urls)} books on {current_url}, total: {len(all_book_urls)}")
            current_url = next_url
            
            # Small delay to be polite
            await asyncio.sleep(0.5)
        
        logger.info(f"Total book URLs collected: {len(all_book_urls)}")
        return all_book_urls
    
    def load_checkpoint(self) -> set:
        """
        Load checkpoint of successfully crawled URLs
        
        Returns:
            Set of crawled URLs
        """
        if not self.checkpoint_file.exists():
            return set()
        
        try:
            with open(self.checkpoint_file, 'r') as f:
                data = json.load(f)
                return set(data.get('crawled_urls', []))
        except Exception as e:
            logger.error(f"Error loading checkpoint: {e}")
            return set()
    
    def save_checkpoint(self, crawled_urls: set):
        """
        Save checkpoint of crawled URLs
        
        Args:
            crawled_urls: Set of successfully crawled URLs
        """
        try:
            self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.checkpoint_file, 'w') as f:
                json.dump({
                    'crawled_urls': list(crawled_urls),
                    'last_updated': datetime.utcnow().isoformat()
                }, f)
            logger.debug(f"Checkpoint saved: {len(crawled_urls)} URLs")
        except Exception as e:
            logger.error(f"Error saving checkpoint: {e}")
    
    async def crawl_all_books(self, resume: bool = True) -> Dict[str, Any]:
        """
        Crawl all books from the website
        
        Args:
            resume: Whether to resume from last checkpoint
            
        Returns:
            Crawl statistics
        """
        self.stats['start_time'] = datetime.utcnow()
        logger.info("Starting book crawl...")
        
        # Load checkpoint if resuming
        crawled_urls = self.load_checkpoint() if resume else set()
        if crawled_urls:
            logger.info(f"Resuming from checkpoint with {len(crawled_urls)} already crawled URLs")
        
        async with httpx.AsyncClient(follow_redirects=True) as client:
            # Get all book URLs
            all_book_urls = await self.get_all_book_urls(client)
            self.stats['total_books'] = len(all_book_urls)
            
            # Filter out already crawled URLs
            urls_to_crawl = [url for url in all_book_urls if url not in crawled_urls]
            logger.info(f"URLs to crawl: {len(urls_to_crawl)}")
            
            if not urls_to_crawl:
                logger.info("No new URLs to crawl")
                self.stats['end_time'] = datetime.utcnow()
                return self.stats
            
            # Create semaphore to limit concurrent requests
            semaphore = asyncio.Semaphore(self.max_concurrent)
            
            # Scrape books concurrently
            tasks = [self.scrape_book(client, url, semaphore) for url in urls_to_crawl]
            
            # Process results as they complete
            for i, coro in enumerate(asyncio.as_completed(tasks)):
                book_data = await coro
                
                if book_data:
                    try:
                        # Create book model
                        book_create = BookCreate(**book_data)
                        
                        # Insert into database
                        book_id = await db.insert_book(book_create)
                        
                        if book_id:
                            self.stats['new_books'] += 1
                            crawled_urls.add(book_data['source_url'])
                        
                        # Save checkpoint periodically
                        if (i + 1) % 10 == 0:
                            self.save_checkpoint(crawled_urls)
                            logger.info(f"Progress: {i + 1}/{len(urls_to_crawl)} books processed")
                        
                    except Exception as e:
                        logger.error(f"Error processing book data: {e}")
        
        # Final checkpoint save
        self.save_checkpoint(crawled_urls)
        
        self.stats['end_time'] = datetime.utcnow()
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info(f"Crawl completed in {duration:.2f} seconds")
        logger.info(f"New books added: {self.stats['new_books']}")
        logger.info(f"Failed URLs: {len(self.stats['failed_urls'])}")
        
        return self.stats
    
    async def crawl_single_book(self, book_url: str) -> Optional[Dict[str, Any]]:
        """
        Crawl a single book (useful for testing)
        
        Args:
            book_url: URL of the book to crawl
            
        Returns:
            Book data or None
        """
        async with httpx.AsyncClient(follow_redirects=True) as client:
            semaphore = asyncio.Semaphore(1)
            return await self.scrape_book(client, book_url, semaphore)


# Convenience function to run crawler
async def run_crawler(resume: bool = True) -> Dict[str, Any]:
    """
    Run the book crawler
    
    Args:
        resume: Whether to resume from checkpoint
        
    Returns:
        Crawl statistics
    """
    await db.connect()
    try:
        scraper = BookScraper()
        stats = await scraper.crawl_all_books(resume=resume)
        return stats
    finally:
        await db.disconnect()


if __name__ == "__main__":
    # Run crawler from command line
    asyncio.run(run_crawler())

