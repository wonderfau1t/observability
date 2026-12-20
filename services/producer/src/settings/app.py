from .base import BaseConfig


class AppConfig(BaseConfig):
    PRODUCER_PORT: int = 8080
    DATABASE_URL: str = "postgresql://observability:observability@127.0.0.1:5432/observability"
    RABBITMQ_URL: str = "amqp://observability:observability@127.0.0.1:5672/"
    ORDERS_QUEUE: str = "orders"
