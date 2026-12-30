# Tools image for agents, which have no network: every dependency is installed at build time.
# Not built nor hosted yet. Build from the repository root: docker build -f .factory/Dockerfile .
FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7

# Debian packages are not pinned: the base image digest fixes the release.
# kics-scan ignore-block
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git libgl1 libglib2.0-0 libxrender1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv==0.14.0

ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_CACHE_DIR=/opt/uv-cache
COPY pyproject.toml uv.lock /opt/deps/
RUN uv sync --locked --project /opt/deps && chmod -R a+rwX /opt/venv /opt/uv-cache

RUN useradd --create-home agent
USER agent
WORKDIR /workspace
HEALTHCHECK NONE
