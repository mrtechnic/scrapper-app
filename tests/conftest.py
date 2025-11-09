"""Conftest for pytest configuration and fixtures"""
import pytest
import asyncio
from typing import Generator


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_book_data():
    """Sample book data for testing"""
    return {
        'name': 'Test Book',
        'description': 'A test book description',
        'category': 'Fiction',
        'price_excl_tax': 9.99,
        'price_incl_tax': 10.99,
        'availability': 'In stock (10 available)',
        'num_reviews': 5,
        'image_url': 'http://test.com/image.jpg',
        'rating': 4,
        'source_url': 'http://test.com/book1.html'
    }


@pytest.fixture
def sample_changelog_data():
    """Sample changelog data for testing"""
    return {
        'book_id': '507f1f77bcf86cd799439011',
        'book_name': 'Test Book',
        'change_type': 'price_change',
        'changed_fields': ['price_incl_tax'],
        'old_values': {'price_incl_tax': 10.0},
        'new_values': {'price_incl_tax': 12.0},
        'source_url': 'http://test.com/book1.html'
    }

