"""
Structured JSON logging configuration.

This module provides JSON-formatted logging with request ID tracking
for the FastAPI application.
"""
import logging
import sys
import uuid
from contextvars import ContextVar
from typing import Any

from pythonjsonlogger import jsonlogger

from app.config import get_settings


# Context variable to store request ID for each request
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class RequestIdFilter(logging.Filter):
    """Logging filter to add request ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""

    def add_fields(self, log_record: dict[str, Any], record: logging.LogRecord, message_dict: dict[str, Any]) -> None:
        super().add_fields(log_record, record, message_dict)

        # Add request_id from context variable
        log_record["request_id"] = request_id_var.get()

        # Ensure timestamp is in ISO format
        if "timestamp" not in log_record:
            import datetime
            log_record["timestamp"] = datetime.datetime.utcnow().isoformat() + "Z"

        # Ensure level is uppercase
        if "level" in log_record:
            log_record["level"] = log_record["level"].upper()
        else:
            log_record["level"] = record.levelname

        # Ensure message is included
        if "message" not in log_record and record.getMessage():
            log_record["message"] = record.getMessage()


def setup_logging() -> None:
    """
    Configure root logger with JSON formatter.

    Sets up structured JSON logging with:
    - Timestamp in ISO format
    - Log level
    - Logger name
    - Message
    - Request ID (from context variable)
    """
    settings = get_settings()

    # Get log level from settings (default INFO)
    log_level = getattr(logging, settings.logging_level.upper(), logging.INFO)

    # Create JSON formatter
    formatter = CustomJsonFormatter(
        fmt="%(timestamp)s %(level)s %(name)s %(message)s %(request_id)s",
        rename_fields={
            "timestamp": "timestamp",
            "level": "level",
            "name": "logger",
            "message": "message",
            "request_id": "request_id",
        }
    )

    # Create handler with JSON formatter
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(RequestIdFilter())

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Add our handler
    root_logger.addHandler(handler)

    # Log initial configuration
    logger = logging.getLogger(__name__)
    logger.info(
        "Logging configured",
        extra={"logging_level": settings.logging_level}
    )


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


class RequestIdMiddleware:
    """
    FastAPI middleware to generate and track request IDs.

    Generates a unique UUID for each request and stores it in a
    context variable so it can be included in all log messages
    during the request lifecycle.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Generate unique request ID
        request_id = str(uuid.uuid4())

        # Set request ID in context variable
        token = request_id_var.set(request_id)

        # Create a logger for this middleware
        logger = logging.getLogger("app.middleware.request_id")

        # Log request start
        logger.info(
            "Request started",
            extra={
                "method": scope.get("method"),
                "path": scope.get("path"),
                "request_id": request_id,
            }
        )

        # Wrap send to log response
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                logger.info(
                    "Request completed",
                    extra={
                        "status_code": message.get("status"),
                        "request_id": request_id,
                    }
                )
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            # Reset context variable
            request_id_var.reset(token)