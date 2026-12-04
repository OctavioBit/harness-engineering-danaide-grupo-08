# MDA-1 — Crear y consultar tickets

Estado: especificación aprobada para implementación de MDA-1.
Historia: MDA-1. Primera fase de `specs/backlog.md`.

## Objetivo

Permitir crear tickets de soporte, consultar su detalle y listarlos mediante una
API FastAPI, con persistencia en PostgreSQL y ejecución con Docker Compose.
Todos los datos utilizados serán sintéticos, conforme a AGENTS.md.

## 1. Alcance acordado

- Crear un ticket.
- Consultar un ticket por identificador.
- Listar todos los tickets, sin filtros.
- El listado no tendrá paginación: no se admitirán `limit` ni `offset`.
- Persistir tickets en PostgreSQL.
- Preparar la configuración, creación inicial de tablas, Docker Compose, pruebas con pytest y
  documentación necesarias para esta primera entrega.

Quedan fuera: asignación, respuestas, escalamiento, cierre, cálculo y vencimiento
de SLA, reportes, autenticación, roles y gestión de clientes mediante endpoints.
No se incorporarán filtros de ningún tipo ni identificación de personas.

## 2. Modelo y reglas acordadas

| Campo | Definición |
| --- | --- |
| `id` | UUID generado por el servicio; no lo establece el consumidor. |
| `categoria` | Obligatoria; uno de los valores del catálogo inicial. |
| `prioridad` | Obligatoria: `baja`, `media`, `alta` o `critica`. |
| `descripcion` | Obligatoria; entre 1 y 5.000 caracteres después de quitar espacios al principio y al final. |
| `estado` | Valor inicial `abierto`, establecido por el servicio. |
| `nivel` | Valor inicial `1`, establecido por el servicio. |
| `fecha_creacion` | Generada por el servicio y almacenada en UTC. |

Catálogo inicial de categorías:

- Soporte
- Microinformatica
- Infraestructura
- Redes
- Operaciones

Los valores anteriores requieren coincidencia exacta, sin normalizar mayúsculas
ni acentos. Se mantendrá el catálogo en código durante esta fase.

No se utilizará `client_id` ni `cliente_id` en el modelo, el cuerpo de creación o
las consultas. La identificación y representación de personas se posterga;
los tickets de esta fase no tendrán asociación estructurada con un cliente.

Las reglas y fechas límite de SLA se definirán en una etapa posterior. Esta fase
no calculará ni almacenará vencimientos de SLA.

## 3. Contrato de API

| Operación | Endpoint | Resultado |
| --- | --- | --- |
| Crear | `POST /tickets` | `201 Created`, con el ticket completo persistido. |
| Consultar detalle | `GET /tickets/{id}` | `200 OK`, con el ticket completo; `404` si no existe. |
| Listar | `GET /tickets` | `200 OK`, con todos los tickets en `items` y su cantidad en `total`. |

### Creación

El cuerpo incluye únicamente `categoria`, `prioridad` y
`descripcion`. Los campos generados por el servicio no son editables por el
consumidor. Cada solicitud válida crea un ticket nuevo, aunque tenga el mismo
contenido que una anterior. No se implementará idempotencia ni deduplicación.

### Consulta y listado

- No se admiten filtros ni parámetros de consulta en ninguno de los tres endpoints.
- Orden: `fecha_creacion` descendente y, como desempate estable, `id` descendente.
- Respuesta del listado: `{"items": [...], "total": N}`.
- Sin resultados: `200 OK` con `{"items": [], "total": 0}`.
- El total corresponde a todos los tickets y coincide con la cantidad de elementos de `items`.
- No se aplicará un límite oculto ni se truncarán resultados.

Cualquier consumidor puede consultar el detalle de cualquier ticket y el listado completo.

## 4. Validaciones y errores

- Rechazar campos obligatorios ausentes, nulos o compuestos únicamente por espacios.
- Rechazar categorías y prioridades fuera de los conjuntos permitidos.
- Validar longitud de descripción después de quitar espacios en los extremos.
- Rechazar intentos de establecer `id`, `estado`, `nivel` o `fecha_creacion`.
- Devolver `422` ante cuerpos o identificadores con formato inválido.
- Devolver `404` ante un UUID de ticket válido pero inexistente.
- No persistir registros cuando falle la validación.
- Rechazar campos de cuerpo y parámetros de consulta desconocidos con `422`.
  Esto incluye `client_id` y `cliente_id`, así como cualquier filtro o parámetro
  como `categoria`, `prioridad`, `estado`, `nivel`, `limit` u `offset` en la URL.
