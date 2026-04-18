# Governance (Global Pointer)

This is a pointer to the global AntiGravity constitution.
All actions must comply with the rules defined in the original file:
file:///<USER_HOME>/.gemini/antigravity/governance/GEMINI.md

For repository-specific settings, refer to the [WORKSPACE_INTEGRATION_GUIDE](file:///<USER_HOME>/.gemini/antigravity/governance/WORKSPACE_INTEGRATION_GUIDE.md).

---

## 1. Local Integrity Gates (Backend)

- **[MUST [L-GV-1]] Port Constraint**: The API development server MUST run on `localhost:8000`.
- **[MUST [L-GV-2]] Async Integrity**: All I/O bound or heavy computation tasks (Vision/OCR) MUST use `async/await` or `BackgroundTasks` to prevent blocking the main FastAPI event loop.
- **[MUST [L-GV-3]] SSoT Compliance**: Every API data structure and logic flow MUST align with `docs/system/API_CONTRACT.md`.
