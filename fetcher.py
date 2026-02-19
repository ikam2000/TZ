"""Запрос данных с внешнего API курсов валют."""
import logging
import sys
from pathlib import Path

import requests

import config
from db import init_db, save_request_and_response, setup_error_logger

# Логгер для ошибок
error_logger = logging.getLogger("api_errors")
error_logger.setLevel(logging.ERROR)


def setup_error_logging():
    """Настройка логгера ошибок API в отдельный файл."""
    setup_error_logger()
    log_path = Path(config.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    error_logger.addHandler(handler)
    error_logger.propagate = False


def fetch_exchange_rates():
    """Запрашивает курсы валют с API и сохраняет в БД."""
    setup_error_logging()
    api_url = f"{config.API_BASE_URL}/{config.API_BASE_CURRENCY}"

    try:
        response = requests.get(api_url, timeout=config.API_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        request_id = save_request_and_response(
            api_url=api_url,
            base_currency=config.API_BASE_CURRENCY,
            data=data,
        )
        print(f"Данные сохранены, request_id={request_id}")
        return request_id

    except requests.exceptions.Timeout as e:
        error_logger.error("Таймаут при запросе к API %s: %s", api_url, str(e), exc_info=True)
        raise
    except requests.exceptions.ConnectionError as e:
        error_logger.error("Ошибка подключения к API %s: %s", api_url, str(e), exc_info=True)
        raise
    except requests.exceptions.RequestException as e:
        error_logger.error("Ошибка HTTP-запроса к API: %s", str(e), exc_info=True)
        raise
    except Exception as e:
        error_logger.error("Неожиданная ошибка при запросе: %s", str(e), exc_info=True)
        raise


def run_loop():
    """Основной цикл: запрашивает API каждые N минут."""
    import time

    init_db()
    interval_seconds = config.POLL_INTERVAL_MINUTES * 60

    print(f"Сервис запущен. Интервал опроса: {config.POLL_INTERVAL_MINUTES} мин.")
    print(f"API: {config.API_BASE_URL}, базовая валюта: {config.API_BASE_CURRENCY}")
    print("Нажмите Ctrl+C для остановки.")

    while True:
        try:
            fetch_exchange_rates()
        except Exception as e:
            print(f"Ошибка: {e}. См. {config.LOG_FILE}")

        try:
            time.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("\nОстановка сервиса.")
            break


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        init_db()
        fetch_exchange_rates()
    else:
        run_loop()
