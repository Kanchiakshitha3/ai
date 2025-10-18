"""
Configuration settings for the Educator Administrative Assistant
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    app_name: str = "Educator Administrative Assistant"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # OpenAI Configuration
    openai_api_key: str
    
    # Database
    database_url: str = "sqlite:///./admin_assistant.db"
    
    # Authentication
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Google Calendar API
    google_calendar_credentials_file: Optional[str] = None
    google_calendar_token_file: Optional[str] = None
    
    # University System API
    university_api_base_url: Optional[str] = None
    university_api_key: Optional[str] = None
    university_api_secret: Optional[str] = None
    
    # Email Configuration
    smtp_server: Optional[str] = None
    smtp_port: int = 587
    email_username: Optional[str] = None
    email_password: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
