"""Prometheus /metrics (token-gated) and tenant-scoped admin operations summary."""

import hmac

from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from app import repo
from app.api.deps import current_user, ok, services
from app.cost import month_start, tokens_this_month
from app.evaluation import percentile
from app.security import require_role


def metrics(request: Request) -> Response:
    """Serve Prometheus metrics only when METRICS_TOKEN is set and presented as Bearer."""
    app = services(request)
    token = app.settings.metrics_token
    auth = request.headers.get("authorization", "")
    if not token or not hmac.compare_digest(auth, f"Bearer {token}"):
        return Response(status_code=404)
    return Response(app.metrics.render(), media_type="text/plain; version=0.0.4")


async def summary(request: Request) -> JSONResponse:
    """Return 24-hour operational health, budget, feedback, and audit status for one tenant."""
    user = await current_user(request)
    require_role(user, "admin")
    app = services(request)
    now = app.clock()
    since_24h = now - 86_400
    since_month = month_start(now)
    with app.db.session() as conn:
        status_rows = conn.execute(
            "SELECT status, COUNT(*) AS n FROM interactions "
            "WHERE tenant_id = ? AND created_at >= ? AND status != 'agent' GROUP BY status",
            (user.tenant_id, since_24h),
        ).fetchall()
        latencies = [
            float(row["latency_ms"])
            for row in conn.execute(
                "SELECT latency_ms FROM interactions "
                "WHERE tenant_id = ? AND created_at >= ? AND status != 'agent'",
                (user.tenant_id, since_24h),
            )
        ]
        tokens_month = tokens_this_month(conn, user.tenant_id, now)
        cost_month = float(
            conn.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) AS total FROM interactions "
                "WHERE tenant_id = ? AND created_at >= ?",
                (user.tenant_id, since_month),
            ).fetchone()["total"]
        )
        fb_rows = conn.execute(
            "SELECT f.rating, COUNT(*) AS n FROM feedback f "
            "JOIN interactions i ON i.id = f.interaction_id "
            "WHERE i.tenant_id = ? GROUP BY f.rating",
            (user.tenant_id,),
        ).fetchall()
        job_rows = conn.execute(
            "SELECT status, COUNT(*) AS n FROM jobs WHERE tenant_id = ? GROUP BY status",
            (user.tenant_id,),
        ).fetchall()
        intact = repo.verify_audit_chain(conn)

    fb_map = {int(row["rating"]): int(row["n"]) for row in fb_rows}
    breaker = getattr(app.model, "breaker", None)
    return ok(
        {
            "answers_24h": {row["status"]: int(row["n"]) for row in status_rows},
            "p95_latency_ms_24h": round(percentile(latencies, 95), 1),
            "tokens_month": tokens_month,
            "token_budget": app.settings.monthly_token_budget,
            "cost_usd_month": round(cost_month, 6),
            "feedback": {"up": fb_map.get(1, 0), "down": fb_map.get(-1, 0)},
            "jobs": {row["status"]: int(row["n"]) for row in job_rows},
            "model": app.model.name,
            "circuit": breaker.state if breaker is not None else "not used",
            "audit_chain_intact": intact,
        }
    )


routes = [
    Route("/metrics", metrics),
    Route("/api/admin/ops", summary),
]
