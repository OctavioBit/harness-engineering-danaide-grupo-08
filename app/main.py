from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import Engine

from app.database import Base, new_engine
from app.routes import router


def create_app(*, engine: Engine | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        database_engine = engine if engine is not None else new_engine()
        try:
            Base.metadata.create_all(database_engine)
            application.state.engine = database_engine
            yield
        finally:
            database_engine.dispose()

    application = FastAPI(title="Mesa de Ayuda", version="0.1.0", lifespan=lifespan)
    application.include_router(router)
    return application


app = create_app()
