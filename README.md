# Software Design and Construction Project

Проект демонстрирует работу микросервисной системы с GraphQL, балансировкой нагрузки через Nginx, мониторингом через Prometheus и визуализацией метрик в Grafana.

## Структура проекта

```text
.
├── docker-compose.yml        # запуск всех сервисов
├── nginx.conf                # настройка балансировки Nginx
├── prometheus.yml            # настройка сбора метрик Prometheus
├── graphql-service/          # GraphQL-сервис
│   ├── main.py
│   └── Dockerfile
├── user-service/             # сервис пользователей
│   ├── main.py
│   └── Dockerfile
├── object-service/           # сервис объектов
│   ├── main.py
│   └── Dockerfile
```

## Основные сервисы

| Сервис | Назначение | Адрес |
|---|---|---|
| Nginx | балансировщик нагрузки | `http://localhost:8082` |
| Prometheus | сбор метрик | `http://localhost:9090` |
| Grafana | визуализация метрик | `http://localhost:3000` |
| cAdvisor | метрики контейнеров | `http://localhost:8081` |

GraphQL-сервис запущен в трёх экземплярах:

```text
graphql-1
graphql-2
graphql-3
```

Nginx распределяет входящие запросы между этими backend-инстансами.

## Запуск проекта

Из корня проекта выполнить:

```bash
docker compose up -d --build
```

Проверить состояние контейнеров:

```bash
docker compose ps
```

Остановить проект:

```bash
docker compose down
```

Полностью остановить проект с удалением volume-ов Prometheus и Grafana:

```bash
docker compose down -v
```

> Важно: команда `docker compose down -v` удалит сохранённые данные Prometheus и dashboard-ы Grafana.

## Проверка доступности

Проверка Nginx и GraphQL:

```bash
curl http://localhost:8082/health
```

Ожидаемый ответ:

```json
{"status":"healthy"}
```

## Проверка GraphQL

Отправить GraphQL-запрос:

```bash
curl -X POST http://localhost:8082/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ hello }"}'
```

Пример ответа:

```json
{
  "data": {
    "hello": "GraphQL работает! backend1",
    "backend_id": "1"
  }
}
```

Поле `backend_id` показывает, какой экземпляр GraphQL-сервиса обработал запрос.

## Endpoint-ы балансировки

| Endpoint | Алгоритм |
|---|---|
| `/rr` | Round Robin |
| `/weighted` | Weighted Round Robin |
| `/least` | Least Connections |
| `/ip_hash` | IP Hash |

## Проверка Round Robin

```bash
for i in {1..100}; do
  curl -s -X POST http://localhost:8082/rr \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

Ожидаемый результат:

```text
33 "backend_id":"1"
34 "backend_id":"2"
33 "backend_id":"3"
```

Round Robin распределяет запросы равномерно между backend-инстансами.

## Проверка Weighted Round Robin

```bash
for i in {1..80}; do
  curl -s -X POST http://localhost:8082/weighted \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

Ожидаемый результат при весах `1:5:2`:

```text
10 "backend_id":"1"
50 "backend_id":"2"
20 "backend_id":"3"
```

Weighted Round Robin распределяет запросы пропорционально заданным весам.

## Проверка Least Connections

```bash
for i in {1..100}; do
  curl -s -X POST http://localhost:8082/least \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

Ожидаемый результат:

```text
34 "backend_id":"1"
33 "backend_id":"2"
33 "backend_id":"3"
```

При коротких однотипных запросах Least Connections часто даёт распределение, близкое к Round Robin.

## Проверка IP Hash

```bash
for i in {1..30}; do
  curl -s -X POST http://localhost:8082/ip_hash \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

Ожидаемый результат:

```text
30 "backend_id":"1"
```

Номер backend-а может быть другим. Главное, что все запросы с одного клиента попадают в один backend.

## Проверка Prometheus

Открыть в браузере:

```text
http://localhost:9090
```

Проверить targets:

```text
http://localhost:9090/targets
```

Все основные сервисы должны быть в состоянии `UP`.

Основные PromQL-запросы:

```promql
up
```

```promql
graphql_requests_total
```

```promql
sum by (backend) (last_over_time(graphql_requests_total[5m]))
```

```promql
sum by (backend) (rate(graphql_requests_total[1m]))
```

## Проверка Grafana

Открыть:

```text
http://localhost:3000
```

Логин и пароль:

```text
admin / admin
```

Источник данных Prometheus:

```text
http://prometheus:9090
```

Рекомендуемые панели:

| Панель | PromQL-запрос | Тип |
|---|---|---|
| Распределение запросов между GraphQL-инстансами | `sum by (backend) (last_over_time(graphql_requests_total[5m]))` | Bar gauge |
| Интенсивность запросов | `sum by (backend) (rate(graphql_requests_total[1m]))` | Time series |
| Общее количество GraphQL-запросов | `sum(graphql_requests_total)` | Stat |
| Состояние сервисов | `up` | Table |

## Генерация нагрузки для Grafana

Разовая нагрузка:

```bash
for i in {1..100}; do
  curl -s -X POST http://localhost:8082/rr \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}' > /dev/null
done
```

Постоянная нагрузка:

```bash
while true; do
  curl -s -X POST http://localhost:8082/rr \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}' > /dev/null
  sleep 0.2
done
```

Остановить нагрузку:

```text
Ctrl + C
```

## Краткий сценарий демонстрации

1. Запустить проект:

```bash
docker compose up -d --build
```

2. Проверить контейнеры:

```bash
docker compose ps
```

3. Проверить healthcheck:

```bash
curl http://localhost:8082/health
```

4. Проверить GraphQL:

```bash
curl -X POST http://localhost:8082/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ hello }"}'
```

5. Проверить Round Robin:

```bash
for i in {1..100}; do
  curl -s -X POST http://localhost:8082/rr \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

6. Проверить Weighted Round Robin:

```bash
for i in {1..80}; do
  curl -s -X POST http://localhost:8082/weighted \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

7. Проверить Least Connections:

```bash
for i in {1..100}; do
  curl -s -X POST http://localhost:8082/least \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

8. Проверить IP Hash:

```bash
for i in {1..30}; do
  curl -s -X POST http://localhost:8082/ip_hash \
    -H "Content-Type: application/json" \
    -d '{"query":"{ hello }"}'
  echo
done | grep -o '"backend_id":"[^"]*"' | sort | uniq -c
```

9. Открыть Prometheus:

```text
http://localhost:9090/targets
```

10. Открыть Grafana:

```text
http://localhost:3000
```
