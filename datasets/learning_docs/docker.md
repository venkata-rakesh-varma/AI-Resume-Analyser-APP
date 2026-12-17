Title: Docker Containers Practical Guide
Skill: Docker
URL: https://docs.docker.com/get-started/

## Overview
Docker packages applications and their dependencies into lightweight, portable containers so software runs consistently across laptops, CI pipelines, and cloud servers.

## Core Concepts
- Image: Read-only template containing application code, runtime, libraries, and environment configuration.
- Container: A runnable, isolated instance of an image.
- Dockerfile: Declarative build instructions (`FROM`, `WORKDIR`, `COPY`, `RUN`, `EXPOSE`, `CMD`).
- Docker Compose: Multi-container orchestration (`compose.yaml`) for running an app alongside services like PostgreSQL.

## Practical Examples
1. Minimal Python FastAPI Dockerfile:
   `FROM python:3.13-slim` -> `WORKDIR /app` -> `COPY requirements.txt .` -> `RUN pip install --no-cache-dir -r requirements.txt` -> `COPY . .` -> `CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]`.
2. Essential Docker CLI commands:
   - Build an image: `docker build -t resume-api:latest .`
   - Run container with port mapping: `docker run -d -p 8000:8000 --env-file .env resume-api:latest`
   - View logs and running containers: `docker ps` and `docker logs -f <container_id>`
   - Multi-service stack: `docker compose up -d --build` to launch FastAPI + PostgreSQL together with persistent named volumes.
