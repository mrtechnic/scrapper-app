"""Pydantic models for change tracking"""
from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class ChangeType(str, Enum):
    """Types of changes that can occur"""
    NEW_BOOK = "new_book"
    PRICE_CHANGE = "price_change"
    AVAILABILITY_CHANGE = "availability_change"
    FIELD_UPDATE = "field_update"
    DELETED = "deleted"


class ChangeLog(BaseModel):
    """Model for tracking changes to books"""
    id: Optional[str] = Field(default=None, alias="_id")
    book_id: str = Field(..., description="ID of the book that changed")
    book_name: str = Field(..., description="Name of the book for easy reference")
    change_type: ChangeType = Field(..., description="Type of change")
    changed_fields: list[str] = Field(default_factory=list, description="List of fields that changed")
    old_values: Dict[str, Any] = Field(default_factory=dict, description="Previous values of changed fields")
    new_values: Dict[str, Any] = Field(default_factory=dict, description="New values of changed fields")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="When the change was detected")
    source_url: Optional[str] = Field(None, description="URL of the book page")
    
    model_config = {
        "populate_by_name": True,
        "json_encoders": {datetime: lambda v: v.isoformat()}
    }


class ChangeLogCreate(BaseModel):
    """Model for creating a new change log entry"""
    book_id: str
    book_name: str
    change_type: ChangeType
    changed_fields: list[str] = []
    old_values: Dict[str, Any] = {}
    new_values: Dict[str, Any] = {}
    source_url: Optional[str] = None


class ChangeLogInDB(ChangeLog):
    """Change log model as stored in database"""
    pass

