"""Test suite for API endpoints"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from src.api.main import app
from src.models.book import Book


# Test API key
TEST_API_KEY = "test-api-key-123"


class TestAPIEndpoints:
    """Test API endpoints"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.client = TestClient(app)
        self.headers = {"X-API-Key": TEST_API_KEY}
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert 'status' in data
        assert 'timestamp' in data
    
    def test_api_key_required(self):
        """Test that API key is required for protected endpoints"""
        response = self.client.get("/books")
        
        assert response.status_code == 403
    
    def test_invalid_api_key(self):
        """Test invalid API key"""
        headers = {"X-API-Key": "invalid-key"}
        response = self.client.get("/books", headers=headers)
        
        assert response.status_code == 403
    
    @patch('src.api.main.db')
    async def test_get_books(self, mock_db):
        """Test GET /books endpoint"""
        mock_db.query_books = AsyncMock(return_value=([], 0))
        
        response = self.client.get("/books", headers=self.headers)
        
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data
        assert 'total' in data
        assert 'page' in data
    
    @patch('src.api.main.db')
    async def test_get_books_with_filters(self, mock_db):
        """Test GET /books with filters"""
        mock_book = {
            '_id': '507f1f77bcf86cd799439011',
            'name': 'Test Book',
            'category': 'Fiction',
            'price_incl_tax': 10.0,
            'price_excl_tax': 9.0,
            'rating': 4,
            'availability': 'In stock',
            'num_reviews': 5,
            'image_url': 'http://test.com/image.jpg',
            'source_url': 'http://test.com',
            'crawl_timestamp': datetime.utcnow(),
            'description': 'Test description'
        }
        mock_db.query_books = AsyncMock(return_value=([mock_book], 1))
        
        response = self.client.get(
            "/books?category=Fiction&min_price=5&max_price=15&rating=4",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 1
    
    @patch('src.api.main.db')
    async def test_get_book_by_id(self, mock_db):
        """Test GET /books/{id} endpoint"""
        mock_book = {
            '_id': '507f1f77bcf86cd799439011',
            'name': 'Test Book',
            'category': 'Fiction',
            'price_incl_tax': 10.0,
            'price_excl_tax': 9.0,
            'rating': 4,
            'availability': 'In stock',
            'num_reviews': 5,
            'image_url': 'http://test.com/image.jpg',
            'source_url': 'http://test.com',
            'crawl_timestamp': datetime.utcnow(),
            'content_hash': 'abc123',
            'description': 'Test description'
        }
        mock_db.get_book_by_id = AsyncMock(return_value=mock_book)
        
        response = self.client.get("/books/507f1f77bcf86cd799439011", headers=self.headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'Test Book'
    
    @patch('src.api.main.db')
    async def test_get_book_not_found(self, mock_db):
        """Test GET /books/{id} with invalid ID"""
        mock_db.get_book_by_id = AsyncMock(return_value=None)
        
        response = self.client.get("/books/invalid-id", headers=self.headers)
        
        assert response.status_code == 404
    
    @patch('src.api.main.db')
    async def test_get_changes(self, mock_db):
        """Test GET /changes endpoint"""
        mock_db.get_changelogs = AsyncMock(return_value=([], 0))
        
        response = self.client.get("/changes", headers=self.headers)
        
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data
        assert 'total' in data
    
    @patch('src.api.main.db')
    async def test_get_statistics(self, mock_db):
        """Test GET /stats endpoint"""
        mock_db.db.books.count_documents = AsyncMock(return_value=100)
        mock_db.db.changelogs.count_documents = AsyncMock(return_value=50)
        mock_db.db.books.aggregate = MagicMock()
        mock_db.db.books.aggregate.return_value.to_list = AsyncMock(return_value=[])
        
        response = self.client.get("/stats", headers=self.headers)
        
        assert response.status_code == 200
        data = response.json()
        assert 'data' in data
    
    def test_invalid_sort_by(self):
        """Test invalid sort_by parameter"""
        response = self.client.get("/books?sort_by=invalid", headers=self.headers)
        
        assert response.status_code == 400


class TestAuthentication:
    """Test authentication and authorization"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.client = TestClient(app)
    
    def test_missing_api_key(self):
        """Test request without API key"""
        response = self.client.get("/books")
        
        assert response.status_code == 403
    
    def test_valid_api_key(self):
        """Test request with valid API key"""
        headers = {"X-API-Key": TEST_API_KEY}
        
        with patch('src.api.main.db'):
            response = self.client.get("/books", headers=headers)
            # Should not be 403
            assert response.status_code != 403


class TestPagination:
    """Test pagination functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.client = TestClient(app)
        self.headers = {"X-API-Key": TEST_API_KEY}
    
    @patch('src.api.main.db')
    async def test_pagination_params(self, mock_db):
        """Test pagination parameters"""
        mock_db.query_books = AsyncMock(return_value=([], 0))
        
        response = self.client.get("/books?page=2&limit=10", headers=self.headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data['page'] == 2
        assert data['limit'] == 10
    
    @patch('src.api.main.db')
    async def test_invalid_pagination(self, mock_db):
        """Test invalid pagination parameters"""
        response = self.client.get("/books?page=0", headers=self.headers)
        
        assert response.status_code == 422  # Validation error

