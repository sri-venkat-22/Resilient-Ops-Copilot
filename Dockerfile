FROM node:22-alpine AS console
WORKDIR /console
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.8 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN UV_NO_CACHE=1 uv sync --frozen --no-dev --no-install-project
COPY src src
COPY --from=console /console/dist/ src/copilot/web/console/
COPY migrations migrations
COPY data data
COPY evaluation/*.py evaluation/
RUN UV_NO_CACHE=1 uv sync --frozen --no-dev --no-editable && useradd --create-home --uid 10001 copilot && mkdir /state && chown copilot /state
USER copilot
ENV PATH="/app/.venv/bin:${PATH}" APP_DB_PATH=/state/app.db
ENTRYPOINT ["copilot"]
