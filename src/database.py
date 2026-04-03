"""
PolyCopy - Database Connection Module

This module provides MongoDB connection management with retry logic,
connection pooling, and health checks.

Story 1.4: Database Connection
"""
import os
import time
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from pymongo import MongoClient, errors
from pymongo.database import Database
from pymongo.collection import Collection
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from loguru import logger

from config.settings import settings


class DatabaseManager:
    """Manages MongoDB connections and operations."""
    
    def __init__(self, uri: Optional[str] = None, db_name: Optional[str] = None):
        """
        Initialize database manager.
        
        Args:
            uri: MongoDB connection URI (defaults to settings.MONGO_URI)
            db_name: Database name (defaults to "polycopy")
        """
        self.uri = uri or settings.MONGO_URI
        self.db_name = db_name or "polycopy"
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self._connected = False
        self._max_retries = 5
        self._retry_delay = 2  # seconds
        
    async def connect(self) -> bool:
        """
        Establish connection to MongoDB with retry logic.
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._connected and self.client:
            logger.debug("Already connected to MongoDB")
            return True
        
        for attempt in range(self._max_retries):
            try:
                logger.info(f"Connecting to MongoDB (attempt {attempt + 1}/{self._max_retries})...")
                
                # Create async client with connection pooling
                self.client = AsyncIOMotorClient(
                    self.uri,
                    maxPoolSize=10,
                    minPoolSize=1,
                    maxIdleTimeMS=30000,
                    connectTimeoutMS=5000,
                    serverSelectionTimeoutMS=5000,
                    retryWrites=True
                )
                
                # Test connection
                await self.client.admin.command('ping')
                
                self.db = self.client[self.db_name]
                self._connected = True
                
                logger.success(f"✅ Connected to MongoDB: {self.db_name}")
                
                # Create indexes if needed
                await self._create_indexes()
                
                return True
                
            except errors.ConnectionFailure as e:
                logger.warning(f"MongoDB connection failed (attempt {attempt + 1}): {e}")
                if attempt < self._max_retries - 1:
                    logger.info(f"Retrying in {self._retry_delay} seconds...")
                    await asyncio.sleep(self._retry_delay)
                else:
                    logger.error("❌ Failed to connect to MongoDB after all retries")
                    return False
            except Exception as e:
                logger.error(f"Unexpected error connecting to MongoDB: {e}")
                return False
        
        return False
    
    async def _create_indexes(self) -> None:
        """Create necessary database indexes."""
        try:
            # UserActivity collection indexes
            user_activity = self.db.useractivity
            await user_activity.create_index(
                [("transactionHash", 1)], 
                unique=True, 
                background=True
            )
            await user_activity.create_index(
                [("walletAddress", 1), ("timestamp", -1)], 
                background=True
            )
            await user_activity.create_index(
                [("asset", 1), ("conditionId", 1)], 
                background=True
            )
            await user_activity.create_index(
                [("bot", 1), ("botExcutedTime", 1)], 
                background=True
            )
            
            # UserPosition collection indexes
            user_position = self.db.userposition
            await user_position.create_index(
                [("walletAddress", 1), ("asset", 1)], 
                unique=True, 
                background=True
            )
            
            logger.info("✅ Database indexes created/verified")
            
        except Exception as e:
            logger.warning(f"Failed to create indexes: {e}")
    
    async def disconnect(self) -> None:
        """Close database connection."""
        if self.client:
            self.client.close()
            self._connected = False
            logger.info("Disconnected from MongoDB")
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform database health check.
        
        Returns:
            Dictionary with health status information
        """
        try:
            if not self.client:
                return {
                    "status": "error",
                    "message": "No client connection",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            
            # Test ping
            start_time = time.time()
            await self.client.admin.command('ping')
            latency_ms = (time.time() - start_time) * 1000
            
            # Get server info
            server_info = await self.client.server_info()
            
            return {
                "status": "healthy",
                "latency_ms": round(latency_ms, 2),
                "version": server_info.get("version", "unknown"),
                "database": self.db_name,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    # Collection access methods
    
    def get_collection(self, name: str) -> Collection:
        """Get a collection by name."""
        if not self.db:
            raise RuntimeError("Database not connected")
        return self.db[name]
    
    async def insert_one(self, collection: str, document: Dict[str, Any]) -> Optional[str]:
        """
        Insert a document into a collection.
        
        Returns:
            Inserted ID as string, or None on failure
        """
        try:
            result = await self.db[collection].insert_one(document)
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to insert into {collection}: {e}")
            return None
    
    async def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Find a single document."""
        try:
            return await self.db[collection].find_one(query)
        except Exception as e:
            logger.error(f"Failed to find in {collection}: {e}")
            return None
    
    async def update_one(
        self, 
        collection: str, 
        query: Dict[str, Any], 
        update: Dict[str, Any],
        upsert: bool = False
    ) -> bool:
        """
        Update a single document.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            result = await self.db[collection].update_one(
                query, 
                update, 
                upsert=upsert
            )
            return result.modified_count > 0 or result.upserted_id is not None
        except Exception as e:
            logger.error(f"Failed to update in {collection}: {e}")
            return False
    
    async def find_many(
        self, 
        collection: str, 
        query: Dict[str, Any],
        limit: int = 100,
        sort: Optional[List[tuple]] = None
    ) -> List[Dict[str, Any]]:
        """Find multiple documents."""
        try:
            cursor = self.db[collection].find(query)
            
            if sort:
                cursor = cursor.sort(sort)
            
            if limit > 0:
                cursor = cursor.limit(limit)
            
            return await cursor.to_list(length=limit)
        except Exception as e:
            logger.error(f"Failed to find many in {collection}: {e}")
            return []
    
    async def count_documents(self, collection: str, query: Dict[str, Any]) -> int:
        """Count documents in a collection."""
        try:
            return await self.db[collection].count_documents(query)
        except Exception as e:
            logger.error(f"Failed to count in {collection}: {e}")
            return 0
    
    async def delete_one(self, collection: str, query: Dict[str, Any]) -> bool:
        """Delete a single document."""
        try:
            result = await self.db[collection].delete_one(query)
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Failed to delete from {collection}: {e}")
            return False
    
    # Atomic operations for trade processing (race condition prevention)
    
    async def atomic_update_one(
        self,
        collection: str,
        query: Dict[str, Any],
        update: Dict[str, Any],
        upsert: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Atomic update with return of updated document.
        
        Returns:
            Updated document or None if not found
        """
        try:
            result = await self.db[collection].find_one_and_update(
                query,
                update,
                upsert=upsert,
                return_document=True  # Return updated document
            )
            return result
        except Exception as e:
            logger.error(f"Failed atomic update in {collection}: {e}")
            return None


# Global database instance
db_manager = DatabaseManager()


async def get_database() -> DatabaseManager:
    """Get the global database manager instance."""
    if not db_manager._connected:
        await db_manager.connect()
    return db_manager


@asynccontextmanager
async def get_db_session():
    """
    Async context manager for database operations.
    
    Usage:
        async with get_db_session() as db:
            result = await db.find_one("collection", {"key": "value"})
    """
    db = await get_database()
    try:
        yield db
    finally:
        # Could add session cleanup here if needed
        pass


async def close_database() -> None:
    """Close the global database connection."""
    await db_manager.disconnect()


# Import asyncio for sleep
import asyncio


if __name__ == "__main__":
    # Test database connection
    async def test_database():
        db = await get_database()
        
        # Health check
        health = await db.health_check()
        print(f"Database health: {health}")
        
        # Test basic operations
        test_doc = {
            "test": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Test document"
        }
        
        # Insert
        doc_id = await db.insert_one("test", test_doc)
        print(f"Inserted test document: {doc_id}")
        
        # Find
        found = await db.find_one("test", {"test": True})
        print(f"Found test document: {found}")
        
        # Clean up
        await db.delete_one("test", {"test": True})
        print("Test document deleted")
        
        await close_database()
        print("✅ Database test completed")
    
    import asyncio
    asyncio.run(test_database())
