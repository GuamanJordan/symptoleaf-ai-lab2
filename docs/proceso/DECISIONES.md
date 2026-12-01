# Decisiones de diseño del Avance 1

**D1 · Modelo y trazabilidad.** Propuesta para revisión de GuamanJordan antes de adoptarla como contrato en G1.

Las decisiones desarrollan el [plan maestro del Avance 1](avance1/README.md). La descripción del ER del plan es la referencia para el modelo de datos. La numeración original de historias y requisitos proviene de la [Tarea 2, pp. 5–9 y 12](../02-requisitos/Tarea-2-Requisitos.pdf#page=5). Los casos de uso se contrastan con la [Tarea 3, pp. 5 y 9–12](../03-modelado/Tarea-3-Casos-de-Uso-Grupo-3.pdf#page=5). El [backlog inicial](../02-requisitos/historias.md) conserva sus propios identificadores.

## USUARIO y DIAGNOSTICO en Firestore

| Entidad del ER | Representación | Identidad y relación |
|---|---|---|
| `USUARIO` | Cuenta de Firebase Authentication y perfil complementario en `users/{uid}`. | El UID emitido por Auth identifica el perfil. El documento conserva datos complementarios. Auth administra las credenciales y los tokens. |
| `DIAGNOSTICO` | Documento en `diagnostics/{diagnosticId}`. | El ID de la ruta es un UUID generado por el servidor. `user_id` guarda el UID del propietario verificado y permanece inmutable. |

Un usuario puede tener cero o varios diagnósticos. Cada diagnóstico pertenece a un solo usuario. Firestore almacena el vínculo como un identificador documental y el servicio comprueba su integridad, ya que no hay una clave foránea que la haga cumplir. Al crear un diagnóstico, la API toma el UID del token verificado y comprueba que exista `users/{uid}`. Toda lectura o modificación del diagnóstico exige comprobar su propiedad. La lista filtra por UID desde la consulta.

En este avance, las cuentas y perfiles complementarios se crean al cargar datos sintéticos. Las fotografías, la predicción y el top 3 pertenecen al flujo de análisis de la app. El diagnóstico del avance conserva los campos siguientes y puede tener una URL de imagen opcional. Las conversaciones asociadas se reservan para una entrega posterior.

| Campo | Tipo | Decisión |
|---|---|---|
| ID del documento | UUID | Se toma de la ruta y se incluye en la respuesta. Las semillas usan UUID reproducibles por ambiente. |
| `user_id` | String | UID verificado, inmutable y controlado por el servidor. |
| `plant_name`, `disease_name` | String | Obligatorios, de 1 a 100 caracteres después de quitar espacios exteriores. |
| `confidence` | Number | Valor finito entre 0 y 1. |
| `treatment`, `image_url` | String o null | Tratamiento de hasta 10 000 caracteres y URL HTTP/HTTPS de hasta 2048 caracteres. |
| `created_at` | Timestamp | Fecha de creación del servidor, inmutable. |
| `updated_at` | Timestamp | Fecha de modificación del servidor. Ambas fechas se devuelven en ISO 8601 UTC. |
| `estado` | String | `ACTIVO` al crear. La baja lógica cambia el estado a `BAJA` y conserva el documento. |
| `schema_version` | Integer | Versión del esquema, inicialmente `1`. |
| `is_synthetic` | Boolean | El servidor marca los registros de la demostración como sintéticos. |
| `dataset_id` | String o null | `avance1-v1` identifica las semillas. Las altas manuales de demostración quedan sin identificador de conjunto. |

El ID es un atributo de la ruta. El estado, la fecha de modificación, la versión del esquema y los metadatos sintéticos son extensiones del ER para este avance. El cliente solo puede editar planta, enfermedad, confianza, tratamiento y URL. El servicio comprueba propiedad y estado dentro de la transacción de actualización o baja. Una nueva baja, o una actualización de un diagnóstico dado de baja, devuelve `409`.

## Equivalencias entre el backlog, las historias y los casos de uso

La columna «Backlog inicial» indica la agrupación funcional. RF y CU siguen la matriz de la Tarea 3. Las diferencias reflejan que el backlog agrupa funciones y que la matriz asigna responsabilidades más específicas a cada caso. Se conservan los IDs y los issues existentes.

| Backlog inicial | Historia de Tarea 2 e issue | Requisito | Casos de uso de Tarea 3 | Relación con el Avance 1 |
|---|---|---|---|---|
| [HU-01](../02-requisitos/issues/HU-01.md) | HU1 · [#7](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/7) | RF1 | CU01, CU02, CU03, CU12 | Dependencia de identidad. El CRUD usa el token de una cuenta existente. |
| [HU-02](../02-requisitos/issues/HU-02.md) | HU2 · [#8](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/8) | RF2 | CU04, CU14, CU15 | Captura de la app. |
| [HU-03](../02-requisitos/issues/HU-03.md) | HU3 · [#9](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/9) | RF3 | CU04, CU14, CU16 | Selección de imagen en la app. |
| [HU-04](../02-requisitos/issues/HU-04.md) | HU4 · [#10](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/10) | RF4 | CU04, CU13 | Validación de la fotografía en el flujo de análisis. |
| HU-04 | HU5 · [#16](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/16) | RF5 | CU04 | Clasificación local con ONNX en el flujo de análisis. |
| [HU-05](../02-requisitos/issues/HU-05.md) | HU6 · [#11](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/11) | RF6 | CU04 | Presentación del resultado. El CRUD persiste valores de ejemplo. |
| [HU-06](../02-requisitos/issues/HU-06.md) | HU7 · [#12](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/12) | RF7 | CU05 | Orientación de cuidados en la app. El CRUD admite un tratamiento de ejemplo. |
| [HU-07](../02-requisitos/issues/HU-07.md) y parte de HU-08 | HU8 · [#13](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/13) | RF8 | CU06, CU10, CU11 | Chat contextual y persistencia de conversaciones previstos para otra entrega. |
| [HU-08](../02-requisitos/issues/HU-08.md) | HU9 · [#14](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/14) | RF9, RF10 | CU07, CU08, CU09 | Alcance directo del CRUD de diagnósticos propios. |
| Transversal a HU-06 y HU-07 | HU10 · [#17](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/17) | RF11 | CU05, CU06 | Disponibilidad y reintentos de los servicios de cuidados y chat. |
| Evolución futura | HU11 · [#18](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/18) | RF8 ampliado | FUT03 | Chat general sin diagnóstico, pospuesto. |

En el backlog inicial, HU-08 agrupa diagnósticos y conversaciones. Para D1, HU9 cubre los diagnósticos y HU8 conserva el vínculo a CU10–CU11. El aporte mantiene HU1–HU10 en el alcance del producto, con HU11 pospuesta. El CRUD académico implementará solo la parte de diagnósticos indicada por el plan.

## Trazabilidad del CRUD académico

| Operación prevista | Referencia | Adaptación y criterio de aceptación |
|---|---|---|
| `POST /api/diagnosticos` | HU9 · RF9 · CU07 | Recibe un diagnóstico sintético válido y lo asocia a la cuenta autenticada. Devuelve `201` con `Location`. El vínculo a una fotografía procesada que pide RF9 queda pendiente de la integración con la app. |
| `GET /api/diagnosticos` y `GET /api/diagnosticos/{id}` | HU9 · RF10 · CU08 | La lista contiene registros propios, activos por defecto y paginados. El propietario puede consultar el detalle de un registro dado de baja. Una cuenta sin diagnósticos obtiene una lista vacía. |
| `PUT /api/diagnosticos/{id}` | Extensión académica de gestión de diagnósticos propios | Actualiza los datos editables de un diagnóstico propio activo. Se incorpora como operación del CRUD del taller y conserva la numeración original de los casos de uso. |
| `PATCH /api/diagnosticos/{id}/baja` | HU9 · RF10 · CU09 | Una solicitud explícita da de baja el diagnóstico propio. El registro deja de aparecer en el listado activo. La confirmación en la interfaz sigue perteneciendo al flujo de la app. |

RN1 y RNF3 se verifican con cuentas separadas. Una sesión ausente o inválida recibe `401`. Un diagnóstico ajeno o inexistente recibe `404`. Dos solicitudes concurrentes de baja del mismo diagnóstico activo deben producir una respuesta exitosa y un `409`. Las pruebas de implementación se registrarán cuando se ejecuten.
