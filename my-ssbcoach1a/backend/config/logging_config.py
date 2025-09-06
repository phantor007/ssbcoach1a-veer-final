"""
SSB Coach 1A Backend - Logging Configuration
Centralized logging setup for the application
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path


def setup_logging(
    log_level: str = "INFO",
    log_file: str = "logs/app.log",
    max_bytes: int = 10485760,  # 10MB
    backup_count: int = 5
) -> None:
    """
    Set up application logging with console and file handlers.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file
        max_bytes: Maximum size of log file before rotation
        backup_count: Number of backup files to keep
    """
    
    # Create logs directory if it doesn't exist
    log_dir = Path(log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    try:
        # File handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
        
    except Exception as e:
        console_handler.emit(logging.LogRecord(
            name='logging_config',
            level=logging.WARNING,
            pathname='',
            lineno=0,
            msg=f'Could not set up file logging: {e}',
            args=(),
            exc_info=None
        ))
    
    # Configure specific loggers
    
    # Reduce noise from external libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    logging.getLogger('motor').setLevel(logging.INFO)
    logging.getLogger('pymongo').setLevel(logging.WARNING)
    
    # FastAPI related loggers
    logging.getLogger('uvicorn').setLevel(logging.INFO)
    logging.getLogger('uvicorn.access').setLevel(logging.INFO)
    logging.getLogger('fastapi').setLevel(logging.INFO)
    
    # Application loggers
    logging.getLogger('ssbcoach1a').setLevel(logging.DEBUG)
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("SSB Coach 1A Backend - Logging System Initialized")
    logger.info(f"Log Level: {log_level}")
    logger.info(f"Log File: {log_file}")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info("=" * 60)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class ContextFilter(logging.Filter):
    """
    A filter to add context information to log records.
    """
    
    def filter(self, record):
        """Add context information to the log record."""
        # Add timestamp in ISO format
        record.iso_timestamp = datetime.utcnow().isoformat()
        
        # Add process ID
        record.process_id = os.getpid()
        
        # Add environment
        record.environment = os.getenv('ENVIRONMENT', 'development')
        
        return True


def setup_structured_logging():
    """
    Set up structured logging with JSON format (useful for production).
    """
    import json
    
    class JsonFormatter(logging.Formatter):
        """Custom JSON formatter for structured logging."""
        
        def format(self, record):
            """Format the log record as JSON."""
            log_entry = {
                'timestamp': datetime.utcnow().isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
                'process_id': os.getpid(),
                'environment': os.getenv('ENVIRONMENT', 'development')
            }
            
            # Add exception info if present
            if record.exc_info:
                log_entry['exception'] = self.formatException(record.exc_info)
            
            # Add extra fields
            for key, value in record.__dict__.items():
                if key not in [
                    'name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                    'filename', 'module', 'lineno', 'funcName', 'created',
                    'msecs', 'relativeCreated', 'thread', 'threadName',
                    'processName', 'process', 'exc_info', 'exc_text', 'stack_info'
                ]:
                    log_entry[key] = value
            
            return json.dumps(log_entry, default=str)
    
    # Get root logger
    root_logger = logging.getLogger()
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add JSON handler
    json_handler = logging.StreamHandler(sys.stdout)
    json_handler.setFormatter(JsonFormatter())
    root_logger.addHandler(json_handler)
    
    logger = logging.getLogger(__name__)
    logger.info("Structured JSON logging initialized")


def log_request(request_id: str, method: str, path: str, user_id: str = None):
    """
    Log HTTP request with context.
    
    Args:
        request_id: Unique request identifier
        method: HTTP method
        path: Request path
        user_id: User ID if authenticated
    """
    logger = logging.getLogger('ssbcoach1a.requests')
    
    extra = {
        'request_id': request_id,
        'method': method,
        'path': path,
        'user_id': user_id,
        'event_type': 'http_request'
    }
    
    logger.info(f"Request: {method} {path}", extra=extra)


def log_database_operation(operation: str, collection: str, duration: float = None, count: int = None):
    """
    Log database operation with context.
    
    Args:
        operation: Database operation (find, insert, update, delete)
        collection: Collection name
        duration: Operation duration in seconds
        count: Number of documents affected
    """
    logger = logging.getLogger('ssbcoach1a.database')
    
    extra = {
        'operation': operation,
        'collection': collection,
        'duration': duration,
        'count': count,
        'event_type': 'database_operation'
    }
    
    message = f"Database {operation} on {collection}"
    if duration is not None:
        message += f" took {duration:.3f}s"
    if count is not None:
        message += f" affected {count} documents"
    
    logger.debug(message, extra=extra)


def log_user_action(user_id: str, action: str, resource: str = None, success: bool = True):
    """
    Log user action with context.
    
    Args:
        user_id: User ID
        action: Action performed
        resource: Resource affected
        success: Whether the action was successful
    """
    logger = logging.getLogger('ssbcoach1a.user_actions')
    
    extra = {
        'user_id': user_id,
        'action': action,
        'resource': resource,
        'success': success,
        'event_type': 'user_action'
    }
    
    message = f"User {user_id} {action}"
    if resource:
        message += f" {resource}"
    
    if success:
        logger.info(message, extra=extra)
    else:
        logger.warning(f"Failed: {message}", extra=extra)


def log_performance_metric(metric_name: str, value: float, unit: str = "ms", context: dict = None):
    """
    Log performance metric.
    
    Args:
        metric_name: Name of the metric
        value: Metric value
        unit: Unit of measurement
        context: Additional context
    """
    logger = logging.getLogger('ssbcoach1a.performance')
    
    extra = {
        'metric_name': metric_name,
        'value': value,
        'unit': unit,
        'event_type': 'performance_metric'
    }
    
    if context:
        extra.update(context)
    
    logger.info(f"Metric {metric_name}: {value}{unit}", extra=extra)


# Initialize logging when module is imported
def initialize_logging():
    """Initialize logging based on environment variables."""
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_file = os.getenv('LOG_FILE', 'logs/app.log')
    environment = os.getenv('ENVIRONMENT', 'development')
    
    if environment == 'production' and os.getenv('STRUCTURED_LOGGING', '').lower() == 'true':
        setup_structured_logging()
    else:
        setup_logging(log_level=log_level, log_file=log_file)


# Auto-initialize when imported
initialize_logging()