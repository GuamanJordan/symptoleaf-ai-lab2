# Contrato de integración G1 para revisión de Denise

Propuesta técnica basada en el [plan maestro](README.md). La aprobación G0 de la planificación no sustituye la revisión de este contrato y del esqueleto. No se ha implementado el CRUD ni los tipos de diagnóstico de Denise.

## Propiedad de los aportes

Jordan entrega configuración, lifespan Firebase, routers de infraestructura, comando de verificación y estructura de capas. Denise entregará modelo, DTO, repositorio, índices, Rules definitivas y semillas. No definir tipos duplicados o dos clientes Firebase globales.

El adaptador de Denise recibirá la instancia Firebase creada en el lifespan, obtenida desde `request.app.state.firebase_app` mediante la futura dependencia de inyección. El ID de proyecto y destino se validan antes de crear esa instancia. No ejecutar initialize_app al importar su repositorio.

## Tipos que Denise debe proponer en D2

- Diagnostic: ID string UUID, UID propietario, planta/enfermedad, confianza finita 0–1, tratamiento/URL opcionales, created_at/updated_at UTC, estado ACTIVO/BAJA, schema_version y metadatos sintéticos.
- DiagnosticCreate y DiagnosticUpdate: planta/enfermedad 1–100 caracteres tras trim; tratamiento opcional <=10000; URL HTTP/HTTPS opcional <=2048; campos desconocidos/protegidos rechazados. PUT sustituye todos los datos editables, no es PATCH parcial.
- DiagnosticResponse: incluye ID desde la ruta y fechas ISO 8601 UTC, sin representar entidades de Firebase.
- DiagnosticPage: `items` y `next_cursor` (null al terminar). Límite 50 por defecto, rango 1–100; orden fecha descendente, desempate ID descendente. El cursor no permite cambiar UID, estado u orden de consulta.

Los metadatos sintéticos los asigna el servidor: en esta demostración `is_synthetic=true`; dataset_id es avance1-v1 solo en semillas y null en creaciones manuales. Los nombres externos respetan snake_case del plan. image_base64 no se recibe.

## Puerto de repositorio propuesto (síncrono)

Los siguientes nombres y firmas son especificación de integración, no clases implementadas. Jordan y Denise deben aprobarlos antes de integrar:

| Operación | Entrada | Salida/semántica |
|---|---|---|
| create | Diagnostic con ID/propietario asignados | Diagnostic persistido; sin sobrescribir IDs existentes |
| get_owned | id, owner_uid, transaction opcional | Diagnostic o null si ausente/ajeno |
| list_owned | owner_uid, estado opcional, limit, cursor opcional | DiagnosticPage, filtrado en Firestore |
| save | Diagnostic, transaction obligatoria para mutaciones | Actualiza el documento dentro de esa transacción |
| run_transaction | callback(transaction) | Devuelve resultado del callback; puede reintentarlo |

El servicio de Jordan llama run_transaction y dentro obtiene get_owned, aplica reglas y llama save. El repositorio se ocupa del transporte, serialización y atomicidad; no traduce errores de negocio a HTTP. El callback no ejecuta llamadas externas. Un doble en memoria para pruebas del servicio deberá respetar la misma interfaz, sin convertirse en una segunda persistencia productiva.

## HTTP futuro (J4)

POST/lista/detalle/PUT/baja en `/api/diagnosticos`, con Bearer de Firebase. POST devuelve 201, Location y DTO; lista y detalle 200; PUT/baja 200. Validación 400; baja repetida o modificar baja 409. No encontrado y regla de negocio serán excepciones propias, traducidas a application/problem+json con type/title/status/detail/instance.

La autenticación se comprueba antes de buscar un diagnóstico: un token ausente, inválido, expirado o emitido para otro proyecto devuelve **401**. Con identidad válida, un diagnóstico inexistente o perteneciente a otro usuario devuelve **404**, sin revelar su existencia. El recurso ausente de la regla 404 es el diagnóstico, nunca el token. Una lista propia vacía responde 200 con items vacío.

El servicio verifica UID en todas las operaciones. La lista muestra ACTIVO por defecto y admite filtro de estado; el detalle de una baja propia sigue disponible. Dos bajas concurrentes producen un éxito y un conflicto. La validación de tokens y los manejadores de negocio todavía no están presentes en J1/J2.

## Qué debe revisar Denise antes de aprobar

1. La configuración impide destinos cloud no registrados y mezcla de ambientes.
2. Las capas y nombres permiten incorporar sus tipos sin duplicación.
3. Cliente inyectado, fechas, estados, paginación y transacciones coinciden con su repositorio.
4. El esquema conserva el ER y explica las extensiones del avance.
5. La verificación local funciona sin credenciales reales ni proyecto Firebase cloud.

Si se solicita un cambio de contrato, actualizar este documento y volver a revisar el diff. No fusionar por silencio ni por una aprobación anterior al último commit.
