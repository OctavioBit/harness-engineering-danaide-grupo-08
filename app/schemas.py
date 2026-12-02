from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import Category, Priority


class NoQueryParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categoria: Category
    prioridad: Priority
    descripcion: Annotated[
        str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=5000)
    ]


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    categoria: Category
    prioridad: Priority
    descripcion: str
    estado: Literal["abierto"]
    nivel: Literal[1]
    fecha_creacion: datetime


class TicketList(BaseModel):
    items: list[TicketRead]
    total: int
