"""Main entry point for running the API server"""
import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn
from src.config.settings import settings
from src.utils.logger import logger


def main():
    """Run the API server"""
    logger.info(f"Starting API server on {settings.api_host}:{settings.api_port}")
    
    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()

