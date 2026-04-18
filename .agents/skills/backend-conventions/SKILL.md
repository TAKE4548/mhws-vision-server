---
name: backend-conventions
description: "Specialized Backend conventions for FastAPI and Vision Module."
---
# Backend Conventions (FastAPI & Vision)

This document defines specialized technical standards for the backend repository.

## 1. FastAPI Best Practices
- **Dependency Injection**: Use `Depends` for managing DB sessions and shared Vision Service instances.
- **Pydantic v2**: Strictly use Pydantic for all API request/response models. No raw dictionaries for API outputs.
- **Async/Await**: Ensure all VLM/OCR calls are wrapped in non-blocking handlers or offloaded via `BackgroundTasks`.

## 2. Vision Integration
- **Adapter Logic**: Implement the adapter in `src/services/vision_adapter.py`.
- **Resource Locking**: Use an `asyncio.Semaphore` to limit concurrent GPU-heavy inference runs.

## 3. Error Handling
- Use FastAPI standard `HTTPException` for all client-facing errors.
- Ensure 100% logging coverage for failed recognition attempts.
