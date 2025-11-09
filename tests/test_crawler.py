"""Test suite for crawler functionality"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from bs4 import BeautifulSoup

from src.crawler.parser import BookParser
from src.crawler.scraper import BookScraper


# Sample HTML for testing
SAMPLE_BOOK_HTML = """
<html>
    <head><title>Test Book</title></head>
    <body>
        <h1>A Light in the Attic</h1>
        <div id="product_description"></div>
        <p>A collection of poems...</p>
        <ul class="breadcrumb">
            <li><a href="/">Home</a></li>
            <li><a href="/books">Books</a></li>
            <li><a href="/category/poetry">Poetry</a></li>
        </ul>
        <table class="table-striped">
            <tr><th>Price (excl. tax)</th><td>£51.77</td></tr>
            <tr><th>Price (incl. tax)</th><td>£51.77</td></tr>
            <tr><th>Availability</th><td>In stock (22 available)</td></tr>
            <tr><th>Number of reviews</th><td>0</td></tr>
        </table>
        <p class="star-rating Three"></p>
        <div class="item active">
            <img src="../../../media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg" />
        </div>
    </body>
</html>
"""

SAMPLE_LISTING_HTML = """
<html>
    <body>
        <article class="product_pod">
            <h3><a href="catalogue/book1.html">Book 1</a></h3>
        </article>
        <article class="product_pod">
            <h3><a href="catalogue/book2.html">Book 2</a></h3>
        </article>
        <li class="next">
            <a href="catalogue/page-2.html">next</a>
        </li>
    </body>
</html>
"""


class TestBookParser:
    """Test BookParser class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.parser = BookParser("https://books.toscrape.com")
    
    def test_parse_book_detail_page(self):
        """Test parsing book detail page"""
        book_data = self.parser.parse_book_detail_page(
            SAMPLE_BOOK_HTML,
            "https://books.toscrape.com/catalogue/book1.html"
        )
        
        assert book_data is not None
        assert book_data['name'] == "A Light in the Attic"
        assert book_data['category'] == "Poetry"
        assert book_data['price_excl_tax'] == 51.77
        assert book_data['price_incl_tax'] == 51.77
        assert book_data['rating'] == 3
        assert book_data['num_reviews'] == 0
        assert 'image_url' in book_data
    
    def test_parse_book_listing_page(self):
        """Test parsing book listing page"""
        book_urls, next_url = self.parser.parse_book_listing_page(SAMPLE_LISTING_HTML)
        
        assert len(book_urls) == 2
        assert 'book1.html' in book_urls[0]
        assert 'book2.html' in book_urls[1]
        assert next_url is not None
        assert 'page-2.html' in next_url
    
    def test_parse_price(self):
        """Test price parsing"""
        from src.utils.helpers import parse_price
        
        assert parse_price("£51.77") == 51.77
        assert parse_price("$19.99") == 19.99
        assert parse_price("invalid") == 0.0
    
    def test_parse_rating(self):
        """Test rating parsing"""
        from src.utils.helpers import parse_rating
        
        assert parse_rating("star-rating One") == 1
        assert parse_rating("star-rating Three") == 3
        assert parse_rating("star-rating Five") == 5
        assert parse_rating("star-rating Invalid") == 0


@pytest.mark.asyncio
class TestBookScraper:
    """Test BookScraper class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.scraper = BookScraper()
    
    async def test_fetch_with_retry_success(self):
        """Test successful fetch with retry logic"""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.text = "test html"
        mock_response.raise_for_status = Mock()
        mock_client.get.return_value = mock_response
        
        result = await self.scraper.fetch_with_retry(mock_client, "http://test.com")
        
        assert result == "test html"
        mock_client.get.assert_called_once()
    
    async def test_fetch_with_retry_failure(self):
        """Test fetch failure after retries"""
        mock_client = AsyncMock()
        mock_client.get.side_effect = Exception("Network error")
        
        result = await self.scraper.fetch_with_retry(mock_client, "http://test.com")
        
        assert result is None
        assert mock_client.get.call_count == self.scraper.retry_attempts
    
    def test_checkpoint_save_load(self):
        """Test checkpoint save and load"""
        test_urls = {"http://test1.com", "http://test2.com"}
        
        self.scraper.save_checkpoint(test_urls)
        loaded_urls = self.scraper.load_checkpoint()
        
        assert loaded_urls == test_urls
    
    def test_calculate_content_hash(self):
        """Test content hash calculation"""
        from src.utils.helpers import calculate_content_hash
        
        data1 = {'name': 'Book', 'price_incl_tax': 10.0}
        data2 = {'name': 'Book', 'price_incl_tax': 10.0}
        data3 = {'name': 'Book', 'price_incl_tax': 15.0}
        
        hash1 = calculate_content_hash(data1)
        hash2 = calculate_content_hash(data2)
        hash3 = calculate_content_hash(data3)
        
        assert hash1 == hash2
        assert hash1 != hash3

