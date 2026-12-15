from sqlalchemy import URL, create_engine
from .database import settings

def engine():
    config=settings()
    url=URL.create("postgresql+psycopg",username=config.pop("user"),database=config.pop("dbname"),**config)
    return create_engine(url,connect_args={"connect_timeout":4},hide_parameters=True,pool_pre_ping=True)
