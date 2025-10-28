FROM python:3.12 as builder

RUN pip install poetry==2.1.3

WORKDIR /app

COPY pyproject.toml poetry.lock .env.docker .env.database ./

RUN poetry install --without dev --no-root

COPY . .

ENTRYPOINT ["poetry", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]