"""
Database engine for Aurora/PostgreSQL operations
Manages connections and session handling
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import Engine
from typing import Generator
import logging

from ops_copilot.config import DATABASE_URL

logger = logging.getLogger(__name__)


class DatabaseEngine:
    """Singleton database engine manager"""
    
    _instance = None
    _engine: Engine = None
    _SessionLocal = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseEngine, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._engine is None:
            self._initialize_engine()
    
    def _initialize_engine(self):
        """Initialize SQLAlchemy engine with connection pooling"""
        try:
            self._engine = create_engine(
                DATABASE_URL,
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600,
                echo=False,
                pool_pre_ping=True  # Test connections before using them
            )
            
            # Register connection event listeners for debugging
            @event.listens_for(Engine, "connect")
            def receive_connect(dbapi_conn, connection_record):
                pass  # Add custom connection setup if needed
            
            self._SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self._engine
            )
            
            logger.info("Database engine initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database engine: {e}")
            raise
    
    def get_session(self) -> Session:
        """Get a new database session"""
        if self._SessionLocal is None:
            self._initialize_engine()
        return self._SessionLocal()
    
    def get_engine(self) -> Engine:
        """Get the SQLAlchemy engine"""
        if self._engine is None:
            self._initialize_engine()
        return self._engine
    
    def session_generator(self) -> Generator[Session, None, None]:
        """Context manager for database sessions"""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """Test database connectivity"""
        try:
            with self.session_generator() as session:
                session.execute("SELECT 1")
            logger.info("Database health check passed")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


# Singleton instance
db_engine = DatabaseEngine()


def get_session() -> Generator[Session, None, None]:
    """Dependency injection for database sessions (FastAPI compatible)"""
    session = db_engine.get_session()
    try:
        yield session
    finally:
        session.close()
