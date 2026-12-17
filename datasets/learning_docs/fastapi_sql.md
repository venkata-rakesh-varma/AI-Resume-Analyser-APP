Title: FastAPI, PostgreSQL & SQL Backend Guide
Skill: FastAPI
URL: https://fastapi.tiangolo.com/tutorial/

## Overview
FastAPI is a modern, high-performance Python web framework built on Starlette and Pydantic for type-safe APIs, automatic OpenAPI/Swagger docs, and dependency injection.

## Key Learning Topics
- Path and query parameters, Pydantic request/response models, and HTTP status codes.
- Dependency injection (`Depends`) for database sessions (`SessionLocal`) and authentication guards (`get_current_user`).
- SQLAlchemy ORM models, relationships, Alembic schema migrations, and PostgreSQL indexing.
- SQL fundamentals: joins, aggregations, transactions, and preventing SQL injection via parameterized queries.

## Best Practices
Keep route handlers thin, place business logic in service modules, validate uploads and inputs strictly, and separate environment configuration from application code.
