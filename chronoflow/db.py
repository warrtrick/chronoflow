import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
class Base(DeclarativeBase): pass
def engine(url=None): return create_engine(url or os.getenv("DATABASE_URL", "postgresql+psycopg://chronoflow:chronoflow@localhost:5432/chronoflow"), future=True)
def session_factory(url=None): return sessionmaker(bind=engine(url), expire_on_commit=False)
