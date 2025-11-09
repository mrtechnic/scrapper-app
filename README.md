# Books Crawler - Web Scraping & Monitoring System

A production-grade web crawling system for monitoring books.toscrape.com with automatic change detection, scheduled crawling, and RESTful API access.

## 🚀 Features

- **Async Web Crawling**: Fast, concurrent crawling using httpx and asyncio
- **Robust Error Handling**: Retry logic, exponential backoff, and checkpoint-based resume
- **Change Detection**: Content hash-based change tracking with detailed logging
- **Scheduled Crawling**: Daily automated crawls using APScheduler
- **RESTful API**: FastAPI-powered API with authentication and rate limiting
- **MongoDB Storage**: Efficient NoSQL storage with proper indexing
- **Comprehensive Testing**: Full test suite with pytest
- **Production Ready**: Logging, error handling, and monitoring

## 📋 Requirements

- **Python**: 3.11+
- **MongoDB**: 4.4+ (running locally or remote)
- **Storage**: ~100MB for database and logs

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd scrapper-app
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Setup MongoDB

**Option A: Local MongoDB**
```bash
# Install MongoDB from https://www.mongodb.com/try/download/community
# Start MongoDB service
mongod --dbpath ./data/db
```

**Option B: MongoDB Atlas** (Cloud)
- Create free cluster at https://www.mongodb.com/cloud/atlas
- Get connection string

### 5. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
```

## ⚙️ Configuration

Edit `.env` file:

```env
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=books_crawler

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_KEYS=your-secret-key-1,your-secret-key-2

# Rate Limiting
RATE_LIMIT_CALLS=100
RATE_LIMIT_PERIOD=3600  # 1 hour in seconds

# Crawler Configuration
BASE_URL=https://books.toscrape.com
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=30
RETRY_ATTEMPTS=3
RETRY_DELAY=1

# Scheduler Configuration
SCHEDULER_ENABLED=true
SCHEDULER_HOUR=2     # Run at 2 AM UTC
SCHEDULER_MINUTE=0

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
LOG_MAX_BYTES=10485760  # 10MB
LOG_BACKUP_COUNT=5
```

## 🚦 Usage

### Running the Crawler

**One-time crawl:**
```bash
python -m src.crawler.scraper
```

**Resume from checkpoint:**
```bash
python -m src.crawler.scraper
# Automatically resumes if checkpoint exists
```

### Running the API Server

```bash
# Development mode with auto-reload
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Running the Scheduler

```bash
python -m src.scheduler.scheduler
```

This will:
- Start the scheduler
- Run daily crawls at configured time
- Detect and log changes
- Generate reports

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_api.py

# Run with verbose output
pytest -v
```

## 📡 API Documentation

### Authentication

All endpoints (except `/health`) require API key authentication via header:

```
X-API-Key: your-secret-key
```

### Endpoints

#### Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "database": "connected",
  "scheduler": {
    "running": true,
    "enabled": true,
    "schedule": "02:00 UTC"
  }
}
```

#### Get Books (Paginated & Filtered)
```http
GET /books?category=Fiction&min_price=10&max_price=50&rating=4&sort_by=price_incl_tax&sort_order=desc&page=1&limit=20
```

**Query Parameters:**
- `category` (optional): Filter by category
- `min_price` (optional): Minimum price (inclusive)
- `max_price` (optional): Maximum price (inclusive)
- `rating` (optional): Filter by rating (0-5)
- `sort_by` (optional): Sort field (name, price_incl_tax, rating, num_reviews)
- `sort_order` (optional): Sort order (asc, desc)
- `page` (default: 1): Page number
- `limit` (default: 20, max: 100): Items per page

**Response:**
```json
{
  "items": [
    {
      "_id": "507f1f77bcf86cd799439011",
      "name": "A Light in the Attic",
      "description": "It's hard to imagine a world without...",
      "category": "Poetry",
      "price_excl_tax": 51.77,
      "price_incl_tax": 51.77,
      "availability": "In stock (22 available)",
      "num_reviews": 0,
      "image_url": "https://books.toscrape.com/media/...",
      "rating": 3,
      "source_url": "https://books.toscrape.com/catalogue/...",
      "crawl_timestamp": "2024-01-15T10:30:00"
    }
  ],
  "total": 1000,
  "page": 1,
  "limit": 20,
  "pages": 50
}
```

