# Project AntiGravity: Talisman Vision - BACKEND

## Core Values
1. **SSoT (API Contract)**: All API data structures MUST strictly follow `docs/system/API_CONTRACT.md`.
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
