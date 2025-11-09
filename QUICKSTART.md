# Quick Start Guide

This is a quick reference for getting started with the Books Crawler project.

## Prerequisites

- Python 3.11+
- MongoDB running (local or cloud)
- Git

## Installation (5 minutes)

```bash
# 1. Clone and navigate
git clone <repo-url>
cd scrapper-app

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your MongoDB URI and API keys

# 5. Ensure MongoDB is running
# Local: mongod --dbpath ./data/db
# Or use MongoDB Atlas cloud connection
```

## Basic Usage

### 1. Run Initial Crawl

```bash
python run_crawler.py
```

This will:
- Crawl all books from books.toscrape.com
- Store data in MongoDB
- Create checkpoint for resume capability
- Save raw HTML snapshots

Expected time: 5-10 minutes for ~1000 books

### 2. Start API Server

```bash
python run_api.py
```

Access API at: http://localhost:8000

View docs at: http://localhost:8000/docs

### 3. Start Scheduler (Optional)

```bash
python run_scheduler.py
```

This runs daily crawls at the configured time (default: 2 AM UTC)

## Quick API Test

```bash
# Get health status (no API key needed)
curl http://localhost:8000/health

# Get books (requires API key)
curl -H "X-API-Key: test-api-key-123" http://localhost:8000/books?limit=5

# Get changes
curl -H "X-API-Key: test-api-key-123" http://localhost:8000/changes
```

## Running Tests

```bash
pytest
```

## Common Issues

**MongoDB not found:**
```bash
# Install MongoDB or use Atlas cloud
# Update MONGODB_URI in .env
```

**Port already in use:**
```bash
# Change API_PORT in .env
# Default is 8000
```

**Module not found:**
```bash
# Ensure virtual environment is activated
# Run from project root directory
```

## Next Steps

1. Review the full README.md for detailed documentation
2. Import postman_collection.json into Postman for API testing
3. Check logs/ directory for application logs
4. View reports/ directory for change reports

## Project Structure (Simplified)

```
scrapper-app/
├── src/
│   ├── crawler/      # Web scraping logic
│   ├── scheduler/    # Scheduling & change detection
│   ├── api/          # REST API
│   ├── models/       # Data models
│   └── utils/        # Database, logging, helpers
├── tests/            # Test suite
├── run_crawler.py    # Run crawler
├── run_api.py        # Run API server
├── run_scheduler.py  # Run scheduler
└── README.md         # Full documentation
```

## Support

- Check logs/app.log for detailed logs
- Review README.md for comprehensive documentation
- Use /health endpoint to verify system status

---

Happy crawling! 🚀

