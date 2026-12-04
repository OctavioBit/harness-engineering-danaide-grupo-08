# Mesa de Ayuda

Una API para gestionar tickets de soporte con SLA y escalamiento. Este repo arranca vacío: lo
construimos entre todos, de a una fase por vez, trabajando con un agente de código.

## Input de los stakeholders

- Lucía, de ingeniería, quiere un servicio confiable sobre un stack popular y fácil de mantener:
  Python con FastAPI, PostgreSQL como base de datos, pruebas con pytest y todo corriendo con Docker
  Compose.
- Martín, de producto, tiene un conjunto de funcionalidades sobre tickets: crearlos (cliente,
  categoría, prioridad, descripción), asignarlos, responderlos, escalarlos de nivel (1, 2 y 3) y
  cerrarlos. Cada prioridad tiene un SLA de primera respuesta y de resolución; cuando un SLA se
  vence, el ticket se marca y se escala.
- Sofía, de operaciones, quiere ver cómo viene el trabajo: tickets abiertos por nivel y
  cumplimiento de SLA.

## Historias cargadas en Jira

Martín ya cargó estas historias. Las claves son las de Jira; el número no es el orden de trabajo.

- **MDA-1** Crear y consultar tickets.
- **MDA-2** Asignar y responder tickets.
- **MDA-3** Cerrar tickets.
- **MDA-4** SLA por prioridad: vencimientos de primera respuesta y de resolución.
- **MDA-5** Escalar de nivel (1, 2 y 3).
- **MDA-6** SLA vencido: marcar el ticket y escalarlo.
- **MDA-7** Reportes para operaciones: abiertos por nivel y cumplimiento de SLA.

## Cómo arranca cada grupo

Cada grupo trabaja en su propio fork de este repo. Este repo queda con el punto de partida y para
las demos de clase.

1. Un integrante hace el fork con el nombre `harness-engineering-danaide-grupo-NN` (por ejemplo,
   `harness-engineering-danaide-grupo-03`, con el número del Sheet de grupos) y suma al resto del
   grupo como colaboradores (Settings, Collaborators).
2. Cada integrante clona el fork: `git clone https://github.com/<usuario>/harness-engineering-danaide-grupo-NN.git`.
3. Una rama por fase, con la clave de la historia en el nombre: `git switch -c MDA-1-tickets`.
4. El PR va al `main` **del fork**. Al abrirlo, GitHub propone como destino este repo: cambiar
   "base repository" por el fork del grupo.
5. Otro integrante revisa el PR y el grupo lo mergea. Ese merge cierra la fase.
6. El link del fork va en la columna **Fork (GitHub)** del Sheet de grupos.

Para los gates en CI, habilitar las Actions en la pestaña **Actions** del fork: GitHub las deja
apagadas en los forks. Si este README cambia después de hacer el fork, el botón **Sync fork** trae
los cambios.

**¿El grupo no llegó con su spec 001?** La rama `referencia/clase-01` trae constitución, setlist y
spec 001, sin código. Un fork hecho solo con `main` (la opción que GitHub deja tildada) no la tiene,
y **Sync fork** tampoco la trae. Para arrancar MDA-1 desde ahí:

```bash
git remote add upstream https://github.com/deployr-ai/harness-engineering-danaide.git
git fetch upstream referencia/clase-01
git switch -c MDA-1-tickets upstream/referencia/clase-01
```

Antes de la clase 3, el grupo reescribe la constitución con su propia entrevista.

## Kit de harness (clase 3)

La rama `referencia/clase-03` trae piezas de harness para Cursor, para adaptar al repo de cada grupo.
No trae `AGENTS.md`: ese lo escribe cada grupo.

| Pieza | Archivo | Qué hace |
|---|---|---|
| Skill `siguiente-fase` | `.cursor/skills/siguiente-fase/SKILL.md` | Toma la primera fase sin marcar del backlog, crea la rama, entrevista y escribe el spec |
| Skill `cerrar-fase` | `.cursor/skills/cerrar-fase/SKILL.md` | Chequea un test por criterio, marca el backlog, arma el PR y propone el replanning |
| Subagente `revisor` | `.cursor/agents/revisor.md` | Segunda escucha: compara la rama con el spec y la constitución, sin editar |
| Hook `spec_primero` | `.cursor/hooks.json` y `.cursor/hooks/spec_primero.py` | Frena la edición de código fuera de la rama de una fase o sin su spec |
| MCP de GitHub | `docs/mcp-github.md` | El agente lee las historias `MDA-n` desde los issues, en solo lectura |

Para traerlo al fork, en una rama nueva `harness`:

```bash
git switch -c harness
git remote add upstream https://github.com/deployr-ai/harness-engineering-danaide.git  # si no está
git fetch upstream referencia/clase-03
git checkout upstream/referencia/clase-03 -- .cursor docs/mcp-github.md
```

En el chat de Cursor, las skills se llaman con `/siguiente-fase` y `/cerrar-fase`, y el revisor con
«usá el subagente revisor sobre esta rama». El hook necesita `python` en el PATH (en macOS puede ser
`python3`: cambiarlo en `.cursor/hooks.json`). Si algo no carga, revisar en Cursor el panel Customize
(Skills, Subagents, Hooks y su Execution Log).

## Cómo trabajamos

- `AGENTS.md`: los acuerdos del proyecto. Cambian poco y con acuerdo del equipo.
- `specs/backlog.md`: el orden de los temas. Fases chicas, en orden de implementación, cada una con
  su historia `MDA-n`. El orden y el tamaño de las fases los decide el equipo. Se revisa entre fase
  y fase.
