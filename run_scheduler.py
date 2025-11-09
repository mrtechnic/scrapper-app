"""Main entry point for running the scheduler"""
import asyncio
import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scheduler.scheduler import run_scheduler
from src.utils.logger import logger


def main():
    """Run the scheduler"""
    logger.info("Starting Books Crawler Scheduler...")
    
    try:
        asyncio.run(run_scheduler())
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
    except Exception as e:
        logger.error(f"Scheduler failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

