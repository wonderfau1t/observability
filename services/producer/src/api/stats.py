from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from database import Session
from models import Order

router = APIRouter()


class OrderStats(BaseModel):
    orders_new: int
    orders_processing: int
    orders_done: int
    last_processed_at: datetime | None


@router.get("/internal/stats", summary="Получить статистику заказов")
async def get_order_stats() -> OrderStats:
    statement = select(
        func.count().filter(Order.status == "NEW").label("orders_new"),
        func.count().filter(Order.status == "PROCESSING").label("orders_processing"),
        func.count().filter(Order.status == "DONE").label("orders_done"),
        func.max(Order.processed_at)
        .filter(Order.status == "DONE")
        .label("last_processed_at"),
    ).select_from(Order)

    async with Session() as session:
        result = await session.execute(statement)
        return OrderStats.model_validate(result.mappings().one())