- Propuesta de error de recurso inexistente:
  `{"detail": "Ticket no encontrado"}`; usar el formato de validación de FastAPI
  para los errores `422`.

## 5. Acceso acordado

No habrá autenticación, control de usuarios, roles ni restricciones por propietario.
Cualquier cliente o consumidor puede crear tickets, consultar cualquier ticket y
listar todos los tickets. No se exige ningún identificador de cliente.

Esta decisión reemplaza la restricción anterior de consultar solo tickets propios
y resuelve la contradicción de acceso. La gestión de personas queda para otra etapa.

## 6. Base técnica y responsabilidades

- Python 3.12, conforme a AGENTS.md, fijando una versión de mantenimiento de esa rama.
- Versiones de ejecución fijadas: Python 3.12.12 y PostgreSQL 19.0, última versión
  estable de PostgreSQL verificada al iniciar la implementación. No se usan
  etiquetas `latest` para las imágenes base.
- Confirmar compatibilidad de FastAPI, acceso a datos y herramientas de pruebas
  con esas versiones antes de fijar dependencias.
- FastAPI y pytest, con dependencias reproducibles.
- PostgreSQL con volumen persistente, configuración por variables de entorno y
  archivo de ejemplo sin secretos.
- SQLAlchemy ORM para modelos, consultas y transacciones, sin Alembic.
- Crear las tablas ausentes desde los modelos con
  `Base.metadata.create_all()` durante el arranque de la API, antes de aceptar
  solicitudes. No borrar tablas ni datos existentes al reiniciar.
- No se incorporará un sistema de migraciones versionadas en MDA-1. La evolución
  del esquema de una base existente se definirá antes de una fase que lo cambie.
- Docker Compose con servicios para API y base de datos, incluyendo disponibilidad
  de PostgreSQL antes de aceptar operaciones que lo necesiten.
- Base de pruebas aislada de desarrollo. AGENTS.md establece SQLite en tests;
  conservarlo para pruebas rápidas y agregar pruebas de integración
  contra PostgreSQL aislado para validar creación de tablas y persistencia reales.
- OpenAPI con los esquemas, respuestas y errores acordados, sin filtros.
- README con instrucciones para iniciar el entorno, crear las tablas, ejecutar
  pruebas y comprobar los tres endpoints.

Distribución de responsabilidades:

| Componente | Responsabilidad |
| --- | --- |
| Rutas y esquemas HTTP | Validar el contrato de entrada, serializar respuestas y traducir errores a HTTP. |
| Servicio de tickets | Coordinar creación y consultas y establecer valores iniciales. |
| Persistencia | Guardar y recuperar tickets, aplicar el orden y manejar transacciones. |
| Inicialización de la base | Crear las tablas ausentes desde los modelos ORM, sin borrar tablas ni datos existentes. |
| Configuración | Leer variables de entorno y separar desarrollo de pruebas. |

La separación mantiene las rutas HTTP independientes de la persistencia.
SQLAlchemy ORM es la herramienta elegida; Alembic queda excluido. Se mantendrán
esquemas HTTP separados de los modelos ORM y operaciones síncronas iniciales.

### Inicialización y cambios de esquema

El uso de `create_all()` cubre la creación inicial de tablas ausentes.
No actualiza columnas ni restricciones de tablas existentes cuando cambian los
modelos. No se lo considerará un mecanismo de migraciones ni se recreará la base
automáticamente para aplicar cambios futuros. La estrategia de evolución del
esquema queda fuera de esta fase.

