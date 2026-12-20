from fastapi import APIRouter

from .metrics import router as metrics_router
from .orders import router as orders_router
from .probes import router as probes_router
from .stats import router as stats_router

api_router = APIRouter()

api_router.include_router(probes_router)
api_router.include_router(metrics_router)
api_router.include_router(orders_router)
api_router.include_router(stats_router)
