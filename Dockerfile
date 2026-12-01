FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html ./
COPY frontend/src ./src
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.11.24 AS uv

FROM python:3.12-slim-bookworm AS dependencies
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --python /usr/local/bin/python

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN useradd --system --user-group --no-create-home mantis
COPY --from=dependencies /app/.venv ./.venv
COPY mantis ./mantis
COPY --from=frontend /build/dist ./frontend/dist
USER mantis
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "mantis.api:app", "--host", "0.0.0.0", "--port", "8000"]