- [SQLAlchemy: Core y ORM](https://www.sqlalchemy.org/features.html).
- [SQLAlchemy: creación y modificación de esquemas](https://docs.sqlalchemy.org/en/20/core/metadata.html#creating-and-dropping-database-tables).

## 7. Criterios de aceptación

Cada criterio R<n> deberá tener al menos una prueba, escrita antes de su
implementación, conforme a AGENTS.md.

- **R1. Creación:** una solicitud válida devuelve `201` y persiste un ticket con
  UUID único, estado `abierto`, nivel `1` y fecha de creación en UTC.
- **R2. Detalle:** cualquier consumidor puede recuperar un ticket creado por su
  identificador, sin autenticación ni identificador de cliente.
- **R3. Inexistente:** consultar un UUID válido inexistente devuelve `404`.
- **R4. Validación:** las entradas inválidas se rechazan con `422`, sin crear
  registros ni aceptar valores de campos administrados por el servicio.
- **R5. Listado:** devuelve todos los tickets, sin filtros y con orden estable,
  en `items`, junto con `total` igual a su cantidad. Con la base vacía, devuelve
  `{"items": [], "total": 0}`.
- **R6. Persistencia:** los tickets permanecen después de reiniciar contenedores
  conservando el volumen de PostgreSQL.
- **R7. Cobertura:** pytest cubre creación, consulta, validaciones, duplicación
  permitida, orden, consultas abiertas y rechazo de campos y parámetros desconocidos;
  las pruebas no modifican la base de desarrollo.
- **R8. Reproducción:** otra persona puede levantar el entorno y ejecutar las
  pruebas siguiendo el README, utilizando únicamente datos sintéticos.
- **R9. Solicitudes repetidas:** dos solicitudes válidas iguales crean dos tickets
  con identificadores distintos.

Los checks de persistencia y reproducción se verificarán mediante un
procedimiento reproducible, además de las pruebas correspondientes.

## 8. Plan de implementación

1. Registrar las decisiones confirmadas y el contrato final en este spec.
2. Registrar las versiones exactas usando Python 3.12 y las decisiones técnicas
   aceptadas. Preparar una rama para MDA-1.
3. Preparar la estructura del proyecto, configuración, dependencias, entorno de
   pruebas y Docker Compose.
4. Escribir las pruebas de creación; definir el modelo, la creación inicial de tablas y
   la persistencia; implementar la creación hasta satisfacer esas pruebas.
5. Escribir las pruebas de detalle y acceso abierto; implementar la consulta y sus
   errores, sin exigir identificación del consumidor.
6. Escribir las pruebas de listado y rechazo de parámetros desconocidos;
   implementar las consultas con orden estable y la respuesta acordada.
7. Ejecutar pytest y verificar creación inicial de tablas, persistencia en PostgreSQL y arranque
   desde un entorno limpio. Completar OpenAPI y README.
8. Revisar el cumplimiento de R1–R9, abrir el PR/MR para revisión humana y cerrar
   la fase después de su aprobación y merge, conforme al flujo del repositorio.

## 9. Diferencias con los acuerdos del repositorio

- Se utiliza Python 3.12 conforme a AGENTS.md; queda resuelta la diferencia anterior
  sobre usar la última versión de Python.
- El spec vive en `specs/001-crear-consultar-tickets/spec.md`, conforme al formato
  `specs/NNN-<slug>/` de AGENTS.md, y reemplaza `specs/mda-1.md`.
- README.md referencia AGENTS.md como fuente de los acuerdos del proyecto.

## 10. Decisiones confirmadas

1. **Inicialización:** crear las tablas ausentes con
   `Base.metadata.create_all()` al iniciar la API, sin migraciones versionadas.
2. **Pruebas:** agregar pruebas de integración en PostgreSQL
   aislado además de las pruebas con SQLite indicadas en AGENTS.md.

El acceso abierto, la ausencia de identificación de clientes, las categorías
exactas, el listado con `items` y `total`, la ausencia de filtros y el rechazo de
campos desconocidos, junto con SQLAlchemy ORM sin Alembic, ya están acordados y no
requieren nueva definición en esta fase.

## Referencias para fijar versiones

Referencias utilizadas para fijar las versiones de esta implementación:

- [Versiones oficiales de Python](https://www.python.org/downloads/source/): elegir una versión de mantenimiento de Python 3.12.
- [Versiones y soporte oficiales de PostgreSQL](https://www.postgresql.org/support/versioning/).

## Autorización y cierre de esta etapa

El usuario autorizó comenzar la implementación, instalar las dependencias y
ejecutar las verificaciones necesarias. La fase se cerrará tras revisión humana
y merge del PR/MR, conforme a AGENTS.md; no se da por cerrada solo por implementar.

## Verificación de la implementación

- Se ejecutó la suite antes de implementar: falló al no existir el módulo `app`.
- Suite de aceptación: 146 pruebas aprobadas, 73 con SQLite y 73 con PostgreSQL
  19.0, sin omitir casos PostgreSQL.
- `scripts/test-compose.ps1`: aprobado. Arranque desde una base vacía, creación
  de ticket, detención y nuevo inicio de API y PostgreSQL, y recuperación del
  ticket desde el volumen persistente. El entorno temporal se eliminó al terminar.
- Se agregó CI para repetir la suite y la comprobación de Compose.
- El backlog permanece abierto hasta revisión humana y merge.
