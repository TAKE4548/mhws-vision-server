from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MHWs-Vision-Server API",
    description="Backend API for MHWs Talisman Vision Module",
    version="0.1.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Welcome to MHWs-Vision-Server API"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}
