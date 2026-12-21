FROM python:3.10-slim

LABEL org.opencontainers.image.source="https://github.com/geo2france/odema-agent"
LABEL org.opencontainers.image.description="Agent Odema"
LABEL org.opencontainers.image.licenses="MIT"

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .
RUN uv sync --frozen

CMD ["uv", "run", "python", "-m", "app"]