import os

from sqlalchemy import URL


def database_url() -> str | URL:
    if url := os.getenv("DATABASE_URL"):
        return url
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError("Definir DATABASE_URL o POSTGRES_PASSWORD para conectar la base")
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "mda"),
        password=password,
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "mesa_ayuda"),
    )
