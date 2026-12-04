from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.models import Ticket
from app.repository import TicketRepository
from app.schemas import TicketCreate


class TicketNotFound(Exception):
    pass


class TicketService:
    def __init__(self, repository: TicketRepository):
        self.repository = repository

    def create(self, data: TicketCreate) -> Ticket:
        ticket = Ticket(
            id=uuid4(), **data.model_dump(), estado="abierto", nivel=1,
            fecha_creacion=datetime.now(UTC),
        )
        with self.repository.session.begin():
            self.repository.add(ticket)
        return ticket

    def get(self, ticket_id: UUID) -> Ticket:
        ticket = self.repository.get(ticket_id)
        if ticket is None:
            raise TicketNotFound
        return ticket

    def list_all(self) -> list[Ticket]:
        return self.repository.list_all()
