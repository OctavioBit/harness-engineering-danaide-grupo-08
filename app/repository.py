from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ticket


class TicketRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, ticket: Ticket) -> Ticket:
        self.session.add(ticket)
        self.session.flush()
        return ticket

    def get(self, ticket_id: UUID) -> Ticket | None:
        return self.session.get(Ticket, ticket_id)

    def list_all(self) -> list[Ticket]:
        query = select(Ticket).order_by(Ticket.fecha_creacion.desc(), Ticket.id.desc())
        return list(self.session.scalars(query))
