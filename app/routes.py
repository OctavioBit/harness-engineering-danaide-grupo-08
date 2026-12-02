from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.repository import TicketRepository
from app.schemas import NoQueryParameters, TicketCreate, TicketList, TicketRead
from app.service import TicketNotFound, TicketService


def ticket_service(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield TicketService(TicketRepository(session))


def no_query_parameters(parameters: Annotated[NoQueryParameters, Query()]):
    """Reject every query parameter, including on POST and detail requests."""


router = APIRouter(
    prefix="/tickets", tags=["Tickets"], dependencies=[Depends(no_query_parameters)],
)
Service = Annotated[TicketService, Depends(ticket_service)]


@router.post("", response_model=TicketRead, status_code=201, summary="Crear un ticket")
def create_ticket(data: TicketCreate, service: Service):
    return service.create(data)


@router.get("", response_model=TicketList, summary="Listar todos los tickets")
def list_tickets(service: Service):
    items = service.list_all()
    return TicketList(items=items, total=len(items))


@router.get(
    "/{id}", response_model=TicketRead, summary="Consultar un ticket",
    responses={404: {"description": "Ticket no encontrado"}},
)
def get_ticket(id: UUID, service: Service):
    try:
        return service.get(id)
    except TicketNotFound:
        raise HTTPException(status_code=404, detail="Ticket no encontrado") from None
