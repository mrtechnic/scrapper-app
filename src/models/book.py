"""Pydantic models for book data"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl, field_validator
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic"""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, _):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")


class BookBase(BaseModel):
    """Base book model with core fields"""
    name: str = Field(..., description="Name of the book")
    description: Optional[str] = Field(None, description="Description of the book")
    category: str = Field(..., description="Book category")
    price_excl_tax: float = Field(..., description="Price excluding tax")
    price_incl_tax: float = Field(..., description="Price including tax")
    availability: str = Field(..., description="Availability status")
    num_reviews: int = Field(..., description="Number of reviews")
    image_url: str = Field(..., description="URL of the book cover image")
    rating: int = Field(..., ge=0, le=5, description="Rating (0-5 stars)")
    
    @field_validator('rating', mode='before')
    @classmethod
    def validate_rating(cls, v):
        """Convert string rating to int if needed"""
        if isinstance(v, str):
            rating_map = {
                'Zero': 0, 'One': 1, 'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5
            }
            return rating_map.get(v, 0)
        return v


class Book(BookBase):
    """Complete book model with metadata"""
    id: Optional[str] = Field(default=None, alias="_id")
    source_url: str = Field(..., description="Source URL of the book page")
    content_hash: str = Field(..., description="SHA-256 hash of book content for change detection")
    crawl_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Timestamp of when this data was crawled")
    raw_html: Optional[str] = Field(None, description="Raw HTML snapshot of the page")
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class BookInDB(Book):
    """Book model as stored in database"""
    pass


class BookCreate(BookBase):
    """Model for creating a new book"""
    source_url: str
    content_hash: str
    raw_html: Optional[str] = None


class BookUpdate(BaseModel):
    """Model for updating book fields"""
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price_excl_tax: Optional[float] = None
    price_incl_tax: Optional[float] = None
    availability: Optional[str] = None
    num_reviews: Optional[int] = None
    image_url: Optional[str] = None
    rating: Optional[int] = None
    content_hash: Optional[str] = None
    crawl_timestamp: Optional[datetime] = None
    raw_html: Optional[str] = None

