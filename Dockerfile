# ── base : ce qui est commun ──
FROM python:3.15-slim AS base
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && pip uninstall -y pip
COPY --from=ghcr.io/astral-sh/uv:0.12.17 /uv /uvx /bin/
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN useradd --create-home app
COPY pyproject.toml uv.lock ./

# ── ingest : la collecte (dépendances principales seulement) ──
FROM base AS ingest
RUN uv sync --locked --no-dev --no-default-groups --no-install-project
COPY README.md ./
COPY src ./src
RUN uv sync --locked --no-dev --no-default-groups
USER app
ENV PATH="/app/.venv/bin:$PATH"
CMD ["irail-ingestion"]

# ── weather : la météo (même code que la collecte, image et commande à part) ──
FROM ingest AS weather
CMD ["irail-weather"]

# ── transform : la transformation (+ le groupe transform) ──
FROM base AS transform
RUN uv sync --locked --no-dev --no-default-groups --group transform --no-install-project
COPY README.md ./
COPY src ./src
RUN uv sync --locked --no-dev --no-default-groups --group transform
USER app
ENV PATH="/app/.venv/bin:$PATH"
CMD ["irail-transform"]
