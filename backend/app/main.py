from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.management import router as management_router
from app.api.v1.requirements import router as requirements_router
from app.api.v1.allocations import router as allocations_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.tracking import router as tracking_router
from app.api.v1.insights import router as insights_router
from app.api.v1.client_portal import router as client_portal_router
from app.api.v1.employee import router as employee_router
from app.core.middleware import InMemoryRateLimitMiddleware, SecurityHeadersMiddleware
from app.core.config import get_settings


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(InMemoryRateLimitMiddleware, requests_per_minute=120)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(management_router, prefix=settings.api_v1_prefix)
app.include_router(requirements_router, prefix=settings.api_v1_prefix)
app.include_router(allocations_router, prefix=settings.api_v1_prefix)
app.include_router(tasks_router, prefix=settings.api_v1_prefix)
app.include_router(tracking_router, prefix=settings.api_v1_prefix)
app.include_router(insights_router, prefix=settings.api_v1_prefix)
app.include_router(client_portal_router, prefix=settings.api_v1_prefix)
app.include_router(employee_router, prefix=settings.api_v1_prefix)
