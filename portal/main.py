"""
SaaS Portal — main entrypoint.

Provides:
  POST /api/v1/instances        — provision a new Odoo tenant
  GET  /api/v1/instances/{id}   — status of a tenant
  DELETE /api/v1/instances/{id} — tear down a tenant
  GET  /healthz                 — liveness probe
  GET  /readyz                  — readiness probe
"""
from contextlib import asynccontextmanager
import hmac
import logging
import os

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.responses import JSONResponse, Response
from fastapi.security.api_key import APIKeyHeader
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from prometheus_fastapi_instrumentator import Instrumentator

from metrics import refresh_tenant_gauges
from routers import gc, instances

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

_MIN_API_KEY_LENGTH = 16
API_KEY = os.getenv("API_KEY", "")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# ── Odoo webhook config (push notifications portal→Odoo) ──────────────────────
# Set ODOO_WEBHOOK_URL and ODOO_WEBHOOK_KEY in the portal deployment env vars.
# If unset, webhook push is disabled; the 2-min reconciliation cron remains active.
ODOO_WEBHOOK_URL = os.getenv("ODOO_WEBHOOK_URL", "")
ODOO_WEBHOOK_KEY = os.getenv("ODOO_WEBHOOK_KEY", "")


def _is_valid_api_key(value: str) -> bool:
    """Return True when the configured API key is present and strong enough."""
    return bool(value) and value != "changeme" and len(value) >= _MIN_API_KEY_LENGTH


def verify_key(key: str | None = Security(api_key_header)) -> str:
    """Authenticate requests with constant-time comparison; fail closed if misconfigured."""
    expected = API_KEY
    if not _is_valid_api_key(expected):
        raise HTTPException(status_code=503, detail="Service authentication is not configured")
    if not key or not hmac.compare_digest(key, expected):
        raise HTTPException(status_code=403, detail="Forbidden")
    return key


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Refuse startup when API_KEY is missing or weak, then warm tenant gauges."""
    if not _is_valid_api_key(API_KEY):
        raise RuntimeError(
            "API_KEY must be set, must not be 'changeme', and must be at least 16 characters long."
        )
    logger.info("SaaS portal starting …")
    refresh_tenant_gauges()
    yield
    logger.info("SaaS portal shutting down …")


_ENABLE_DOCS = os.getenv("PORTAL_ENABLE_DOCS") == "1"
app = FastAPI(
    title="Odoo SaaS Portal",
    lifespan=lifespan,
    docs_url="/docs" if _ENABLE_DOCS else None,
    redoc_url="/redoc" if _ENABLE_DOCS else None,
    openapi_url="/openapi.json" if _ENABLE_DOCS else None,
)

# ── Prometheus metrics (authenticated — Instrumentator.expose does not accept Depends) ──
Instrumentator(
    should_group_status_codes=True,
    should_ignore_untemplated=True,
    excluded_handlers=["/healthz", "/readyz", "/metrics", "/metrics/tenants"],
).instrument(app)


@app.get("/metrics", include_in_schema=False, dependencies=[Depends(verify_key)])
def metrics():
    """Return Prometheus metrics for authenticated scrapers."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/metrics/tenants", include_in_schema=False, dependencies=[Depends(verify_key)])
def metrics_tenants():
    """Refresh tenant state gauges and return all metrics for authenticated scrapers."""
    refresh_tenant_gauges()
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.include_router(
    instances.router,
    prefix="/api/v1/instances",
    tags=["instances"],
    dependencies=[Depends(verify_key)],
)

app.include_router(
    gc.router,
    prefix="/api/v1/gc",
    tags=["gc"],
    dependencies=[Depends(verify_key)],
)


@app.get("/healthz")
def healthz():
    """Liveness probe — confirms the process is alive. No dependency checks."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Readiness probe — verifies PG and K8s API are reachable without leaking internals."""
    import psycopg2
    from kubernetes import client as k8s_client, config as k8s_config

    checks: dict[str, str] = {}
    failed = False

    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname="postgres",
            user=os.getenv("POSTGRES_ADMIN_USER", "postgres"),
            password=os.getenv("POSTGRES_ADMIN_PASSWORD", ""),
            connect_timeout=2,
        )
        conn.close()
        checks["postgres"] = "ok"
    except Exception as exc:
        logger.warning("readyz: postgres check failed: %s", exc)
        checks["postgres"] = "error"
        failed = True

    try:
        try:
            k8s_config.load_incluster_config()
        except k8s_config.ConfigException:
            k8s_config.load_kube_config()
        k8s_client.CoreV1Api().list_namespace(limit=1, timeout_seconds=2)
        checks["kubernetes"] = "ok"
    except Exception as exc:
        logger.warning("readyz: kubernetes check failed: %s", exc)
        checks["kubernetes"] = "error"
        failed = True

    if failed:
        return JSONResponse(
            content={"status": "degraded", "checks": checks},
            status_code=503,
        )
    return {"status": "ok", "checks": checks}
