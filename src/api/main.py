"""FastAPI main application"""
from fastapi import FastAPI, HTTPException, Depends, Query, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Optional, List
from datetime import datetime
from pymongo import ASCENDING, DESCENDING
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from src.config.settings import settings
from src.utils.database import db
from src.utils.logger import logger
from src.api.schemas import (
    BookResponse, BookDetailResponse, ChangeLogResponse,
    BookQueryParams, ChangeQueryParams, PaginatedResponse,
    MessageResponse, HealthResponse, ErrorResponse
)
from src.api.auth import verify_api_key
from src.scheduler.scheduler import crawler_scheduler


# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)
rate_limit_string = f"{settings.rate_limit_calls}/{settings.rate_limit_period}seconds"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    # Startup
    logger.info("Starting up FastAPI application...")
    await db.connect()
    
    # Start scheduler if enabled
    if settings.scheduler_enabled:
        crawler_scheduler.start()
    
    yield
    
    # Shutdown
    logger.info("Shutting down FastAPI application...")
    crawler_scheduler.stop()
    await db.disconnect()


# Create FastAPI application
app = FastAPI(
    title="Books Crawler API",
    description="RESTful API for books.toscrape.com crawler with change detection",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add rate limiter state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(error=exc.detail).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc) if settings.log_level == "DEBUG" else None
        ).model_dump()
    )


# Health check endpoint (public)
@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check"
)
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Check API health status"""
    try:
        # Test database connection
        await db.client.admin.command('ping')
        db_status = "connected"
    except:
        db_status = "disconnected"
    
    scheduler_info = crawler_scheduler.get_job_status()
    
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        timestamp=datetime.utcnow(),
        database=db_status,
        scheduler=scheduler_info
    )


# Books endpoints
@app.get(
    "/books",
    response_model=PaginatedResponse,
    tags=["Books"],
    summary="Get books with filters and pagination",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit(rate_limit_string)
async def get_books(
    request: Request,
    category: Optional[str] = Query(None, description="Filter by category"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price"),
    rating: Optional[int] = Query(None, ge=0, le=5, description="Filter by rating"),
    sort_by: str = Query("name", description="Sort field (name, price_incl_tax, rating, num_reviews)"),
    sort_order: str = Query("asc", description="Sort order (asc or desc)"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page")
):
    """
    Get books with optional filters and pagination
    
    - **category**: Filter by book category
    - **min_price**: Minimum price (inclusive)
    - **max_price**: Maximum price (inclusive)
    - **rating**: Filter by star rating (0-5)
    - **sort_by**: Field to sort by (name, price_incl_tax, rating, num_reviews)
    - **sort_order**: Sort order (asc or desc)
    - **page**: Page number (starts at 1)
    - **limit**: Number of items per page (max 100)
    """
    # Validate sort_by field
    valid_sort_fields = ["name", "price_incl_tax", "rating", "num_reviews", "crawl_timestamp"]
    if sort_by not in valid_sort_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid sort_by field. Must be one of: {', '.join(valid_sort_fields)}"
        )
    
    # Determine sort order
    sort_direction = DESCENDING if sort_order.lower() == "desc" else ASCENDING
    
    # Calculate skip
    skip = (page - 1) * limit
    
    # Query database
    books, total = await db.query_books(
        category=category,
        min_price=min_price,
        max_price=max_price,
        rating=rating,
        sort_by=sort_by,
        sort_order=sort_direction,
        skip=skip,
        limit=limit
    )
    
    # Convert to response models
    book_responses = [BookResponse(**book) for book in books]
    
    return PaginatedResponse.create(
        items=[b.model_dump(by_alias=True) for b in book_responses],
        total=total,
        page=page,
        limit=limit
    )


@app.get(
    "/books/{book_id}",
    response_model=BookDetailResponse,
    tags=["Books"],
    summary="Get book by ID",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit(rate_limit_string)
async def get_book_by_id(request: Request, book_id: str):
    """
    Get detailed information about a specific book
    
    - **book_id**: MongoDB ObjectId of the book
    """
    book = await db.get_book_by_id(book_id)
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} not found"
        )
    
    return BookDetailResponse(**book)


@app.get(
    "/changes",
    response_model=PaginatedResponse,
    tags=["Changes"],
    summary="Get recent changes",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit(rate_limit_string)
async def get_changes(
    request: Request,
    book_id: Optional[str] = Query(None, description="Filter by book ID"),
    change_type: Optional[str] = Query(None, description="Filter by change type"),
    start_date: Optional[datetime] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="End date (ISO format)"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page")
):
    """
    Get recent changes to books
    
    - **book_id**: Filter by specific book ID
    - **change_type**: Filter by change type (new_book, price_change, availability_change, field_update)
    - **start_date**: Start date for filtering (ISO format)
    - **end_date**: End date for filtering (ISO format)
    - **page**: Page number (starts at 1)
    - **limit**: Number of items per page (max 100)
    """
    # Calculate skip
    skip = (page - 1) * limit
    
    # Query database
    changes, total = await db.get_changelogs(
        book_id=book_id,
        change_type=change_type,
        start_date=start_date,
        end_date=end_date,
        skip=skip,
        limit=limit
    )
    
    # Convert to response models
    change_responses = [ChangeLogResponse(**change) for change in changes]
    
    return PaginatedResponse.create(
        items=[c.model_dump(by_alias=True) for c in change_responses],
        total=total,
        page=page,
        limit=limit
    )


# Admin endpoints
@app.post(
    "/admin/trigger-crawl",
    response_model=MessageResponse,
    tags=["Admin"],
    summary="Manually trigger a crawl",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit("10/hour")
async def trigger_manual_crawl(request: Request):
    """
    Manually trigger a crawl job (runs asynchronously)
    """
    import asyncio
    
    # Run crawl in background
    asyncio.create_task(crawler_scheduler.trigger_manual_crawl())
    
    return MessageResponse(
        message="Crawl job triggered successfully",
        data={"status": "started"}
    )


@app.get(
    "/admin/scheduler-status",
    response_model=MessageResponse,
    tags=["Admin"],
    summary="Get scheduler status",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit(rate_limit_string)
async def get_scheduler_status(request: Request):
    """Get current scheduler status"""
    status = crawler_scheduler.get_job_status()
    return MessageResponse(
        message="Scheduler status retrieved",
        data=status
    )


@app.get(
    "/stats",
    response_model=MessageResponse,
    tags=["Statistics"],
    summary="Get crawler statistics",
    dependencies=[Depends(verify_api_key)]
)
@limiter.limit(rate_limit_string)
async def get_statistics(request: Request):
    """Get general statistics about the crawler"""
    try:
        total_books = await db.db.books.count_documents({})
        total_changes = await db.db.changelogs.count_documents({})
        
        # Get recent changes (last 24 hours)
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(hours=24)
        recent_changes = await db.db.changelogs.count_documents(
            {"timestamp": {"$gte": cutoff}}
        )
        
        # Get category counts
        pipeline = [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        categories = await db.db.books.aggregate(pipeline).to_list(10)
        
        return MessageResponse(
            message="Statistics retrieved successfully",
            data={
                "total_books": total_books,
                "total_changes": total_changes,
                "recent_changes_24h": recent_changes,
                "top_categories": categories
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving statistics: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )

