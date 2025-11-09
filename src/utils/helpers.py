"""Helper functions for common operations"""
import hashlib
import json
import re
from typing import Any, Dict
from datetime import datetime


def calculate_content_hash(data: Dict[str, Any]) -> str:
    """
    Calculate SHA-256 hash of book content for change detection
    
    Args:
        data: Dictionary of book data
        
    Returns:
        Hexadecimal hash string
    """
    # Extract only the fields that matter for change detection
    relevant_fields = [
        'name', 'description', 'category', 
        'price_excl_tax', 'price_incl_tax',
        'availability', 'num_reviews', 'rating'
    ]
    
    # Create a deterministic string representation
    content = {k: data.get(k) for k in relevant_fields if k in data}
    content_str = json.dumps(content, sort_keys=True)
    
    return hashlib.sha256(content_str.encode()).hexdigest()


def parse_price(price_str: str) -> float:
    """
    Parse price string to float
    
    Args:
        price_str: Price string (e.g., '£51.77', '$19.99')
        
    Returns:
        Price as float
    """
    # Remove currency symbols and convert to float
    price_clean = re.sub(r'[^\d.]', '', price_str)
    try:
        return float(price_clean)
    except ValueError:
        return 0.0


def parse_availability(availability_str: str) -> tuple[str, int]:
    """
    Parse availability string to extract status and count
    
    Args:
        availability_str: Availability string (e.g., 'In stock (22 available)')
        
    Returns:
        Tuple of (status, count)
    """
    # Extract number if present
    match = re.search(r'\((\d+)\s+available\)', availability_str)
    count = int(match.group(1)) if match else 0
    
    # Determine status
    if 'in stock' in availability_str.lower():
        status = 'In Stock'
    elif 'out of stock' in availability_str.lower():
        status = 'Out of Stock'
    else:
        status = availability_str
    
    return status, count


def parse_rating(rating_class: str) -> int:
    """
    Parse rating from CSS class name
    
    Args:
        rating_class: CSS class string (e.g., 'star-rating Three')
        
    Returns:
        Rating as integer (0-5)
    """
    rating_map = {
        'Zero': 0,
        'One': 1,
        'Two': 2,
        'Three': 3,
        'Four': 4,
        'Five': 5
    }
    
    for word in rating_class.split():
        if word in rating_map:
            return rating_map[word]
    
    return 0


def parse_number_of_reviews(reviews_str: str) -> int:
    """
    Parse number of reviews from string
    
    Args:
        reviews_str: Reviews string
        
    Returns:
        Number of reviews as integer
    """
    try:
        return int(reviews_str)
    except (ValueError, TypeError):
        return 0


def format_datetime(dt: datetime) -> str:
    """
    Format datetime to ISO string
    
    Args:
        dt: Datetime object
        
    Returns:
        ISO formatted string
    """
    return dt.isoformat()


def create_absolute_url(base_url: str, relative_url: str) -> str:
    """
    Create absolute URL from base and relative URLs
    
    Args:
        base_url: Base URL
        relative_url: Relative URL
        
    Returns:
        Absolute URL
    """
    from urllib.parse import urljoin
    return urljoin(base_url, relative_url)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    return filename[:200]

