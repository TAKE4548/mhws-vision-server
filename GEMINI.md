# Project AntiGravity: Talisman Vision - BACKEND

## Core Values
1. **SSoT (API Contract)**: All API data structures MUST strictly follow `docs/system/openapi.yaml`.
2. **Layered Isolation**: Do not mix routing logic with CV/Vision logic. Use Service layer.
3. **Async Integrity**: Image processing MUST be asynchronous. Never block the main API thread.

## Project Metadata
- **Purpose**: Backend API and Vision inference engine for MHW Talisman Vision.
- **Technology Stack**: Python (3.12+), FastAPI, Pydantic, PaddleOCR.
- **Operational Rule**: When using global scripts, use `<USER_HOME>\.gemini\antigravity\scripts\`.
- **Constraint**: Do NOT modify original `src/vision/` files. Use adapters.

## Special Skills
- **backend-conventions**: Mandatory for all backend engineering tasks.
- **task-interface-audit**: Mandatory for architectural reviews.

## AIDLC Guardrails (Operational)
1. **Context Isolation**: This is a backend-only repository. Ensure non-backend code (frontend logic) is never mixed or edited here. OpenAPI specification (`docs/system/openapi.yaml`) is the SSoT for cross-repo communication.
2. **Auto-Audit**: At the end of every turn, the agent MUST self-verify that the implemented code does not violate any [Forbidden/MUST] constraints defined in this constitution or specific skill files.
3. **Async Responsibility**: Heavy vision processing MUST NOT block the main event loop. Failure to use async/await or BackgroundTasks for OCR is a critical violation.
4. **Token Optimization & Sharding**:
    - **[MUST] Sharded Backlog**: Use `docs/backlog/pbi/` and `docs/backlog/task/` for requirement management. Prohibited from using monolithic backlog files.
    - **[MUST] Surgical API Extraction**: When referencing `openapi.yaml`, MUST use `openapi_parser.py` to extract only relevant endpoints. Reading the entire YAML file repeatedly is prohibited.
    - **[MUST] Script-First Discovery**: Prioritize using `code_analyzer.py` and `doc_mapper.py` for impact analysis.
