from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import logs, incidents, runbooks


app = FastAPI(
    title="IncidentPilot API",
    description="Backend for AI-powered incident investigation",
    version="1.0.0"
)

# Allow the local Vite development/preview server to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    logs.router,
    prefix="/logs",
    tags=["Logs"]
)

app.include_router(
    incidents.router,
    prefix="/incidents",
    tags=["Incidents"]
)

app.include_router(
    runbooks.router,
    prefix="/runbooks",
    tags=["Runbooks"]
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "IncidentPilot backend is running"
    }


@app.get("/logs/{log_id}")
def get_log(log_id: int):
    return {
        "log_id": log_id,
        "message": "Log record requested"
    }


@app.get("/logs")
def filter_logs(level: str = "ERROR"):
    return {
        "filter": level,
        "message": "Logs filtered successfully"
    }
