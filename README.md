# Интеграция с внешним API (курсы валют)

Сервис периодически запрашивает курсы валют с публичного API (exchangerate-api.com), обрабатывает данные и сохраняет их в PostgreSQL.

---

## Для сдачи задания

**Пример .env** — файл [`.env.example`](.env.example), содержимое:

```env
# API курсов валют (Open Access - без API ключа)
API_BASE_URL=https://open.er-api.com/v6/latest
API_BASE_CURRENCY=USD
API_TIMEOUT=10

# Интервал опроса в минутах
POLL_INTERVAL_MINUTES=60

# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=api_data
DB_USER=postgres
DB_PASSWORD=postgres

# Файл для логов ошибок
LOG_FILE=logs/errors.log
```

**SQL-запрос с JOIN** — выгрузка истории запросов и полученных данных (файл [`sql_queries.sql`](sql_queries.sql)):

```sql
SELECT
    r.id AS request_id,
    r.created_at AS request_time,
    r.api_url,
    r.base_currency,
    r.status AS request_status,
    r.error_message,
    resp.currency_code,
    resp.rate,
    resp.created_at AS response_time
FROM requests r
LEFT JOIN responses resp ON r.id = resp.request_id
ORDER BY r.created_at DESC, resp.currency_code;
```

---

## Возможности

- Запрос курсов валют каждые N минут
- Сохранение в PostgreSQL: таблицы `requests` и `responses` с внешним ключом
- Логирование ошибок подключения и таймаутов в файл `logs/errors.log`
- Развёртывание через Docker Compose

## Требования

- Docker и Docker Compose
- Или: Python 3.10+, PostgreSQL 12+

## Развёртывание через Docker Compose

### 1. Клонирование и настройка

```bash
git clone <URL_РЕПОЗИТОРИЯ> api-integration
cd api-integration
```

### 2. Создание .env

Скопируйте пример и при необходимости измените значения:

```bash
cp .env.example .env
```

### 3. Запуск

```bash
docker-compose up -d
```

Сервис поднимется: PostgreSQL на порту 5432, фетчер будет опрашивать API каждые 60 минут (значение по умолчанию).

### 4. Остановка

```bash
docker-compose down
```

Чтобы удалить данные БД:

```bash
docker-compose down -v
```

## Локальный запуск (без Docker)

### 1. Установка зависимостей

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Запуск PostgreSQL

Используйте Docker для БД:

```bash
docker run -d --name postgres-api -e POSTGRES_DB=api_data -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16-alpine
```

Или локально установленный PostgreSQL.

### 3. Настройка .env

```bash
cp .env.example .env
# Отредактируйте .env при необходимости
```

### 4. Запуск

Один раз:

```bash
python fetcher.py --once
```

Постоянно (каждые N минут):

```bash
python fetcher.py
```

Пример `.env` и SQL-запрос с JOIN — см. раздел «Для сдачи задания» выше. Файлы: `.env.example`, `sql_queries.sql`.

## Развёртывание на VPS (Timeweb)

1. Установите Docker и Docker Compose на сервер.
2. Загрузите проект на сервер (git clone или scp).
3. Создайте `.env` и при необходимости измените `DB_HOST`, `DB_PORT` и т.п.
4. Выполните: `docker-compose up -d`.
5. Логи ошибок будут в `./logs/errors.log`.

Если PostgreSQL уже развёрнут отдельно, отредактируйте `.env` и `docker-compose.yml`: задайте `DB_HOST`, `DB_PORT` и отключите сервис `postgres` в compose.

## Структура проекта

```
.
├── config.py          # Конфигурация
├── db.py              # Работа с PostgreSQL
├── fetcher.py         # Основной скрипт (запрос API, цикл)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── sql_queries.sql    # SQL-запрос с JOIN
├── logs/
│   └── errors.log     # Логи ошибок (создаётся при работе)
└── README.md
```

## Схема БД

- **requests**: id, created_at, api_url, base_currency, status, error_message
- **responses**: id, request_id (FK → requests), currency_code, rate, created_at

## Используемый API

[Exchange Rate API](https://www.exchangerate-api.com/) — Open Access endpoint без API-ключа. Данные обновляются раз в сутки; для более частых запросов нужна регистрация.
