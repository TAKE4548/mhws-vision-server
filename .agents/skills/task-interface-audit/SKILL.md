---
name: task-interface-audit
description: "Architectural audit for BE/FE boundary consistency."
---
# Task: Interface Audit (Architect)

This task ensures the boundary between decoupled repositories remains consistent.

## 1. Audit Requirements
- **Contract Drift**: Compare `openapi.yaml` definitions. Use `python <USER_HOME>\.gemini\antigravity\scripts\openapi_parser.py <path> list-endpoints` for high-level sync.
- **Model Validation**: Verify that Backend's Pydantic schemas exactly match the specifications extracted via `openapi_parser.py get-schema`.
- **Endpoint Reachability**: Ensure URLs and HTTP methods in the implementation match the contract definitions.

## 2. Token Optimization (Surgical Audit)
- **[MUST]**: NEVER read the entire `openapi.yaml` for auditing. Use targeted extraction via `openapi_parser.py`.
- **Impact Tracking**: Use `doc_mapper.py` to identify which design documents are affected by contract changes.

## 3. Evidence
- Report any "Contract Drift" as a High-priority PBI in the sharded backlog (`pbi_manager.py create`).
