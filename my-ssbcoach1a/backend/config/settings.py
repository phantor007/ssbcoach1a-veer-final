"""
SSB Coach 1A Backend - Configuration Settings
Application configuration with environment variable support
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # ===========================================
    # APPLICATION SETTINGS
    # ===========================================
    
    APP_NAME: str = Field(default="SSB Coach 1A Backend API", description="Application name")
    APP_VERSION: str = Field(default="1.0.0", description="Application version")
    ENVIRONMENT: str = Field(default="development", description="Environment (development/production)")
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    
    # ===========================================
    # SERVER SETTINGS
    # ===========================================
    
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    RELOAD: bool = Field(default=False, description="Enable hot reload")
    
    # ===========================================
    # DATABASE SETTINGS
    # ===========================================
    
    MONGODB_URL: str = Field(
        default="mongodb://localhost:27017", 
        description="MongoDB connection URL"
    )
    DATABASE_NAME: str = Field(default="ssbcoach1a", description="Database name")
    
    # ===========================================
    # SECURITY SETTINGS
    # ===========================================
    
    SECRET_KEY: str = Field(
        default="your-super-secret-key-change-this-in-production",
        description="Secret key for JWT and encryption"
    )
    JWT_SECRET: str = Field(
        default="your-jwt-secret-key-change-this-in-production",
        description="JWT secret key"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, description="Access token expiration time")
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, description="Refresh token expiration time")
    
    # ===========================================
    # CORS SETTINGS
    # ===========================================
    
    ALLOWED_ORIGINS: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "https://ssbcoach1a.com",
            "https://www.ssbcoach1a.com"
        ],
        description="Allowed CORS origins"
    )
    FRONTEND_URL: str = Field(
        default="http://localhost:3000",
        description="Frontend application URL"
    )
    
    # ===========================================
    # FEATURE FLAGS
    # ===========================================
    
    INIT_SAMPLE_DATA: bool = Field(default=True, description="Initialize sample data on startup")
    EMAIL_VERIFICATION_ENABLED: bool = Field(default=False, description="Enable email verification")
    SOCIAL_LOGIN_ENABLED: bool = Field(default=False, description="Enable social login")
    RATE_LIMITING_ENABLED: bool = Field(default=True, description="Enable rate limiting")
    
    # ===========================================
    # EMAIL SETTINGS (Optional)
    # ===========================================
    
    EMAIL_HOST: Optional[str] = Field(default=None, description="SMTP server host")
    EMAIL_PORT: int = Field(default=587, description="SMTP server port")
    EMAIL_USER: Optional[str] = Field(default=None, description="SMTP username")
    EMAIL_PASS: Optional[str] = Field(default=None, description="SMTP password")
    EMAIL_FROM: str = Field(
        default="SSB Coach 1A <noreply@ssbcoach1a.com>",
        description="Default sender email"
    )
    EMAIL_USE_TLS: bool = Field(default=True, description="Use TLS for email")
    
    # ===========================================
    # FILE UPLOAD SETTINGS
    # ===========================================
    
    UPLOAD_DIR: str = Field(default="uploads", description="Upload directory")
    MAX_FILE_SIZE: int = Field(default=5242880, description="Maximum file size in bytes (5MB)")
    ALLOWED_FILE_EXTENSIONS: List[str] = Field(
        default=["jpg", "jpeg", "png", "gif", "pdf", "doc", "docx"],
        description="Allowed file extensions"
    )
    
    # ===========================================
    # REDIS SETTINGS (Optional)
    # ===========================================
    
    REDIS_URL: Optional[str] = Field(default=None, description="Redis connection URL")
    REDIS_PASSWORD: Optional[str] = Field(default=None, description="Redis password")
    
    # ===========================================
    # LOGGING SETTINGS
    # ===========================================
    
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FILE: str = Field(default="logs/app.log", description="Log file path")
    LOG_MAX_SIZE: int = Field(default=10485760, description="Maximum log file size (10MB)")
    LOG_BACKUP_COUNT: int = Field(default=5, description="Number of log files to keep")
    
    # ===========================================
    # EXTERNAL SERVICES (Optional)
    # ===========================================
    
    # OpenAI API for AI features
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API key")
    
    # AWS S3 for file storage
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, description="AWS access key")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, description="AWS secret key")
    AWS_REGION: str = Field(default="us-east-1", description="AWS region")
    AWS_S3_BUCKET: Optional[str] = Field(default=None, description="S3 bucket name")
    
    # Stripe for payments
    STRIPE_PUBLISHABLE_KEY: Optional[str] = Field(default=None, description="Stripe publishable key")
    STRIPE_SECRET_KEY: Optional[str] = Field(default=None, description="Stripe secret key")
    
    # Razorpay for Indian payments
    RAZORPAY_KEY_ID: Optional[str] = Field(default=None, description="Razorpay key ID")
    RAZORPAY_KEY_SECRET: Optional[str] = Field(default=None, description="Razorpay key secret")
    
    # Google OAuth
    GOOGLE_CLIENT_ID: Optional[str] = Field(default=None, description="Google OAuth client ID")
    GOOGLE_CLIENT_SECRET: Optional[str] = Field(default=None, description="Google OAuth client secret")
    
    # Facebook OAuth
    FACEBOOK_APP_ID: Optional[str] = Field(default=None, description="Facebook app ID")
    FACEBOOK_APP_SECRET: Optional[str] = Field(default=None, description="Facebook app secret")
    
    # ===========================================
    # ANALYTICS & MONITORING (Optional)
    # ===========================================
    
    GOOGLE_ANALYTICS_ID: Optional[str] = Field(default=None, description="Google Analytics tracking ID")
    SENTRY_DSN: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")
    
    # ===========================================
    # RATE LIMITING SETTINGS
    # ===========================================
    
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Number of requests per window")
    RATE_LIMIT_WINDOW: int = Field(default=900, description="Rate limit window in seconds (15 minutes)")
    
    # ===========================================
    # PREMIUM FEATURES SETTINGS
    # ===========================================
    
    FREE_TEST_LIMIT: int = Field(default=5, description="Free tests per month for non-premium users")
    PREMIUM_MONTHLY_PRICE: int = Field(default=999, description="Premium monthly price in INR")
    PREMIUM_ANNUAL_PRICE: int = Field(default=9999, description="Premium annual price in INR")
    
    # ===========================================
    # ADVANCED SETTINGS
    # ===========================================
    
    # Database connection pool settings
    DB_MIN_CONNECTIONS: int = Field(default=1, description="Minimum database connections")
    DB_MAX_CONNECTIONS: int = Field(default=10, description="Maximum database connections")
    
    # API timeout settings
    API_TIMEOUT: int = Field(default=30, description="API request timeout in seconds")
    
    # Pagination defaults
    DEFAULT_PAGE_SIZE: int = Field(default=20, description="Default pagination size")
    MAX_PAGE_SIZE: int = Field(default=100, description="Maximum pagination size")
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        
    def __init__(self, **kwargs):
        """Initialize settings with environment variable validation."""
        super().__init__(**kwargs)
        
        # Set environment-specific defaults
        if self.ENVIRONMENT == "development":
            self.DEBUG = True
            self.RELOAD = True
            self.LOG_LEVEL = "DEBUG"
            self.INIT_SAMPLE_DATA = True
        elif self.ENVIRONMENT == "production":
            self.DEBUG = False
            self.RELOAD = False
            self.LOG_LEVEL = "INFO"
            self.INIT_SAMPLE_DATA = False
            
        # Validate required settings in production
        if self.ENVIRONMENT == "production":
            if self.SECRET_KEY == "your-super-secret-key-change-this-in-production":
                raise ValueError("SECRET_KEY must be set in production")
            if self.JWT_SECRET == "your-jwt-secret-key-change-this-in-production":
                raise ValueError("JWT_SECRET must be set in production")
                
    @property
    def database_url(self) -> str:
        """Get complete database URL with database name."""
        if self.DATABASE_NAME:
            return f"{self.MONGODB_URL}/{self.DATABASE_NAME}"
        return self.MONGODB_URL
        
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.ENVIRONMENT == "development"
        
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.ENVIRONMENT == "production"
        
    @property
    def cors_origins(self) -> List[str]:
        """Get CORS origins list."""
        if isinstance(self.ALLOWED_ORIGINS, str):
            return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]
        return self.ALLOWED_ORIGINS


# Create settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings instance."""
    return settings