- `specs/NNN-<tema>/spec.md`: el spec de cada fase, antes de escribir código.

Todos los datos del proyecto son sintéticos: no uses datos reales de personas ni de sistemas.

## MDA-1: crear y consultar tickets

Spec: [specs/001-crear-consultar-tickets/spec.md](specs/001-crear-consultar-tickets/spec.md).

Python 3.12.12, FastAPI, SQLAlchemy ORM y PostgreSQL 19.0. Las dependencias directas
están fijadas en `requirements.txt` y `requirements-dev.txt`; las transitivas en
`constraints.txt`. Las rutas están separadas del servicio y del repositorio.

### Levantar con Docker Compose

Requisito: Docker con Compose y el motor iniciado. Desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
```

Editar `.env` y completar `POSTGRES_PASSWORD` con una contraseña local. No subir ese
archivo al repositorio. Después:

```powershell
docker compose up --build --detach --wait api
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json

El puerto puede cambiarse con `API_PORT` en `.env`. PostgreSQL no publica un puerto
al host. Sus datos se guardan en el volumen `postgres_data`. `docker compose stop`
y `docker compose down` conservan ese volumen; no usar `down --volumes` si se
quieren conservar los tickets.

Al arrancar la API se ejecuta `Base.metadata.create_all()`: crea tablas ausentes y
conserva las existentes. No hay Alembic ni migraciones versionadas. Los cambios de
columnas en fases posteriores necesitarán una estrategia explícita; `create_all()`
no actualiza tablas existentes.

### Probar los endpoints

Ejemplo de PowerShell, con datos sintéticos:

```powershell
$payload = @{
    categoria = "Soporte"
    prioridad = "alta"
    descripcion = "Error sintético en una aplicación de prueba"
} | ConvertTo-Json
$ticket = Invoke-RestMethod http://localhost:8000/tickets -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($payload))
Invoke-RestMethod "http://localhost:8000/tickets/$($ticket.id)"
Invoke-RestMethod http://localhost:8000/tickets
```

- `POST /tickets`: devuelve `201` con el ticket. Cada solicitud válida crea uno nuevo.
- `GET /tickets/{id}`: devuelve `200`, `404` si no existe o `422` si el UUID es inválido.
- `GET /tickets`: devuelve `{"items": [...], "total": N}`, sin filtros ni paginación.
  Ordena por fecha de creación descendente y UUID descendente como desempate.

Categorías exactas: `Soporte`, `Microinformatica`, `Infraestructura`, `Redes` y
`Operaciones`. Prioridades: `baja`, `media`, `alta`, `critica`. La descripción se
recorta en sus extremos y debe tener entre 1 y 5.000 caracteres.

Los tickets nacen con estado `abierto`, nivel `1` y fecha UTC. No se admiten campos
adicionales en la creación ni parámetros de consulta en los tres endpoints:
se rechazan con `422`. No hay identificación de clientes ni autenticación;
cualquier consumidor puede consultar cualquier ticket.

### Ejecutar las pruebas

Con `.env` preparado, ejecutar la misma suite contra SQLite y PostgreSQL:

```powershell
docker compose --profile test run --build --rm tests
```

Este comando exige PostgreSQL: si su configuración falta, la suite falla en lugar
de omitir sus casos. Usa un servicio `db-test` separado de desarrollo, con
almacenamiento temporal, y un esquema PostgreSQL único por prueba. SQLite usa un
archivo temporal independiente por prueba. Los esquemas de prueba se eliminan al
terminar; no se borran ni se consultan tablas de desarrollo.

Para detener la base de pruebas al terminar:

```powershell
docker compose --profile test stop db-test
```

Para ejecutar solo SQLite sin iniciar la base de pruebas:

```powershell
docker compose --profile test run --build --rm --no-deps -e TEST_POSTGRES_HOST= tests python -m pytest -q -k sqlite
```

La prueba de aceptación de Compose crea un proyecto con nombre y credenciales
temporales, levanta los servicios, crea un ticket, detiene y vuelve a iniciar API
y PostgreSQL, y comprueba que el volumen conserva el ticket:

```powershell
pwsh -NoProfile -File scripts/test-compose.ps1
```

Al finalizar elimina únicamente los contenedores, red y volumen de ese proyecto
de prueba. No necesita `.env` ni Python instalado en el host; requiere PowerShell 7
y Docker Compose. El workflow `.github/workflows/tests.yaml` ejecuta la suite en
ambas bases y esta comprobación de Compose en cada push y pull request.

### Desarrollo con Python local

Con Python 3.12 instalado:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q -k sqlite
```

Para probar un PostgreSQL externo, definir `TEST_DATABASE_URL` con el formato
`postgresql+psycopg://usuario:password@host:puerto/base_pruebas` y ejecutar
`python -m pytest -q --require-postgres`. La cuenta necesita crear y eliminar
esquemas en una base exclusiva de pruebas. No usar datos reales.

Para iniciar la API local, definir `DATABASE_URL` o las variables
`POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_DB` y
`POSTGRES_PASSWORD`, y ejecutar `uvicorn app.main:app --reload`. La ejecución local
lee variables de entorno del proceso; no carga `.env` automáticamente.

### Criterios y revisión

`tests/test_tickets.py` identifica los criterios R1–R9 en los nombres de las pruebas.
`scripts/test-compose.ps1` verifica además R6 y R8 sobre contenedores reales. Se
escribieron y ejecutaron los tests antes de agregar la API. La fase del backlog
permanece abierta hasta la revisión humana y merge del PR/MR.
