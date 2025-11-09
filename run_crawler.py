"""Main entry point for running the crawler"""
import asyncio
import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawler.scraper import run_crawler
from src.utils.logger import logger


def main():
    """Run the crawler"""
    logger.info("Starting Books Crawler...")
    
    try:
        stats = asyncio.run(run_crawler(resume=True))
        
        logger.info("Crawl completed successfully!")
        logger.info(f"Statistics: {stats}")
        
    except KeyboardInterrupt:
        logger.info("Crawler interrupted by user")
    except Exception as e:
        logger.error(f"Crawler failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

