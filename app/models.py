from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, Enum, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, UTCDateTime


class Category(StrEnum):
    SOPORTE = "Soporte"
    MICROINFORMATICA = "Microinformatica"
    INFRAESTRUCTURA = "Infraestructura"
    REDES = "Redes"
    OPERACIONES = "Operaciones"


class Priority(StrEnum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


def enum_column(enum_class, name):
    return Enum(
        enum_class, values_callable=lambda members: [member.value for member in members],
        native_enum=False, create_constraint=True, validate_strings=True, name=name,
    )


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("length(descripcion) BETWEEN 1 AND 5000", name="ticket_description_length"),
        CheckConstraint("estado = 'abierto'", name="ticket_initial_state"),
        CheckConstraint("nivel = 1", name="ticket_initial_level"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    categoria: Mapped[Category] = mapped_column(enum_column(Category, "ticket_category"))
    prioridad: Mapped[Priority] = mapped_column(enum_column(Priority, "ticket_priority"))
    descripcion: Mapped[str] = mapped_column(String(5000))
    estado: Mapped[str] = mapped_column(String(20))
    nivel: Mapped[int]
    fecha_creacion: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
