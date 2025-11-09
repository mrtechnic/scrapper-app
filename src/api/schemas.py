"""Pydantic schemas for API request/response models"""
from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


# Pagination models
class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(default=1, ge=1, description="Page number (starts at 1)")
    limit: int = Field(default=20, ge=1, le=100, description="Number of items per page")


class PaginatedResponse(BaseModel):
    """Generic paginated response"""
    items: List[Any]
    total: int
    page: int
    limit: int
    pages: int
    
    @classmethod
    def create(cls, items: List[Any], total: int, page: int, limit: int):
        """Create paginated response"""
        pages = (total + limit - 1) // limit  # Ceiling division
        return cls(
            items=items,
            total=total,
            page=page,
            limit=limit,
            pages=pages
        )


# Book response models
class BookResponse(BaseModel):
    """Book response model"""
    id: str = Field(alias="_id")
    name: str
    description: Optional[str]
    category: str
    price_excl_tax: float
    price_incl_tax: float
    availability: str
    num_reviews: int
    image_url: str
    rating: int
    source_url: str
    crawl_timestamp: datetime
    
    model_config = {
        "populate_by_name": True,
        "json_encoders": {datetime: lambda v: v.isoformat()}
    }


class BookDetailResponse(BookResponse):
    """Detailed book response including raw HTML"""
    content_hash: str
    raw_html: Optional[str] = None


# Query parameters for books
class BookQueryParams(BaseModel):
    """Query parameters for filtering books"""
    category: Optional[str] = Field(None, description="Filter by category")
    min_price: Optional[float] = Field(None, ge=0, description="Minimum price (inclusive)")
    max_price: Optional[float] = Field(None, ge=0, description="Maximum price (inclusive)")
    rating: Optional[int] = Field(None, ge=0, le=5, description="Filter by rating")
    sort_by: str = Field(default="name", description="Field to sort by (name, price_incl_tax, rating, num_reviews)")
    sort_order: str = Field(default="asc", description="Sort order (asc or desc)")
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")


# Change log models
class ChangeLogResponse(BaseModel):
    """Change log response model"""
    id: str = Field(alias="_id")
    book_id: str
    book_name: str
    change_type: str
    changed_fields: List[str]
    old_values: Dict[str, Any]
    new_values: Dict[str, Any]
    timestamp: datetime
    source_url: Optional[str]
    
    model_config = {
        "populate_by_name": True,
        "json_encoders": {datetime: lambda v: v.isoformat()}
    }


class ChangeQueryParams(BaseModel):
    """Query parameters for filtering changes"""
    book_id: Optional[str] = Field(None, description="Filter by book ID")
    change_type: Optional[str] = Field(None, description="Filter by change type")
    start_date: Optional[datetime] = Field(None, description="Start date for filtering")
    end_date: Optional[datetime] = Field(None, description="End date for filtering")
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=50, ge=1, le=100, description="Items per page")


# API responses
class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None


class MessageResponse(BaseModel):
    """Simple message response"""
    message: str
    data: Optional[Dict[str, Any]] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    database: str
    scheduler: Optional[Dict[str, Any]] = None

