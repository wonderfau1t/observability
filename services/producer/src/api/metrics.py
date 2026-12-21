from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from logger import log_event

router = APIRouter()

HTTP_REQUESTS = Counter(
    "http_requests_total", "Количество HTTP-запросов", ("method", "route", "status")
)
HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds", "Длительность HTTP-запросов в секундах", ("method", "route")
)
ORDERS_CREATED = Counter("shop_orders_created_total", "Количество созданных заказов")


def install_http_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def record_request(request: Request, call_next):
        started = perf_counter()
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        fields = {"request_id": request_id, "method": request.method, "route": request.url.path}
        log_event("request_started", **fields)
        status_code = 500
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            status_code = response.status_code
            return response
        finally:
            duration = perf_counter() - started
            route = getattr(request.scope.get("route"), "path", None) or "__unmatched__"
            HTTP_REQUESTS.labels(request.method, route, status_code).inc()
            HTTP_REQUEST_DURATION.labels(request.method, route).observe(duration)
            log_event(
                "request_finished", **fields, status=status_code,
                duration_ms=round(duration * 1000, 3),
            )


@router.get("/metrics", summary="Получить метрики API")
async def metrics() -> Response:
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
