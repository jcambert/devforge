ARG UV_VERSION=0.13.12
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uvbin
FROM mcr.microsoft.com/devcontainers/python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
COPY --from=uvbin /uv /uvx /usr/local/bin/
ENV UV_SYSTEM_CERTS=true
