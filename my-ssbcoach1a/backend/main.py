"""
SSB Coach 1A Backend - Fixed Main App with PYTHONPATH Fix
Resolves Python import issues in Docker containers
"""

import sys
import os
from pathlib import Path

# CRITICAL FIX: Add current directory and parent to Python path
# This resolves Docker import issues
current_dir = Path(__file__).parent.absolute()
parent_dir = current_dir.parent.absolute()

# Add paths to sys.path if not already there
paths_to_add = [
    str(current_dir),
    str(parent_dir),
    '/app',
    '/app/backend'
]

for path in paths_to_add:
    if path not in sys.path:
        sys.path.insert(0, path)

# Now import everything else
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware  
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from contextlib import asynccontextmanager
import logging
import time
from datetime import datetime
import uvicorn
from typing import Dict, Any

# Configure logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import with absolute path resolution and error handling
def safe_import(module_path: str, fallback=None):
    """Safely import modules with fallback"""
    try:
        # Try various import methods
        import importlib
        
        # Method 1: Direct import
        try:
            return importlib.import_module(module_path)
        except ImportError:
            pass
        
        # Method 2: Try with app prefix
        try:
            return importlib.import_module(f"app.{module_path}")
        except ImportError:
            pass
            
        # Method 3: Try with backend prefix  
        try:
            return importlib.import_module(f"backend.{module_path}")
        except ImportError:
            pass
            
        # Method 4: Try relative import
        try:
            parts = module_path.split('.')
            if len(parts) > 1:
                module_name = parts[-1]
                return importlib.import_module(f".{module_name}", package='.'.join(parts[:-1]))
        except ImportError:
            pass
            
        logger.warning(f"Could not import {module_path}, using fallback")
        return fallback
        
    except Exception as e:
        logger.error(f"Import error for {module_path}: {e}")
        return fallback

# Try to import database with fallback
database_module = safe_import('services.database')
database = getattr(database_module, 'database_manager', None) if database_module else None

# Try to import routes with fallback
auth_routes = safe_import('routes.auth')
users_routes = safe_import('routes.users')
tests_routes = safe_import('routes.tests')
coaches_routes = safe_import('routes.coaches')
centers_routes = safe_import('routes.centers')
blog_routes = safe_import('routes.blog')
analytics_routes = safe_import('routes.analytics')

# Lifespan events for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    logger.info("🚀 Starting SSB Coach 1A Backend...")
    logger.info(f"📁 Python path: {sys.path[:3]}...")  # Show first 3 paths
    
    try:
        # Initialize database connection
        if database:
            await database.connect_to_mongo()
            logger.info("✅ Database connected successfully")
        else:
            logger.warning("⚠️ Database module not loaded, running without database")
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        # Don't raise - allow app to start without database for debugging
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down SSB Coach 1A Backend...")
    try:
        if database:
            await database.close_mongo_connection()
            logger.info("✅ Database connection closed")
    except Exception as e:
        logger.error(f"❌ Error during shutdown: {e}")

# Create FastAPI application
app = FastAPI(
    title="SSB Coach 1A API",
    description="Comprehensive SSB Interview Preparation Platform API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["*"]
)

# CORS middleware - CRITICAL for frontend-backend communication
cors_origins = [
    "http://localhost:3000",
    "http://localhost:80",
    "http://127.0.0.1:3000",
    "http://frontend:3000",
    "https://ssbcoach1a.com", 
    "https://www.ssbcoach1a.com"
]

# Get additional CORS origins from environment
cors_env = os.getenv("CORS_ORIGINS", "")
if cors_env:
    cors_origins.extend([origin.strip() for origin in cors_env.split(",")])

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time to response headers."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(f"{process_time:.4f}")
    return response

# Global exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with proper JSON response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False, 
            "message": exc.detail, 
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(Exception) 
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False, 
            "message": "Internal server error", 
            "status_code": 500,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for deployment monitoring."""
    try:
        db_status = "disconnected"
        if database:
            try:
                db_health = await database.check_database_health()
                db_status = db_health.get("status", "unknown")
            except:
                db_status = "error"
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": db_status,
            "version": "1.0.0",
            "environment": os.getenv("NODE_ENV", "development"),
            "python_version": sys.version,
            "modules_loaded": {
                "database": database is not None,
                "auth_routes": auth_routes is not None,
                "users_routes": users_routes is not None,
                "tests_routes": tests_routes is not None,
                "coaches_routes": coaches_routes is not None,
                "centers_routes": centers_routes is not None,
                "blog_routes": blog_routes is not None,
                "analytics_routes": analytics_routes is not None
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "SSB Coach 1A API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat()
    }

# Function to safely include routes
def include_router_safely(router_module, prefix: str, tags: list):
    """Include router with comprehensive error handling."""
    try:
        if router_module and hasattr(router_module, 'router'):
            app.include_router(router_module.router, prefix=prefix, tags=tags)
            logger.info(f"✅ Included router: {prefix}")
            return True
        elif router_module:
            # Try to get router differently
            router_obj = getattr(router_module, 'app', None) or getattr(router_module, 'api_router', None)
            if router_obj:
                app.include_router(router_obj, prefix=prefix, tags=tags)
                logger.info(f"✅ Included router (alt method): {prefix}")
                return True
        
        logger.warning(f"⚠️ Router not available: {prefix}")
        return False
    except Exception as e:
        logger.error(f"❌ Failed to include router {prefix}: {e}")
        return False

# Include all route modules
routers_loaded = 0
total_routers = 7

if include_router_safely(auth_routes, "/api/auth", ["Authentication"]):
    routers_loaded += 1
if include_router_safely(users_routes, "/api/users", ["Users"]):
    routers_loaded += 1  
if include_router_safely(tests_routes, "/api/tests", ["Tests"]):
    routers_loaded += 1
if include_router_safely(coaches_routes, "/api/coaches", ["Coaches"]):
    routers_loaded += 1
if include_router_safely(centers_routes, "/api/centers", ["Centers"]):
    routers_loaded += 1
if include_router_safely(blog_routes, "/api/blog", ["Blog"]):
    routers_loaded += 1
if include_router_safely(analytics_routes, "/api/analytics", ["Analytics"]):
    routers_loaded += 1

logger.info(f"📊 Routers loaded: {routers_loaded}/{total_routers}")

# Add a development-only endpoint to show loaded modules
@app.get("/debug/modules")
async def debug_modules():
    """Debug endpoint to show loaded modules (remove in production)."""
    if os.getenv("NODE_ENV") == "production":
        raise HTTPException(status_code=404, detail="Not found")
    
    return {
        "sys_path": sys.path[:5],  # First 5 paths
        "current_dir": str(current_dir),
        "modules": {
            "database": str(database_module),
            "auth_routes": str(auth_routes),
            "users_routes": str(users_routes),
            "tests_routes": str(tests_routes),
            "coaches_routes": str(coaches_routes),
            "centers_routes": str(centers_routes),
            "blog_routes": str(blog_routes),
            "analytics_routes": str(analytics_routes)
        },
        "environment": dict(os.environ)
    }

if __name__ == "__main__":
    # Run with uvicorn for development
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("NODE_ENV") != "production",
        log_level="info"
    )