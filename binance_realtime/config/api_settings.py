"""
API Server configuration settings.
"""

import os

from dotenv import load_dotenv

load_dotenv()


class APISettings:
    """Configuration settings for the API server."""

    # Server settings
    HOST = os.getenv("API_HOST", "0.0.0.0")
    PORT = int(os.getenv("API_PORT", 8000))

    # Rate limiting settings
    DEFAULT_RATE_LIMIT = os.getenv("DEFAULT_RATE_LIMIT", "20/minute")
    STATS_RATE_LIMIT = os.getenv("STATS_RATE_LIMIT", "5/minute")
    HEALTH_RATE_LIMIT = os.getenv("HEALTH_RATE_LIMIT", "10/minute")

    # Pagination settings
    MAX_PAGE_SIZE = int(os.getenv("MAX_PAGE_SIZE", 1000))
    DEFAULT_PAGE_SIZE = int(os.getenv("DEFAULT_PAGE_SIZE", 100))

    # CORS settings
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

    # Security settings
    API_KEY = os.getenv("API_KEY") or None  # When set, clients must send it as X-API-Key
