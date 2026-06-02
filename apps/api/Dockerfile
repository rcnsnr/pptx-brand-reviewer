FROM ghcr.io/astral-sh/uv:0.9.13 AS uv

FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    BRAND_REVIEWER_API_WORKDIR_ROOT=/tmp/pptx-brand-reviewer

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        fonts-dejavu-core \
        fonts-liberation \
        fonts-noto-core \
        libreoffice-impress \
        poppler-utils \
        tini \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /uvx /usr/local/bin/

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY src ./src

RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p "${BRAND_REVIEWER_API_WORKDIR_ROOT}" \
    && chown -R appuser:appuser /app "${BRAND_REVIEWER_API_WORKDIR_ROOT}"

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health', timeout=3).close()"]

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/app/.venv/bin/python", "-m", "brand_reviewer_api.server"]
