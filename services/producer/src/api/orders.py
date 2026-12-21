import asyncio
import json
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aio_pika import DeliveryMode, Message
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from database import Session
from logger import log_event
from models import Order
from settings import settings

from .metrics import ORDERS_CREATED

router = APIRouter(prefix="/orders", tags=["Заказы"])


class OrderCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    items_count: int = Field(gt=0)


class OrderResponse(OrderCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Literal["NEW", "PROCESSING", "DONE"]
    created_at: datetime
    processed_at: datetime | None


@router.get("", summary="Получить список заказов")
async def get_orders() -> list[OrderResponse]:
    async with Session() as session:
        orders = await session.scalars(select(Order).order_by(Order.id))
        return [OrderResponse.model_validate(order) for order in orders]


@router.get("/{id}", summary="Получить заказ")
async def get_order(id: int) -> OrderResponse:
    async with Session() as session:
        order = await session.get(Order, id)
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Заказ не найден"
            )
        return OrderResponse.model_validate(order)


@router.post("", status_code=status.HTTP_201_CREATED, summary="Создать заказ")
async def create_order(order: OrderCreate, request: Request) -> OrderResponse:
    async with Session.begin() as session:
        record = Order(amount=order.amount, items_count=order.items_count)
        session.add(record)
        await session.flush()
        response = OrderResponse.model_validate(record)

    identifiers = {"order_id": response.id, "request_id": request.state.request_id}
    log_event(
        "order_created", **identifiers, amount=float(order.amount), items_count=order.items_count
    )
    message = Message(
        body=json.dumps(identifiers).encode(),
        content_type="application/json",
        delivery_mode=DeliveryMode.PERSISTENT,
    )
    async with asyncio.timeout(5):
        await request.state.orders_exchange.publish(
            message, routing_key=settings.app.ORDERS_QUEUE, mandatory=True
        )

    log_event("message_sent", **identifiers, queue=settings.app.ORDERS_QUEUE)
    ORDERS_CREATED.inc()
    return response
