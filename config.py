"""Конфигурация приложения."""
import os
from dotenv import load_dotenv

load_dotenv()

# API
API_BASE_URL = os.getenv("API_BASE_URL", "https://open.er-api.com/v6/latest")
API_BASE_CURRENCY = os.getenv("API_BASE_CURRENCY", "USD")
API_TIMEOUT = int(os.getenv("API_TIMEOUT", 10))

# Интервал опроса в минутах
POLL_INTERVAL_MINUTES = int(os.getenv("POLL_INTERVAL_MINUTES", 60))

# PostgreSQL
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 5432))
DB_NAME = os.getenv("DB_NAME", "api_data")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

# Логирование
LOG_FILE = os.getenv("LOG_FILE", "logs/errors.log")
