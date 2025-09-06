"""
SSB Coach 1A Backend - Production Database Connection with Timeout Handling
Complete MongoDB connection manager with proper error handling and reconnection
"""

import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure, ConfigurationError
from typing import Optional
import os
import time
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.database = None
        self.connection_string = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self.database_name = os.getenv("MONGODB_DATABASE", "ssbcoach1a")
        self.is_connected = False
        self.max_retries = 5
        self.retry_delay = 2  # seconds
        self.connection_timeout = 10000  # 10 seconds
        self.server_selection_timeout = 5000  # 5 seconds
        
    async def connect_to_mongo(self) -> bool:
        """
        Establish connection to MongoDB with proper error handling and retries
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Attempting to connect to MongoDB (attempt {attempt + 1}/{self.max_retries})")
                
                # MongoDB connection options
                client_options = {
                    'serverSelectionTimeoutMS': self.server_selection_timeout,
                    'connectTimeoutMS': self.connection_timeout,
                    'socketTimeoutMS': 30000,  # 30 seconds
                    'maxPoolSize': 10,
                    'minPoolSize': 1,
                    'maxIdleTimeMS': 30000,
                    'waitQueueTimeoutMS': 5000,
                    'retryWrites': True,
                    'retryReads': True,
                    'compressors': ['zlib'],
                    'zlibCompressionLevel': 6
                }
                
                # Create client with timeout options
                self.client = AsyncIOMotorClient(
                    self.connection_string,
                    **client_options
                )
                
                # Test the connection
                await asyncio.wait_for(
                    self.client.admin.command('ping'),
                    timeout=10.0
                )
                
                # Get database instance
                self.database = self.client[self.database_name]
                
                # Test database access
                await asyncio.wait_for(
                    self.database.list_collection_names(),
                    timeout=10.0
                )
                
                self.is_connected = True
                logger.info(f"Successfully connected to MongoDB database: {self.database_name}")
                
                # Create indexes if they don't exist
                await self.create_indexes()
                
                return True
                
            except ServerSelectionTimeoutError as e:
                logger.error(f"MongoDB server selection timeout (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries - 1:
                    logger.error("Failed to connect to MongoDB after all retries - server selection timeout")
                    raise ConnectionError(f"MongoDB connection failed: Server selection timeout. Check if MongoDB is running and accessible.")
                    
            except ConnectionFailure as e:
                logger.error(f"MongoDB connection failure (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries - 1:
                    logger.error("Failed to connect to MongoDB after all retries - connection failure")
                    raise ConnectionError(f"MongoDB connection failed: {str(e)}")
                    
            except ConfigurationError as e:
                logger.error(f"MongoDB configuration error: {e}")
                raise ConnectionError(f"MongoDB configuration error: {str(e)}")
                
            except asyncio.TimeoutError:
                logger.error(f"MongoDB connection timeout (attempt {attempt + 1})")
                if attempt == self.max_retries - 1:
                    logger.error("Failed to connect to MongoDB after all retries - timeout")
                    raise ConnectionError("MongoDB connection timeout. Check your connection string and network.")
                    
            except Exception as e:
                logger.error(f"Unexpected MongoDB connection error (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries - 1:
                    logger.error(f"Failed to connect to MongoDB after all retries - unexpected error: {e}")
                    raise ConnectionError(f"MongoDB connection failed: {str(e)}")
            
            # Wait before retrying
            if attempt < self.max_retries - 1:
                wait_time = self.retry_delay * (2 ** attempt)  # Exponential backoff
                logger.info(f"Waiting {wait_time} seconds before retry...")
                await asyncio.sleep(wait_time)
        
        return False
    
    async def close_mongo_connection(self):
        """
        Close MongoDB connection gracefully
        """
        if self.client:
            try:
                logger.info("Closing MongoDB connection...")
                self.client.close()
                self.is_connected = False
                logger.info("MongoDB connection closed successfully")
            except Exception as e:
                logger.error(f"Error closing MongoDB connection: {e}")
    
    async def check_connection(self) -> bool:
        """
        Check if MongoDB connection is still active
        """
        if not self.client:
            return False
            
        try:
            await asyncio.wait_for(
                self.client.admin.command('ping'),
                timeout=5.0
            )
            return True
        except Exception as e:
            logger.warning(f"MongoDB connection check failed: {e}")
            self.is_connected = False
            return False
    
    async def reconnect(self) -> bool:
        """
        Attempt to reconnect to MongoDB
        """
        logger.info("Attempting to reconnect to MongoDB...")
        await self.close_mongo_connection()
        return await self.connect_to_mongo()
    
    async def get_database(self):
        """
        Get database instance with connection check
        """
        if not self.is_connected or not await self.check_connection():
            logger.warning("Database not connected, attempting to reconnect...")
            if not await self.reconnect():
                raise ConnectionError("Could not establish database connection")
        
        return self.database
    
    async def create_indexes(self):
        """
        Create database indexes for optimal performance
        """
        try:
            db = self.database
            
            # Users collection indexes
            await db.users.create_index("email", unique=True)
            await db.users.create_index("username", unique=True)
            await db.users.create_index("created_at")
            
            # Test attempts collection indexes  
            await db.test_attempts.create_index([("user_id", 1), ("created_at", -1)])
            await db.test_attempts.create_index("test_id")
            await db.test_attempts.create_index("created_at")
            
            # Tests collection indexes
            await db.tests.create_index("test_type")
            await db.tests.create_index("is_active")
            await db.tests.create_index("difficulty_level")
            
            # Coaches collection indexes
            await db.coaches.create_index("service_branch")
            await db.coaches.create_index("is_featured")
            await db.coaches.create_index("rating")
            
            # Blog posts collection indexes
            await db.blog_posts.create_index("category")
            await db.blog_posts.create_index("is_published")
            await db.blog_posts.create_index("created_at")
            
            # SSB centers collection indexes
            await db.ssb_centers.create_index("service_branch")
            await db.ssb_centers.create_index("location")
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating database indexes: {e}")

# Global database instance
database_manager = DatabaseManager()

@asynccontextmanager
async def get_database():
    """
    Context manager for database operations with automatic connection handling
    """
    try:
        db = await database_manager.get_database()
        yield db
    except Exception as e:
        logger.error(f"Database operation failed: {e}")
        raise

# Convenience functions
async def get_db():
    """Get database instance"""
    return await database_manager.get_database()

async def connect_to_database():
    """Connect to database"""
    return await database_manager.connect_to_mongo()

async def close_database_connection():
    """Close database connection"""
    await database_manager.close_mongo_connection()

async def check_database_health():
    """Check database health for health endpoints"""
    try:
        if not database_manager.is_connected:
            return {"status": "disconnected", "message": "No active database connection"}
            
        db = await database_manager.get_database()
        
        # Test query performance
        start_time = time.time()
        await db.command('ping')
        response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        return {
            "status": "connected",
            "response_time_ms": round(response_time, 2),
            "database_name": database_manager.database_name
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "error", "message": str(e)}

# Export for use in main application
__all__ = [
    'database_manager',
    'get_database', 
    'get_db',
    'connect_to_database',
    'close_database_connection',
    'check_database_health',
    'DatabaseManager'
]