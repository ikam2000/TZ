"""Работа с базой данных PostgreSQL."""
import json
import logging
import sys
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

import config

# Настройка логгера для ошибок БД
error_logger = logging.getLogger("db_errors")
error_logger.setLevel(logging.ERROR)


def setup_error_logger():
    """Настройка логгера ошибок в отдельный файл."""
    log_path = Path(config.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    error_logger.addHandler(handler)
    error_logger.propagate = False


@contextmanager
def get_connection():
    """Контекстный менеджер для подключения к БД."""
    conn = None
    try:
        conn = psycopg2.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            dbname=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            connect_timeout=10,
        )
        yield conn
        conn.commit()
    except psycopg2.OperationalError as e:
        if conn:
            conn.rollback()
        error_logger.error("Ошибка подключения к PostgreSQL: %s", str(e), exc_info=True)
        raise
    except Exception as e:
        if conn:
            conn.rollback()
        error_logger.error("Ошибка при работе с БД: %s", str(e), exc_info=True)
        raise
    finally:
        if conn:
            conn.close()


def init_db():
    """Создание таблиц requests и responses."""
    setup_error_logger()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS requests (
                    id SERIAL PRIMARY KEY,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    api_url VARCHAR(500) NOT NULL,
                    base_currency VARCHAR(10) NOT NULL,
                    status VARCHAR(20) NOT NULL,
                    error_message TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS responses (
                    id SERIAL PRIMARY KEY,
                    request_id INTEGER NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
                    currency_code VARCHAR(10) NOT NULL,
                    rate DECIMAL(18, 8) NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(request_id, currency_code)
                )
            """)
            conn.commit()


def save_request_and_response(api_url: str, base_currency: str, data: dict):
    """Сохраняет запрос и ответ в БД."""
    setup_error_logger()
    with get_connection() as conn:
        with conn.cursor() as cur:
            # Определяем статус и данные
            result = data.get("result", "error")
            status = "success" if result == "success" else "error"
            error_message = data.get("error-type") if status == "error" else None

            # rates или conversion_rates в зависимости от API
            rates = data.get("rates") or data.get("conversion_rates") or {}

            cur.execute("""
                INSERT INTO requests (api_url, base_currency, status, error_message)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (api_url, base_currency, status, error_message))
            request_id = cur.fetchone()[0]

            for currency_code, rate in rates.items():
                try:
                    cur.execute("""
                        INSERT INTO responses (request_id, currency_code, rate)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (request_id, currency_code) DO UPDATE
                        SET rate = EXCLUDED.rate
                    """, (request_id, currency_code, float(rate)))
                except Exception as e:
                    error_logger.error("Ошибка при сохранении курса %s: %s", currency_code, str(e))

            conn.commit()
            return request_id
