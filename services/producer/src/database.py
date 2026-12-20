from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from settings import settings

database_url = make_url(settings.app.DATABASE_URL)
if database_url.drivername == "postgresql":
    database_url = database_url.set(drivername="postgresql+psycopg")

engine = create_async_engine(database_url, pool_pre_ping=True)
Session = async_sessionmaker(engine)