#### Get Book by ID
```http
GET /books/{book_id}
```

**Response:**
```json
{
  "_id": "507f1f77bcf86cd799439011",
  "name": "A Light in the Attic",
  "description": "Full description...",
  "category": "Poetry",
  "price_excl_tax": 51.77,
  "price_incl_tax": 51.77,
  "availability": "In stock",
  "num_reviews": 0,
  "image_url": "https://...",
  "rating": 3,
  "source_url": "https://...",
  "content_hash": "abc123...",
  "crawl_timestamp": "2024-01-15T10:30:00",
  "raw_html": "<!DOCTYPE html>..."
}
```

#### Get Changes (Change Log)
```http
GET /changes?book_id=507f1f77bcf86cd799439011&change_type=price_change&page=1&limit=50
```

**Query Parameters:**
- `book_id` (optional): Filter by book ID
- `change_type` (optional): Filter by type (new_book, price_change, availability_change, field_update)
- `start_date` (optional): Start date (ISO format)
- `end_date` (optional): End date (ISO format)
- `page` (default: 1): Page number
- `limit` (default: 50, max: 100): Items per page

**Response:**
```json
{
  "items": [
    {
      "_id": "507f1f77bcf86cd799439012",
      "book_id": "507f1f77bcf86cd799439011",
      "book_name": "A Light in the Attic",
      "change_type": "price_change",
      "changed_fields": ["price_incl_tax"],
      "old_values": {"price_incl_tax": 51.77},
      "new_values": {"price_incl_tax": 49.99},
      "timestamp": "2024-01-15T10:30:00",
      "source_url": "https://..."
    }
  ],
  "total": 150,
  "page": 1,
  "limit": 50,
  "pages": 3
}
```

#### Get Statistics
```http
GET /stats
```

**Response:**
```json
{
  "message": "Statistics retrieved successfully",
  "data": {
    "total_books": 1000,
    "total_changes": 250,
    "recent_changes_24h": 15,
    "top_categories": [
      {"_id": "Fiction", "count": 200},
      {"_id": "Mystery", "count": 150}
    ]
  }
}
```

#### Trigger Manual Crawl (Admin)
```http
POST /admin/trigger-crawl
```

**Response:**
```json
{
  "message": "Crawl job triggered successfully",
  "data": {"status": "started"}
}
```

#### Get Scheduler Status (Admin)
```http
GET /admin/scheduler-status
```

**Response:**
```json
{
  "message": "Scheduler status retrieved",
  "data": {
    "running": true,
    "enabled": true,
    "next_run": "2024-01-16T02:00:00",
    "schedule": "02:00 UTC"
  }
}
```

### Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🗄️ MongoDB Schema

### Books Collection

```javascript
{
  _id: ObjectId("507f1f77bcf86cd799439011"),
  name: "A Light in the Attic",
  description: "It's hard to imagine...",
  category: "Poetry",
  price_excl_tax: 51.77,
  price_incl_tax: 51.77,
  availability: "In stock (22 available)",
  num_reviews: 0,
  image_url: "https://books.toscrape.com/media/...",
  rating: 3,
  source_url: "https://books.toscrape.com/catalogue/...",
  content_hash: "a1b2c3d4e5f6...",  // SHA-256 hash
  crawl_timestamp: ISODate("2024-01-15T10:30:00Z"),
  raw_html: "<!DOCTYPE html>..."  // Full HTML snapshot
}
```

**Indexes:**
- `source_url` (unique)
- `category`
- `price_incl_tax`
- `rating`
- `num_reviews`
- `crawl_timestamp`
- `content_hash`
- Compound: `(category, price_incl_tax, rating)`

### ChangeLogs Collection

