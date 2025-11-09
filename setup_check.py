#!/usr/bin/env python3
"""
Setup script for Books Crawler project
Verifies all requirements and helps with initial setup
"""
import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check if Python version is 3.11+"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 11:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} - OK")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro} - Need 3.11+")
        return False


def check_mongodb():
    """Check if MongoDB is accessible"""
    print("\nChecking MongoDB connection...")
    try:
        from pymongo import MongoClient
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        print("✓ MongoDB connection - OK")
        return True
    except Exception as e:
        print(f"✗ MongoDB connection - Failed")
        print(f"  Error: {e}")
        print("  Please ensure MongoDB is running or configure MONGODB_URI in .env")
        return False


def check_env_file():
    """Check if .env file exists"""
    print("\nChecking environment configuration...")
    env_file = Path(".env")
    if env_file.exists():
        print("✓ .env file - OK")
        return True
    else:
        print("✗ .env file - Not found")
        print("  Creating from .env.example...")
        example = Path(".env.example")
        if example.exists():
            import shutil
            shutil.copy(example, env_file)
            print("✓ Created .env file")
            print("  Please edit .env with your configuration")
            return True
        else:
            print("✗ .env.example not found")
            return False


def check_dependencies():
    """Check if dependencies are installed"""
    print("\nChecking dependencies...")
    required = [
        'fastapi', 'uvicorn', 'httpx', 'beautifulsoup4', 
        'motor', 'pymongo', 'pydantic', 'APScheduler'
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package.lower().replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    if not missing:
        print("✓ All dependencies installed - OK")
        return True
    else:
        print(f"✗ Missing dependencies: {', '.join(missing)}")
        print("  Run: pip install -r requirements.txt")
        return False


def create_directories():
    """Create necessary directories"""
    print("\nCreating directories...")
    dirs = ['logs', 'reports', 'checkpoints']
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
    print(f"✓ Created directories: {', '.join(dirs)}")
    return True


def main():
    """Main setup function"""
    print("=" * 60)
    print("Books Crawler - Setup & Verification")
    print("=" * 60)
    
    checks = [
        check_python_version(),
        check_dependencies(),
        check_env_file(),
        create_directories(),
        check_mongodb(),
    ]
    
    print("\n" + "=" * 60)
    if all(checks):
        print("✓ All checks passed!")
        print("\nYou can now run:")
        print("  python run_crawler.py   - Run the crawler")
        print("  python run_api.py       - Start the API server")
        print("  python run_scheduler.py - Start the scheduler")
        print("  pytest                  - Run tests")
    else:
        print("✗ Some checks failed. Please fix the issues above.")
        print("\nFor help, see:")
        print("  README.md      - Full documentation")
        print("  QUICKSTART.md  - Quick start guide")
        sys.exit(1)
    
    print("=" * 60)


if __name__ == "__main__":
    main()

