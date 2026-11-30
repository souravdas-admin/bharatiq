FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src

ENV PYTHONPATH=/app/src
EXPOSE 8000

CMD ["sh", "-c", "uv run alembic upgrade head && uv run python -m bharatiq.scripts.seed_mvp && uv run python -m bharatiq.scripts.seed_financials && uv run uvicorn bharatiq.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