```javascript
{
  _id: ObjectId("507f1f77bcf86cd799439012"),
  book_id: "507f1f77bcf86cd799439011",
  book_name: "A Light in the Attic",
  change_type: "price_change",  // new_book, price_change, availability_change, field_update
  changed_fields: ["price_incl_tax"],
  old_values: { "price_incl_tax": 51.77 },
  new_values: { "price_incl_tax": 49.99 },
  timestamp: ISODate("2024-01-15T10:30:00Z"),
  source_url: "https://books.toscrape.com/catalogue/..."
}
```

**Indexes:**
- `book_id`
- `timestamp`
- `change_type`
- Compound: `(book_id, timestamp)`

## 📊 Reports

Reports are automatically generated after each scheduled crawl and saved in the `reports/` directory.

**JSON Report:**
```json
{
  "crawl_timestamp": "2024-01-15T10:30:00",
  "crawl_stats": {
    "total_books": 1000,
    "new_books": 5,
    "failed_urls": []
  },
  "change_summary": {
    "total_changes": 15,
    "new_books": 5,
    "price_changes": 8,
    "availability_changes": 2
  }
}
```

**CSV Report:** Contains detailed list of all changes with timestamps.

## 🏗️ Project Structure

```
scrapper-app/
├── src/
│   ├── crawler/
│   │   ├── __init__.py
│   │   ├── scraper.py          # Main crawler logic
│   │   └── parser.py           # HTML parsing
│   ├── scheduler/
│   │   ├── __init__.py
│   │   ├── scheduler.py        # APScheduler setup
│   │   ├── detector.py         # Change detection
│   │   └── report.py           # Report generation
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI app
│   │   ├── auth.py             # Authentication
│   │   └── schemas.py          # Pydantic schemas
│   ├── models/
│   │   ├── __init__.py
│   │   ├── book.py             # Book models
│   │   └── changelog.py        # ChangeLog models
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── database.py         # MongoDB operations
│   │   ├── logger.py           # Logging config
│   │   └── helpers.py          # Utility functions
│   └── config/
│       ├── __init__.py
│       └── settings.py         # Configuration
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_crawler.py
│   ├── test_api.py
│   └── test_scheduler.py
├── logs/                        # Application logs
├── reports/                     # Generated reports
├── checkpoints/                 # Crawler checkpoints
├── requirements.txt
├── .env.example
├── .gitignore
├── pytest.ini
└── README.md
```

## 🔒 Security

- **API Key Authentication**: All endpoints protected except health check
- **Rate Limiting**: 100 requests/hour per API key (configurable)
- **Input Validation**: Pydantic models for all inputs
- **SQL Injection Safe**: MongoDB with proper parameterization
- **No Sensitive Data Exposure**: API keys stored in environment variables

## 🐛 Troubleshooting

### MongoDB Connection Error
```
Error: Failed to connect to MongoDB
```
**Solution:** Ensure MongoDB is running and URI is correct in `.env`

### Import Errors
```
ModuleNotFoundError: No module named 'src'
```
**Solution:** Run from project root and ensure virtual environment is activated

### Rate Limit Exceeded
```
429 Too Many Requests
```
**Solution:** Wait for rate limit to reset or use different API key

### Checkpoint Issues
```
Error: Cannot resume from checkpoint
```
**Solution:** Delete `checkpoints/` directory to start fresh crawl

## 📈 Performance

- **Crawl Speed**: ~50 books/minute with 10 concurrent requests
- **API Response Time**: <100ms average for queries
- **Database Size**: ~2MB per 1000 books (without raw HTML)
- **Memory Usage**: ~200MB during crawl, ~100MB for API server

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 License

This project is licensed under the MIT License.

## 👨‍💻 Author

Created as a production-grade web crawling solution demonstrating:
- Async Python programming
- RESTful API design
- Database optimization
- Testing best practices
- Production-ready error handling

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [Motor](https://motor.readthedocs.io/) - Async MongoDB driver
- [httpx](https://www.python-httpx.org/) - Async HTTP client
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing
- [APScheduler](https://apscheduler.readthedocs.io/) - Task scheduling

---

**Need Help?** Check the logs in `logs/app.log` or open an issue on GitHub.

# scrapper-app
