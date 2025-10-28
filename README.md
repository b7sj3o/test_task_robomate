# 📊 Robomate test task

> Система для інгесту та аналізу подій з асинхронною обробкою, моніторингом та аналітикою в реальному часі.

**Стек**: FastAPI + PostgreSQL 16 + SQLAlchemy + Prometheus + Grafana

## 🚀 Швидкий старт

### Вимоги
- Python 3.12+
- Docker & Docker Compose
- 2GB+ вільної ОЗУ

### Встановлення

```bash
# Клонувати репо
git clone https://github.com/b7sj3o/test_task_robomate.git && cd test_task_robomate

# Встановити залежності
poetry install
```




### Env файли

Створити `.env.docker`:
```bash
DEBUG=True
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/your_db_name
BATCH_SIZE=1000
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Створити `.env.database`:
```bash
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=your_db_name
```

## Запуск
```bash
docker compose up
```


### 🎮 Проект готовий!
```
API:     http://localhost:8000
Docs:    http://localhost:8000/docs
Prometheus: http://localhost:9090
Grafana:    http://localhost:3000 (admin/admin)
```

---

## 🧪 Тестування

### 1. Unit тести (Запустити всі тести)

```bash
pytest -v --asyncio-mode=auto
```

### 2. Бенчмарк (Запустити повний бенчмарк, 100К подій)

```bash
python scripts/benchmark.py
```

**Що тестується:**
- Генерація 100K подій
- Прямий запис у БД (baseline)
- Запис через API (HTTP)
- Запити DAU (3x)
- Запити Top Events (3x)

### 3. Manual тестування

Зайдіть на [http://localhost:8000/docs](http://localhost:8000/docs) і можете тестувати API прямо з браузера! Там доступний Swagger UI для зручної перевірки всіх доступних endpoint'ів.


## ⚙️ Performance Benchmark

### 🧪 Benchmark Methodology
Мета — оцінити продуктивність під час масового інгесту подій та виконання аналітичних запитів.

**Сценарій тесту:**
1. Згенеровано **100 000 подій** (user_id, event_type, occurred_at, properties).
2. Події вставлялися у базу двома способами:
   - **Прямий запис у БД** (через SQLAlchemy / asyncpg)
   - **Через API** (`POST /api/events`, батчами по 1000)
3. Після інгесту виконувалися два типи запитів:
   - **`GET /api/stats/dau`** — підрахунок Daily Active Users.
   - **`GET /api/stats/top-events`** — топ подій за типом.
4. Моніторинг проводився через **Prometheus + Grafana**.

**Тестове середовище:**
- CPU: 6 cores (11th Gen Intel i5-11400H)
- RAM: 8 GB
- PostgreSQL 16 (в Docker)
- FastAPI + SQLAlchemy (Async + AsyncPG)
- Моніторинг: Prometheus + Grafana

---

### 📈 Results

| Metric | Value | Unit |
|--------|--------|------|
| Event Generation | 0.71 | seconds |
| Direct DB Ingestion | 45.57 | seconds |
| → Throughput | 2,194 | events/sec |
| API Ingestion | 30.77 | seconds |
| → Throughput | 3,250 | events/sec |
| → API Overhead | -32.5% | vs direct DB |
| DAU Query (avg) | 590.9 | ms |
| Top Events Query (avg) | 557.7 | ms |

---

### 🔍 Bottlenecks & Optimizations

#### Query performance (DAU & Top Events)
- Можна проіндексувати occured_at та user_id для збільшення продуктивності

<br />

## 🎯 Висновки

- ✓ Використання asyncpg дає значний приріст у продуктивності при високих навантаженнях.
- ✓ PostgreSQL цілком достатній для «event ingestion» системи, якщо дані шардовані або агреговані згодом.
- ✓ Індексація на `occurred_at`, `user_id`, `event_id` суттєво прискорює запити

