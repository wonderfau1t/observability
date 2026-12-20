from time import perf_counter

from fastapi import APIRouter, FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

router = APIRouter()

HTTP_REQUESTS = Counter(
    "http_requests_total", "Количество HTTP-запросов", ("method", "route", "status")
)
HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds", "Длительность HTTP-запросов в секундах", ("method", "route")
)
ORDERS_CREATED = Counter("shop_orders_created_total", "Количество созданных заказов")


def install_http_metrics(app: FastAPI) -> None:
    @app.middleware("http")
    async def record_http_metrics(request: Request, call_next):
        started = perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", None) or "__unmatched__"
            HTTP_REQUESTS.labels(request.method, route, status_code).inc()
            HTTP_REQUEST_DURATION.labels(request.method, route).observe(
                perf_counter() - started
            )


@router.get("/metrics", summary="Получить метрики API")
async def metrics() -> Response:
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
