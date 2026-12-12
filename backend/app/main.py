from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

from app.routers import (
    analytics, catalogue,
    auth,
    products,
    inventory,
    orders
)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "SmartCommerce Order and "
        "Inventory Management System"
    )
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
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
