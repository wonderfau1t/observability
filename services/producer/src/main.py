import asyncio
from contextlib import asynccontextmanager

import aio_pika
import uvicorn
from fastapi import FastAPI

from api import api_router
from api.metrics import install_http_middleware
from database import engine
from settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with await aio_pika.connect_robust(settings.app.RABBITMQ_URL, timeout=5) as broker:
            channel = await broker.channel(publisher_confirms=True, on_return_raises=True)
            await channel.declare_queue(settings.app.ORDERS_QUEUE, durable=True, timeout=5)
            yield {"orders_exchange": channel.default_exchange}
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan)
install_http_middleware(app)
app.include_router(api_router)


async def main():
    uvicorn_config = uvicorn.Config(
        app=app,
        host="0.0.0.0",
        port=settings.app.PRODUCER_PORT,
        access_log=False,
        log_level="warning",
    )
    uvicorn_server = uvicorn.Server(uvicorn_config)

    await uvicorn_server.serve()


if __name__ == "__main__":
    asyncio.run(main())
