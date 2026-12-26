import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import logs, incidents, runbooks
from app.demo_access import DemoAccessMiddleware
from app.rate_limit import InvestigationRateLimitMiddleware


app = FastAPI(
    title="IncidentPilot API",
    description="Backend for AI-powered incident investigation",
    version="1.0.0"
)

# Check the shared demo code before consuming an application's rate-limit budget.
app.add_middleware(
    InvestigationRateLimitMiddleware,
    investigation_limit=5,
    runbook_search_limit=10,
    window_seconds=60,
)

# Local development remains open without DEMO_ACCESS_KEY.
# Render fails closed until a server-side key is configured.
app.add_middleware(DemoAccessMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in (
            os.getenv("CORS_ALLOWED_ORIGINS")
            or "http://localhost:5173,http://127.0.0.1:5173,"
               "http://localhost:4173,http://127.0.0.1:4173"
        ).split(",")
        if origin.strip()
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


@app.get("/auth/status")
def auth_status():
    """Tell the frontend whether this deployment requires a shared demo code."""
    required = (
        bool(os.getenv("DEMO_ACCESS_KEY", "").strip())
        or os.getenv("RENDER", "").lower() == "true"
    )
    return {"required": required}


@app.get("/auth/verify")
def verify_demo_access():
    """This route succeeds only after the access middleware accepts the bearer code."""
    return {"valid": True}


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
