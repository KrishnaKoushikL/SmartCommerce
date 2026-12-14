from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings, APP_ENV
from app.readiness import database_ready
from app.traffic import Traffic

from app.routers import (
    analytics, catalogue,
    auth,
    products,
    inventory,
    orders
)


@asynccontextmanager
async def lifespan(application):
    if APP_ENV == "production" and not await run_in_threadpool(database_ready):
        raise RuntimeError("Production database unavailable or migrations pending")
    yield


app = FastAPI(
    lifespan=lifespan,
    docs_url=None if APP_ENV == "production" else "/docs",
    redoc_url=None if APP_ENV == "production" else "/redoc",
    openapi_url=None if APP_ENV == "production" else "/openapi.json",
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "SmartCommerce Order and "
        "Inventory Management System"
    )
)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Avoid echoing passwords, request bodies, JWTs or validator context.
    details = [{"loc": e["loc"], "type": e["type"], "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse({"detail": details}, status_code=422)


def cors_options(environment, frontend_origin):
    if environment == "production":
        return dict(
            allow_origins=[frontend_origin],
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
            expose_headers=["X-Request-ID", "Retry-After"],
        )
    origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    if environment == "test":
        origins.append("http://127.0.0.1:15173")
    return dict(allow_origins=origins, allow_credentials=True,
                allow_methods=["*"], allow_headers=["*"])


app.add_middleware(Traffic)
app.add_middleware(
    CORSMiddleware,
    **cors_options(APP_ENV, settings.FRONTEND_ORIGIN)
)


app.include_router(catalogue.router)
app.include_router(analytics.router)
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(orders.router)


@app.get("/")
def root():

    return {
        "message": "Welcome to SmartCommerce",
        "version": settings.APP_VERSION
    }


@app.get("/api/v1/health")
def health():

    return {
        "status": "healthy",
        "service": "SmartCommerce API"
    }


@app.get("/api/v1/ready")
def ready():
    if not database_ready():
        raise HTTPException(status_code=503, detail="Service temporarily unavailable")
    return {"status": "ready"}
