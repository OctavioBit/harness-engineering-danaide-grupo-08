from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import Ticket


PAYLOAD = {
    "categoria": "Soporte",
    "prioridad": "alta",
    "descripcion": "Problema sintético de acceso a la aplicación de prueba",
}


def test_R1_R2_create_and_read_without_identity(client):
    before = datetime.now(UTC)
    response = client.post("/tickets", json=PAYLOAD)
    assert response.status_code == 201
    ticket = response.json()
    assert set(ticket) == {
        "id", "categoria", "prioridad", "descripcion", "estado", "nivel", "fecha_creacion"
    }
    assert str(UUID(ticket["id"])) == ticket["id"]
    assert ticket.items() >= PAYLOAD.items()
    assert ticket["estado"] == "abierto"
    assert ticket["nivel"] == 1
    created_at = datetime.fromisoformat(ticket["fecha_creacion"])
    assert created_at.utcoffset() == timedelta(0)
    assert before <= created_at <= datetime.now(UTC)
    detail = client.get(f"/tickets/{ticket['id']}")
    assert detail.status_code == 200
    assert detail.json() == ticket


def test_R3_missing_and_malformed_ids(client):
    assert client.get(f"/tickets/{uuid4()}").status_code == 404
    assert client.get(f"/tickets/{uuid4()}").json() == {"detail": "Ticket no encontrado"}
    assert client.get("/tickets/no-es-un-uuid").status_code == 422


@pytest.mark.parametrize("field", list(PAYLOAD))
@pytest.mark.parametrize("value", [None, "", "   ", 12, [], {}])
def test_R4_invalid_fields_do_not_persist(client, field, value):
    response = client.post("/tickets", json={**PAYLOAD, field: value})
    assert response.status_code == 422
    assert client.get("/tickets").json() == {"items": [], "total": 0}


@pytest.mark.parametrize("field", list(PAYLOAD))
def test_R4_missing_fields(client, field):
    payload = {key: value for key, value in PAYLOAD.items() if key != field}
    assert client.post("/tickets", json=payload).status_code == 422
    assert client.get("/tickets").json()["total"] == 0


@pytest.mark.parametrize("extra", [
    {"id": str(uuid4())}, {"estado": "cerrado"}, {"nivel": 3},
    {"fecha_creacion": "2026-01-01T00:00:00Z"}, {"client_id": "persona-sintetica"},
    {"cliente_id": "persona-sintetica"}, {"desconocido": True},
])
def test_R4_unknown_or_managed_body_fields(client, extra):
    assert client.post("/tickets", json={**PAYLOAD, **extra}).status_code == 422
    assert client.get("/tickets").json()["total"] == 0


@pytest.mark.parametrize("category", [
    "Soporte", "Microinformatica", "Infraestructura", "Redes", "Operaciones",
])
@pytest.mark.parametrize("priority", ["baja", "media", "alta", "critica"])
def test_R1_allowed_categories_and_priorities(client, category, priority):
    result = client.post("/tickets", json={
        **PAYLOAD, "categoria": category, "prioridad": priority,
    })
    assert result.status_code == 201
    assert result.json()["categoria"] == category
    assert result.json()["prioridad"] == priority


@pytest.mark.parametrize("change", [
    {"categoria": "soporte"}, {"categoria": " Soporte "},
    {"categoria": "Microinformática"}, {"categoria": "Otra"},
    {"prioridad": "Alta"}, {"prioridad": "urgente"},
    {"descripcion": "x" * 5001},
])
def test_R4_invalid_catalogs_and_description_length(client, change):
    assert client.post("/tickets", json={**PAYLOAD, **change}).status_code == 422
    assert client.get("/tickets").json()["total"] == 0


@pytest.mark.parametrize("description", ["x", "x" * 5000])
def test_R4_description_trimmed_before_length_validation(client, description):
    response = client.post("/tickets", json={**PAYLOAD, "descripcion": f"  {description}\n"})
    assert response.status_code == 201
    assert response.json()["descripcion"] == description


def test_R5_empty_list(client):
    response = client.get("/tickets")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_R5_complete_list_with_stable_order(database):
    engine = database()
    with TestClient(create_app(engine=engine)) as client:
        timestamp = datetime(2026, 1, 1, tzinfo=UTC)
        with Session(engine) as session:
            # More than the former proposed default page size; explicit timestamp ties.
            session.add_all([
                Ticket(id=UUID(int=index), **PAYLOAD, estado="abierto", nivel=1,
                       fecha_creacion=timestamp if index > 1 else timestamp + timedelta(days=1))
                for index in range(1, 26)
            ])
            session.commit()
        result = client.get("/tickets").json()
        assert result["total"] == len(result["items"]) == 25
        assert [item["id"] for item in result["items"]] == [
            str(UUID(int=index)) for index in [1, *range(25, 1, -1)]
        ]


@pytest.mark.parametrize("parameter", [
    "client_id", "cliente_id", "categoria", "prioridad", "estado", "nivel",
    "limit", "offset", "desconocido",
])
def test_R7_no_query_parameters_on_any_endpoint(client, parameter):
    ticket_id = client.post("/tickets", json=PAYLOAD).json()["id"]
    params = {parameter: "valor"}
    for path in ["/tickets", f"/tickets/{ticket_id}"]:
        response = client.get(path, params=params)
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["query", parameter]
    assert client.post("/tickets", params=params, json=PAYLOAD).status_code == 422
    assert client.get("/tickets").json()["total"] == 1


def test_R6_restart_preserves_records(database):
    with TestClient(create_app(engine=database())) as first:
        original = first.post("/tickets", json=PAYLOAD).json()
    # New application and connection pool, same database; create_all runs again.
    with TestClient(create_app(engine=database())) as restarted:
        assert restarted.get(f"/tickets/{original['id']}").json() == original
        assert restarted.get("/tickets").json() == {"items": [original], "total": 1}


def test_R9_repeated_requests_create_distinct_tickets(client):
    first = client.post("/tickets", json=PAYLOAD)
    second = client.post("/tickets", json=PAYLOAD)
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert client.get("/tickets").json()["total"] == 2


def test_R8_openapi_describes_contract(client):
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == {"/tickets", "/tickets/{id}"}
    assert "201" in schema["paths"]["/tickets"]["post"]["responses"]
    assert "404" in schema["paths"]["/tickets/{id}"]["get"]["responses"]
    create_schema = schema["components"]["schemas"]["TicketCreate"]
    assert create_schema["additionalProperties"] is False
    assert set(create_schema["required"]) == set(PAYLOAD)
    assert schema["components"]["schemas"]["TicketList"]["required"] == ["items", "total"]
