---
name: backend-conventions
description: "Specialized Backend conventions for FastAPI and Vision Module."
---
# Backend Conventions (FastAPI & Vision)

This document defines specialized technical standards for the backend repository.

## 1. FastAPI Best Practices
- **Dependency Injection**: Use `Depends` for managing DB sessions and shared Vision Service instances.
- **Pydantic v2**: Strictly use Pydantic for all API request/response models. **[MUST]** NO raw dictionaries (`dict`) allowed for API outputs.
- **Async/Await**: Ensure all VLM/OCR calls are wrapped in non-blocking handlers or offloaded via `BackgroundTasks`.

## 2. Architecural Constraints (Strict Isolation)
- **[MUST] Layered Isolation**: Prohibit biz-logic, CV/Vision logic, or DB queries in `src/routers/`. Routers MUST only handle HTTP concerns and delegate to `src/services/`.
- **SSoT Model Alignment**: Models used in API endpoints MUST be derived from or strictly map to the definitions in `docs/system/openapi.yaml`. Use `openapi_parser.py` to extract definitions with **resolved $refs** to ensure absolute consistency with the contract.
- **[MUST] Separation of Concerns (URL Construction)**: Routers MUST NOT perform string manipulation for resource URLs (e.g., combining `API_BASE_URL`). This logic MUST be encapsulated in the Service layer or Pydantic `ComputedField` using a centralized utility.

## 3. Vision Integration & Performance
- **Adapter Logic**: Implement the adapter in `src/services/vision_adapter.py`.
- **Resource Locking**: Use an `asyncio.Semaphore` to limit concurrent GPU-heavy inference runs.
- **Memory Safety**: Explicitly clear CUDA cache if necessary between batch jobs.

## 4. Error Handling
- Use FastAPI standard `HTTPException` for all client-facing errors.
- Ensure 100% logging coverage for failed recognition attempts.
