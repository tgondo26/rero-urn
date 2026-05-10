# =============================================================================
# RERO-ILS Configuration Overrides
# URN:NBN:ID Integration + Custom Settings
# =============================================================================

import os

# --- Database ---
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "INVENIO_SQLALCHEMY_DATABASE_URI",
    "postgresql+psycopg2://rero:rero_secret@db/rero_ils"
)

# --- Elasticsearch ---
ELASTICSEARCH_HOST = os.environ.get("INVENIO_ELASTICSEARCH_HOST", "elasticsearch")
SEARCH_ELASTIC_HOSTS = [{"host": ELASTICSEARCH_HOST, "port": 9200}]

# --- Redis Cache ---
CACHE_TYPE = "redis"
CACHE_REDIS_URL = os.environ.get("INVENIO_CACHE_REDIS_URL", "redis://redis:6379/0")

# --- Celery ---
CELERY_BROKER_URL = os.environ.get(
    "INVENIO_CELERY_BROKER_URL",
    "amqp://rero:rero_secret@rabbitmq//"
)
CELERY_RESULT_BACKEND = os.environ.get("INVENIO_CACHE_REDIS_URL", "redis://redis:6379/1")

# --- MEF Integration ---
RERO_MEF_HOST = os.environ.get("INVENIO_MEF_HOST", "http://rero-mef:5000")

# --- URN:NBN:ID Integration ---
URN_MINTING_SERVICE_URL = os.environ.get("INVENIO_URN_MINTING_URL", "http://urn-minting:8080")
URN_MINTING_API_KEY = os.environ.get("URN_API_KEY", "")
URN_AUTO_MINT = True  # Otomatis mint URN saat dokumen dipublikasi

# --- Secret Key ---
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")

# --- Language / Locale ---
BABEL_DEFAULT_LANGUAGE = "id"
BABEL_DEFAULT_TIMEZONE = "Asia/Jakarta"

# --- Library Specific ---
RERO_LIBRARY_NAME = os.environ.get("LIBRARY_NAME", "Perpustakaan Nasional RI")
RERO_COUNTRY_CODE = "ID"
