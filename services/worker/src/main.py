import asyncio
import json
import logging
import os
import signal
from time import perf_counter

import aio_pika
from aio_pika.abc import AbstractIncomingMessage
from prometheus_client import Histogram, start_http_server
from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from models import Order

logger = logging.getLogger(__name__)
ORDER_PROCESSING_DURATION = Histogram(
    "shop_order_processing_duration_seconds",
    "Время от получения сообщения до сохранения статуса DONE",
)


async def process_order(
    order_id: int, delay: float, sessions: async_sessionmaker
) -> bool:
    async with sessions.begin() as session:
        result = await session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status.in_(("NEW", "PROCESSING")))
            .values(status="PROCESSING")
            .returning(Order.id)
        )
        if result.scalar_one_or_none() is None:
            return False

    await asyncio.sleep(delay)

    async with sessions.begin() as session:
        result = await session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == "PROCESSING")
            .values(status="DONE", processed_at=func.now())
            .returning(Order.id)
        )
        return result.scalar_one_or_none() is not None


async def handle_message(
    message: AbstractIncomingMessage, delay: float, sessions: async_sessionmaker
) -> None:
    started = perf_counter()
    async with message.process(requeue=True):
        order_id = json.loads(message.body)["order_id"]
        if await process_order(order_id, delay, sessions):
            ORDER_PROCESSING_DURATION.observe(perf_counter() - started)


async def main() -> None:
    delay_ms = int(os.getenv("PROCESSING_DELAY_MS", "1000"))
    queue_name = os.getenv("ORDERS_QUEUE", "orders")
    broker_url = os.getenv(
        "RABBITMQ_URL", "amqp://observability:observability@127.0.0.1:5672/"
    )
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://observability:observability@127.0.0.1:5432/observability",
    )
    engine = create_async_engine(database_url, pool_pre_ping=True)
    sessions = async_sessionmaker(engine)

    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    loop.add_signal_handler(signal.SIGTERM, task.cancel)
    try:
        async with await aio_pika.connect_robust(broker_url, timeout=5) as broker:
            channel = await broker.channel()
            await channel.set_qos(prefetch_count=1)
            queue = await channel.declare_queue(queue_name, durable=True, timeout=5)

            async with queue.iterator() as messages:
                metrics_server, metrics_thread = start_http_server(9101)
                try:
                    logger.info(
                        "Читаю очередь %s с задержкой обработки %d мс",
                        queue_name,
                        delay_ms,
                    )
                    async for message in messages:
                        await handle_message(message, delay_ms / 1000, sessions)
                finally:
                    metrics_server.shutdown()
                    metrics_server.server_close()
                    metrics_thread.join()
    finally:
        loop.remove_signal_handler(signal.SIGTERM)
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
