-- SQL-запрос с JOIN: история запросов и полученные данные
-- Выгружает все запросы с их ответами (курсы валют)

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
