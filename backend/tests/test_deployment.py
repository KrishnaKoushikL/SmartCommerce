"""Offline production guards. All real SQL uses the guarded test database."""

import secrets

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app import main, readiness
from app.config import Settings, validate_production


def production(**options):
    values = {
        "FRONTEND_ORIGIN": "https://example-demo.vercel.app",
        "DATABASE_URL": "postgresql+psycopg://example.neon.tech/smartcommerce_demo"
        "?sslmode=verify-full&sslrootcert=system",
        "SECRET_KEY": secrets.token_hex(32),
        "REDIS_URL": None,
    }
    return Settings(_env_file=None, **(values | options))


def test_free_profile():
    validate_production(production())
    validate_production(production(REDIS_URL="rediss://example.invalid:6379/0"))


@pytest.mark.parametrize(
    "override",
    [
        {"FRONTEND_ORIGIN": "*"},
        {"FRONTEND_ORIGIN": "http://demo.vercel.app"},
        {"FRONTEND_ORIGIN": "https://demo.vercel.app/path"},
        {"SECRET_KEY": "placeholder"},
        {"REDIS_URL": "redis://example.invalid"},
        {"DATABASE_URL": "postgresql+psycopg://example.neon.tech/smartcommerce_demo"},
        {
            "DATABASE_URL": "postgresql+psycopg://example.neon.tech/neondb?sslmode=verify-full&sslrootcert=system"
        },
        {
            "DATABASE_URL": "postgresql+psycopg://example.neon.tech/smartcommerce_test?sslmode=verify-full&sslrootcert=system"
        },
    ],
)
def test_rejected_configuration(override):
    with pytest.raises(RuntimeError):
        validate_production(production(**override))


def test_origin_boundary():
    origin = production().FRONTEND_ORIGIN
    example = FastAPI()
    example.add_middleware(CORSMiddleware, **main.cors_options("production", origin))
    with TestClient(example) as browser:
        for target in [origin, "http://localhost:5173", "https://other.vercel.app"]:
            response = browser.options(
                "/api/v1/orders",
                headers={
                    "Origin": target,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "authorization,content-type,idempotency-key",
                },
            )
            assert response.status_code == (200 if target == origin else 400)
            assert response.headers.get("access-control-allow-origin") == (
                origin if target == origin else None
            )
            assert "access-control-allow-credentials" not in response.headers


def test_schema_readiness(client, monkeypatch):
    assert client.get("/api/v1/ready").json() == {"status": "ready"}
    monkeypatch.setattr(readiness, "expected_revision", lambda: "pending")
    assert client.get("/api/v1/ready").status_code == 503
    assert client.get("/api/v1/health").status_code == 200


def test_outage_is_redacted(client, monkeypatch):
    def broken():
        raise OperationalError(
            "private statement", {}, RuntimeError("internal database detail")
        )

    monkeypatch.setattr(readiness.engine, "connect", broken)
    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    assert response.json() == {"detail": "Service temporarily unavailable"}
    assert response.headers["cache-control"] == "no-store"


def test_production_refuses_wrong_database(monkeypatch):
    monkeypatch.setattr(readiness, "APP_ENV", "production")
    monkeypatch.setattr(main, "APP_ENV", "production")
    with pytest.raises(RuntimeError, match="migrations pending"):
        with TestClient(main.app):
            pass
