"""Application configuration management using pydantic-settings"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # MongoDB Configuration
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "books_crawler"
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_keys: str = "test-api-key-123"
    
    # Rate Limiting
    rate_limit_calls: int = 100
    rate_limit_period: int = 3600  # seconds (1 hour)
    
    # Crawler Configuration
    base_url: str = "https://books.toscrape.com"
    max_concurrent_requests: int = 10
    request_timeout: int = 30
    retry_attempts: int = 3
    retry_delay: int = 1  # seconds
    
    # Scheduler Configuration
    scheduler_enabled: bool = True
    scheduler_hour: int = 2
    scheduler_minute: int = 0
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    log_max_bytes: int = 10485760  # 10MB
    log_backup_count: int = 5
    
    # Email Alerting (Optional)
    enable_email_alerts: bool = False
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    alert_email: str = ""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    @property
    def api_keys_list(self) -> List[str]:
        """Parse API keys from comma-separated string"""
        return [key.strip() for key in self.api_keys.split(",") if key.strip()]


# Global settings instance
settings = Settings()

