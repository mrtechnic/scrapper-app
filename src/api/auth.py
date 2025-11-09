"""Authentication and authorization middleware"""
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from src.config.settings import settings
from src.utils.logger import logger


# API Key header scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Verify API key from request header
    
    Args:
        api_key: API key from header
        
    Returns:
        The API key if valid
        
    Raises:
        HTTPException: If API key is invalid
    """
    valid_keys = settings.api_keys_list
    
    if api_key not in valid_keys:
        logger.warning(f"Invalid API key attempt: {api_key[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key"
        )
    
    return api_key


async def optional_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[str]:
    """
    Optional API key verification (for public endpoints with rate limiting)
    
    Args:
        api_key: API key from header (optional)
        
    Returns:
        The API key if provided and valid, None otherwise
    """
    if not api_key:
        return None
    
    valid_keys = settings.api_keys_list
    
    if api_key in valid_keys:
        return api_key
    
    return None

