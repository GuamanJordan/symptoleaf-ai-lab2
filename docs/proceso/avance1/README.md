# Plan maestro del Avance 1 de SymptoLeaf-AI

**Grupo 3 · Construcción y Evolución de Software · NRC 36848**

**Versión:** 1.2 · **Estado:** plan aprobado en el PR #21. CRUD, reglas, semillas y CI integrados en `main`.

Este directorio contiene el contenido completo preparado para el documento de planificación y las instrucciones individuales del equipo. Es documentación versionada, no evidencia de implementación. Su publicación no autoriza a dar por creados ambientes, bases, pruebas o aprobaciones.

## 1. Cómo utilizar este plan

- [GuamanJordan: ambientes, integración y API](GuamanJordan.md).
- [DeniseRea: modelo, persistencia, reglas y calidad](DeniseRea.md).
- [AMVMesias: auditoría autónoma del catálogo](AMVMesias.md).

El plan se aprobó y fusionó en el [PR #21](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/21). Jordan autorizó después iniciar J1/J2. La [configuración y contrato G1](CONTRATO_G1.md) y sus [evidencias](EVIDENCIAS_J1_J2.md) se entregan para revisión de Denise. Aprobar la planificación no equivale a aprobar cambios posteriores de código.

Los pasos siguientes conservan el plan de trabajo. El esqueleto, la API autenticada, las reglas y las semillas ya funcionan en emuladores y están cubiertos por CI. Los tres proyectos cloud y los despliegues siguen pendientes. La sección de estado resume los PR integrados y remite a sus evidencias.

### Fuentes y prioridad

1. Taller del Avance 1 suministrado por el equipo: `Taller grupal- segundo parcial-entornos-maven-crud.docx`. Su Anexo F permite tecnologías equivalentes a Java/Maven.
2. Modelo ER compartido por el equipo: usuario, diagnóstico, conversación, fotografía, predicción, top 3, catálogo, configuración y tratamientos.
3. [Requisitos e historias](../../02-requisitos/historias.md), [modelado](../../03-modelado/README.md) y [proceso](../PROCESO.md).
4. [Repositorio base SymptoLeaf-AI](https://github.com/AMVMesias/SymptoLeaf-AI).

Las decisiones específicas de este avance se registran en [Decisiones del Avance 1](../DECISIONES.md). Las diferencias con documentos anteriores se explicarán, sin reescribir el historial ni aparentar acuerdos que no existen.

## 2. Comprensión de la actividad

La entrega exige un primer CRUD en capas, configuración de ambientes, dependencias reproducibles, uso de Git desde el IDE, un conflicto resuelto, PR revisados y un informe PDF de máximo seis páginas. Los tres integrantes deben programar y revisar; ningún autor aprueba su propio PR.

| Requisito del taller | Equivalente acordado para el proyecto |
|---|---|
| Maven, wrapper y dependencias | Python 3.12, archivos de requisitos fijados y verificación reproducible |
| Entidad, repositorio, DTO, servicio y controlador | Modelo de dominio, repositorio Firestore, DTO Pydantic, servicio y routers FastAPI |
| Perfiles dev, test y prod | Configuración validada por ambiente; preproducción separada |
| Swagger UI | FastAPI en `/docs` |
| Datos de ejemplo | Semillas sintéticas por ambiente |
| Regla y errores | Transiciones de estado en el servicio; errores HTTP 400, 401, 404 y 409 |
| Trabajo del equipo | Ramas y PR con revisión ajena y commits propios |
| Informe | PDF con resultados reales, evidencias y respuestas de reflexión |

El avance gestiona diagnósticos de ejemplo. No incorpora todavía el flujo completo de captura, ONNX, Gemini y guardado. El PDF de seis páginas será el informe de la ejecución, no este plan detallado.

## 3. Mapeo de lo existente

### 3.1 SymptoLeaf-AI

La siguiente tabla describe código inspeccionado; no acredita ejecución ni pruebas superadas.

| Capacidad | Implementación o límite observado |
|---|---|
| Registro y sesión | Firebase Auth con correo/contraseña, sesión local y cierre de sesión |
| Google Sign-In | Integración con Google y Firebase |
| Perfil | Consulta de identidad; accesos a historial y cierre de sesión |
| Cámara y galería | ImagePicker y FotoViewModel; fotografías mantenidas en memoria |
| Eliminar fotografía | Elimina un elemento local; no equivale a borrar un diagnóstico persistido |
| Validación de planta | ML Kit; ante error permite continuar, lo que requiere contrastar con RN3 |
| Clasificación local | ONNX con modelo estándar o YOLO11; los modelos no están en esta copia |
| Preprocesamiento | Imagen original y variantes con U2-Net para YOLO; manejo de U2-Net ausente |
| Resultado | Planta, enfermedad, confianza, top 3, método y caso de imagen sin planta |
| Recomendaciones | Gemini y modelos de tratamiento; requiere conexión y configuración |
| Chat | Contextual y general; el general está pospuesto en el alcance académico |
| Historial | Guardar, listar por UID, consultar y eliminar documentos Firestore |
| Conversaciones | Guardado y recuperación en `diagnostics/{id}/chats` |
| Preferencias | SharedPreferences; YOLO11 es el modelo inicial actual |
| Ayuda y configuración de perfil | Algunas opciones son mensajes de disponibilidad futura |
| Modo servidor | Descrito en README; no se identificó un flujo remoto activo equivalente en la predicción revisada |
| Pruebas | 19 archivos; una prueba espera modelo estándar aunque el código inicia en YOLO11 |

No se encontraron reglas Firestore versionadas que acrediten aislamiento efectivo entre usuarios. La configuración Firebase y los modelos faltan en la copia inspeccionada. La clave de Gemini se carga como asset: ignorarla en Git no evita su inclusión en una compilación que use ese asset. Estos hallazgos se registran; no se corrigen en este PR documental.

### 3.2 symptoleaf-ai-lab2

Contiene inicio, requisitos, casos de uso, diagrama editable, proceso y retrospectiva. No contiene aún un backend ejecutable. Al preparar este documento se incorporaron por fast-forward los dos commits pendientes de documentación en la copia local.

Se deberá conciliar la agrupación HU-01 a HU-08 con las historias originales HU1 a HU11 y los issues existentes. Se conservarán los identificadores mediante una tabla de equivalencias; HU11/chat general continuará fuera de alcance. Los PR anteriores no sustituyen los aportes de programación del nuevo avance.

## 4. Arquitectura del nuevo módulo

El backend se ubicará en `backend/`. Usará FastAPI, Firebase Admin y Firestore, con capas de controller, service, repository, domain/model, dto, exception y config. Se mantendrá separado de Flutter y del auditor autónomo.

Firestore será la única persistencia del módulo. No se usarán SQLAlchemy, Alembic, SQLite ni PostgreSQL. Local y CI usarán emuladores; cloud usará tres proyectos Firebase separados.

El servicio depende de una interfaz de repositorio. El adaptador Firestore convierte documentos a objetos de dominio y fechas al formato de respuesta. Los controladores traducen HTTP y no contienen reglas de negocio.

## 5. Herramientas: detectar, instalar y comprobar

Cuando se autorice la implementación, se incluye instalar las herramientas necesarias que falten. No se pedirá nuevamente autorización para una instalación ordinaria dentro del alcance. Se preferirán instalaciones locales al proyecto o usuario y se conservarán versiones existentes compatibles.

| Herramienta | Acción prevista |
|---|---|
| Git y GitHub CLI | Comprobar versión, identidad Git y autenticación |
| Python 3.12 | Comprobar disponibilidad; crear entorno virtual e instalar requisitos fijados |
| Node y npm | Verificar compatibilidad; fijar dependencias con lockfile |
| Firebase CLI | Comprobar ubicaciones alternativas e instalar como dependencia de desarrollo si falta |
| Java 21 | Verificar ejecución de los emuladores |
| Firebase SDK y rules-unit-testing | Instalar para pruebas independientes de Rules |
| Google Cloud CLI | Instalar si la configuración de proyectos o identidades lo requiere |
| Flutter | Instalar si falta cuando se autorice su integración; no bloquea el CRUD |
| Docker | Opcional; no bloqueará el primer módulo |
| Generación de documentos | Resolver herramientas de exportación y revisión cuando se elabore el informe |

En la máquina inspeccionada existen Git, gh, Python, Node, Java 21 y Docker. Firebase CLI, gcloud y Flutter no aparecieron en PATH; esto no demuestra su ausencia absoluta. Cada integrante comprobará su propio equipo.

Registrar comando, versión y resultado. Si el sistema exige MFA, UAC o un paso manual, informar el punto concreto y continuar las tareas independientes. No publicar credenciales en logs, capturas o commits.

## 6. Ambientes Firebase asociados a ramas

### 6.1 Matriz de aislamiento

| Rama/contexto | Ambiente | Destino | Datos |
|---|---|---|---|
| `feature/*`, `fix/*`, `docs/*` local | Local | Auth y Firestore Emulator del integrante | Sintéticos |
| PR/CI | Pruebas | Emuladores nuevos por ejecución | Fixtures temporales |
| `develop` | Desarrollo compartido | Proyecto con alias `dev` | Sintéticos |
| `staging` | Preproducción | Proyecto con alias `staging` | Sintéticos |
| `main` | Producción académica | Proyecto con alias `prod` | Sintéticos de demostración |

Firebase recomienda un proyecto separado por ambiente: las apps de un mismo proyecto comparten recursos. [Documentación de ambientes](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices).

Crear una rama Git no crea una base Firebase. Cada PR utilizará un proceso aislado de emuladores, no un proyecto cloud nuevo. Los canales preview de Hosting no aíslan Firestore y no se usarán para esa finalidad. [Limitación de preview channels](https://firebase.google.com/docs/hosting/test-preview-deploy).

### 6.2 Crear y registrar los tres proyectos

1. Jordan comprueba la cuenta Google autorizada y los proyectos accesibles; no modifica el Firebase original.
2. Propone IDs `symptoleaf-g3-dev`, `symptoleaf-g3-staging` y `symptoleaf-g3-prod`; registra los IDs disponibles definitivos.
3. Habilita Authentication con correo/contraseña en cada proyecto. Google Sign-In se reserva para Flutter.
4. Crea Firestore Standard, modo nativo, base `(default)`, ubicación `us-central1` en los tres proyectos. Registra la ubicación antes del alta.
5. Configura reglas restrictivas e índices desde archivos versionados, después de su revisión y pruebas.
6. Configura identidades separadas y mínimo acceso necesario por ambiente; CI de PR no recibe credenciales cloud.
7. Registra aliases y GitHub Environments `dev`, `staging`, `prod`, restringidos a sus ramas.
8. Denise verifica proyecto, reglas, índices, usuarios sintéticos y aislamiento; registra resultados reales.
9. Jordan espera la aprobación del PR correspondiente antes de la promoción siguiente.

FastAPI se ejecutará localmente o en contenedor conectado al proyecto seleccionado. Se distinguirá Firebase provisionado de una API alojada remotamente: no se declarará un despliegue de API inexistente.

### 6.3 Configuración y promoción

Versionar `firebase.json`, `.firebaserc`, `firestore.rules`, `firestore.indexes.json` y ejemplos de entorno. No versionar claves privadas ni credenciales de servicio.

Variables: `APP_ENV`, `FIREBASE_PROJECT_ID`, `GOOGLE_CLOUD_PROJECT`, `FIRESTORE_DATABASE_ID`, `FIRESTORE_EMULATOR_HOST`, `FIREBASE_AUTH_EMULATOR_HOST` y `GOOGLE_APPLICATION_CREDENTIALS` cuando corresponda. Los archivos con valores privados quedan ignorados.

La aplicación validará ambiente y proyecto contra la matriz. Rechazará producción con hosts de emulación y cualquier proyecto que no corresponda al ambiente. Las credenciales cloud no se cargarán en tests de PR.

Flujo futuro: `feature/*` → PR → `develop` → PR → `staging` → PR → `main`. Cada paso requiere aprobación ajena después del último cambio. El PR que publica este plan utiliza `main`, conforme al proceso vigente; aún no crea las ramas futuras ni cambia automáticamente CONTRIBUTING.

Los despliegues especificarán destino: `firebase deploy --only firestore:rules,firestore:indexes --project <ID_REAL>`. Publicar Rules/índices no crea usuarios, no carga semillas y no publica FastAPI. [Referencia CLI](https://firebase.google.com/docs/cli).

Se promueven código, reglas, índices y scripts; no se copian cuentas ni datos entre ambientes. La publicación a `prod` será una release explícita del código aprobado. Preferir identidad federada para CI frente a claves persistentes.

## 7. Base de datos: proceso completo

### 7.1 Traducción del ER

Authentication será la fuente de identidad. Firestore contendrá `users/{uid}`, `diagnostics/{diagnosticId}` y, en una entrega posterior, `diagnostics/{diagnosticId}/chats/{messageId}`. Las referencias son identificadores documentales, no claves foráneas SQL: el servicio comprueba su integridad.

`users/{uid}` guardará perfil complementario, nunca contraseñas ni tokens. Se creará idempotentemente al cargar las cuentas sintéticas; el futuro registro de usuarios deberá crear su perfil mediante un flujo propio.

Fotografía, predicción y top 3 son objetos del flujo local; el catálogo sigue siendo assets. Tratamientos estructurados y opciones no tendrán colecciones adicionales en este avance.

### 7.2 Contrato del documento diagnóstico

| Campo | Tipo | Regla |
|---|---|---|
| ID del documento | String UUID | Generado por servidor; fixtures con UUID determinista por ambiente |
| `user_id` | String | UID del token verificado; inmutable |
| `plant_name` | String | Obligatorio, limpiar espacios, 1–100 caracteres |
| `disease_name` | String | Obligatorio, limpiar espacios, 1–100 caracteres |
| `confidence` | Number | Finito, entre 0 y 1 |
| `treatment` | String o null | Opcional, máximo 10000 caracteres |
| `image_url` | String o null | HTTP/HTTPS, máximo 2048 caracteres |
| `created_at` | Timestamp | Servidor, inmutable |
| `updated_at` | Timestamp | Servidor, actualizado en cada cambio |
| `estado` | String | `ACTIVO` o `BAJA` |
| `schema_version` | Integer | Inicialmente 1 |
| `is_synthetic` | Boolean | Administrado por el servidor |
| `dataset_id` | String o null | `avance1-v1` para las semillas |

El ID se incorpora al DTO desde la ruta; no se duplica dentro del documento. Las fechas se devuelven como ISO 8601 UTC. `estado`, fecha de modificación y metadatos son extensiones documentadas del ER. No se admite `image_base64` en la API inicial ni carga de imágenes.

Los proyectos de este avance operan con datos sintéticos. La API marca `is_synthetic=true` para los registros creados en esta demostración y no permite que el cliente altere ese metadato; los registros manuales de Swagger no se confunden con las semillas `avance1-v1`.

### 7.3 Inicialización local y CI

Usar el proyecto ficticio `demo-symptoleaf-g3`. API: puerto 8000; Firestore: 8080; Auth: 9099; interfaz de emuladores: 4000. Los hosts de emulación se configuran antes de inicializar Firebase Admin.

Comando previsto: `npx firebase emulators:start --only auth,firestore --project demo-symptoleaf-g3`.

Las cuentas locales se crean en Auth Emulator. Se obtiene un ID token iniciando sesión mediante la interfaz REST del emulador o un script local; se introduce el token en Authorize de Swagger. No habrá emisor público de tokens de demostración ni sistema JWT paralelo. [Authentication Emulator](https://firebase.google.com/docs/emulator-suite/connect_auth).

Cada CI inicia vacío, carga sus fixtures y elimina solo sus datos de emulación. En dos worktrees simultáneos se asignan puertos y directorios distintos. [Firestore Emulator](https://firebase.google.com/docs/emulator-suite/connect_firestore).

### 7.4 Semillas sintéticas en todos los ambientes

Crear tres cuentas ficticias A, B y C bajo `example.com`: A tiene tres diagnósticos, B otros tres y C historial vacío. Usar tomate, papa y manzana del catálogo, con condiciones saludables y enfermedades. Las confianzas son valores artificiales, no métricas del modelo. No se requieren imágenes reales; las URLs pueden quedar nulas.

Cada ambiente tiene sus propios UID y UUID reproducibles, derivados de su identificador. Las contraseñas se suministran mediante configuración privada. No se usa información personal real ni se copian datos del Firebase original.

El script de Denise deberá validar ambiente, proyecto permitido, perfiles y conflictos antes de escribir. En `--dry-run` informará acciones sin cambios. Al ejecutar creará solo cuentas/documentos faltantes; no sustituirá documentos diferentes. Si se interrumpe, se podrá repetir sin duplicar registros ni sobrescribir cambios.

La carga en cloud es explícita y se hace después de la revisión del script. `prod` admite únicamente el modo explícito de semillas sintéticas contra el proyecto académico registrado, con `is_synthetic=true` y `dataset_id=avance1-v1`. Esto está incluido en el alcance futuro autorizado, pero no se ejecuta con la publicación del plan. Si aparecen datos reales o un proyecto no previsto, detener la carga y aclarar el destino.

Registrar por ambiente proyecto, versión del conjunto, cuentas, documentos creados/existentes, conflictos y fecha. No registrar contraseñas ni tokens. La aplicación no inserta datos al arrancar.

### 7.5 Operaciones y regla de negocio

Crear obtiene UID del token, comprueba perfil y genera el diagnóstico activo. Listar filtra por UID y estado. Consultar devuelve 404 si el documento no existe o pertenece a otro usuario.

Actualizar y dar de baja leen el documento dentro de una transacción, verifican propietario y estado, y escriben únicamente los cambios permitidos. Actualizar una baja o repetirla devuelve 409. Una carrera de dos bajas debe producir una operación exitosa y un conflicto de negocio.

Las transacciones pueden reintentarse; no ejecutar llamadas externas ni efectos secundarios dentro de su función. [Transacciones Firestore](https://firebase.google.com/docs/firestore/manage-data/transactions).

### 7.6 Consultas e índices

Lista propia: `user_id == UID`, estado opcional, `created_at DESC`. Paginación por cursor, límite 50 por defecto y 100 máximo; resolver empates por ID de documento. El cursor se valida para la consulta y el usuario actuales. No descargar toda la colección para ordenar o filtrar en memoria.

Versionar dos índices compuestos: `(user_id, estado, created_at DESC)` y `(user_id, created_at DESC)`. Publicarlos antes de la prueba cloud y esperar a que estén listos. Verificar consultas reales en staging: aprobar tests del emulador no demuestra que el índice cloud exista.

### 7.7 Autorización y Rules

El backend verifica el ID token contra el proyecto configurado; no confía en UID suministrado en el cuerpo. Aplica propiedad en todas las operaciones y rechaza campos extra/protegidos. API sin token o con token de otro proyecto: 401. Recursos ajenos: 404.

Las Rules deniegan rutas desconocidas, permiten leer perfil propio y diagnósticos propios, y permiten leer chats solo al dueño del diagnóstico padre. Las escrituras directas de clientes quedan denegadas: las realiza FastAPI. Las futuras consultas de cliente deberán incluir restricciones compatibles con las Rules.

Firebase Admin omite las Security Rules. Por eso se requieren dos suites: autorización del backend con pytest y Rules mediante SDK cliente/rules-unit-testing. [Seguridad Firestore](https://firebase.google.com/docs/firestore/security/get-started).

Las reglas nuevas solo se aplican a los proyectos de este avance. Integrar Flutter exigirá adaptar sus escrituras directas a la API; no se modificará silenciosamente su proyecto Firebase original.

### 7.8 Evolución y limpieza

Los futuros cambios de esquema usarán scripts versionados, idempotentes y con dry-run, primero en emuladores y luego staging. Los documentos actuales empiezan en schema_version 1. No se importa automáticamente la base original; un importador posterior deberá tratar fechas string, estados ausentes y IDs históricos.

El CRUD realiza baja lógica. No borra documentos ni conversaciones físicamente. Borrar un documento Firestore no elimina automáticamente sus subcolecciones. [Borrado y subcolecciones](https://firebase.google.com/docs/firestore/manage-data/delete-data).

La limpieza automática solo actúa sobre emuladores. Una limpieza cloud futura primero enumerará los documentos de su dataset y proyecto; no vaciará toda la base. Mantener separadas evolución de estructura, promoción de código y traslado de datos.

## 8. API y verificación

Todos los endpoints exigen Bearer token. Swagger estará en `/docs`.

| Ruta | Comportamiento |
|---|---|
| POST `/api/diagnosticos` | 201, cuerpo y encabezado Location |
| GET `/api/diagnosticos` | 200, registros propios, activos por defecto, cursor siguiente |
| GET `/api/diagnosticos/{id}` | 200 para propietario, incluso si está de baja; 404 ajeno/inexistente |
| PUT `/api/diagnosticos/{id}` | 200; solo datos editables y registro activo |
| PATCH `/api/diagnosticos/{id}/baja` | 200 con registro actualizado; 409 si ya estaba de baja |

PUT acepta planta, enfermedad, confianza, tratamiento y URL. No representa una nueva inferencia ONNX. El DTO rechaza campos extra; ID, UID, fechas, estado y metadatos no son editables. Los errores usan `application/problem+json` con type, title, status, detail e instance. Ajustar validación FastAPI de 422 a 400 y reflejarlo en OpenAPI. [Manejadores de FastAPI](https://fastapi.tiangolo.com/tutorial/handling-errors/).

Instalar dependencias fijadas de ejecución/desarrollo. Verificación prevista: `python -m pip check`, `python -m ruff check .` y `python -m pytest` dentro de la ejecución de emuladores, más las pruebas Node de Rules. Preparar un comando común de verificación que CI y los integrantes puedan repetir desde un clon limpio.

| Prueba | Resultado esperado |
|---|---|
| Crear válido | 201, Location, propietario y fechas correctos |
| Planta vacía, confianza fuera de rango o campos protegidos | 400 |
| Token ausente, inválido o de otro proyecto | 401 |
| Registro inexistente o ajeno, lectura/escritura | 404 |
| Listar A / listar C | 200 con tres semillas propias / historial vacío |
| Actualizar activo | 200 |
| Primera baja | 200 |
| Segunda baja o actualizar baja | 409 |
| Dos bajas concurrentes | Una exitosa y otra 409 |
| SDK cliente lee datos ajenos o escribe directamente | Denegado por Rules |
| Repetir semillas | Sin duplicación ni sobrescritura |
| Configuración proyecto/ambiente incompatible | Arranque rechazado |
| Consultas cloud en staging | Índices listos, orden y páginas correctos |
| Aislamiento cloud | Un ID de dev no aparece en staging/prod |

La tabla de evidencias se escribe antes de probar. Añadir obtenido, fecha, ambiente, commit y referencia de captura después de ejecutar; no declarar resultados supuestos.

## 9. Responsables, aprobaciones y esperas

| Autor | Trabajo principal | Revisa y aprueba | Integra tras aprobación |
|---|---|---|---|
| GuamanJordan | Configuración, ambientes, Auth, servicio, API, CI e informe | DeniseRea | GuamanJordan |
| DeniseRea | Modelo, DTO, repositorio, Rules, índices, semillas y pruebas | GuamanJordan | GuamanJordan |
| AMVMesias | Auditor autónomo, fixtures y unittest | GuamanJordan | GuamanJordan |

AMVMesias revisará además un PR documental de Jordan o Denise de forma complementaria. Su revisión no será la única aprobación necesaria para el CRUD: Jordan y Denise pueden continuar sin depender de ese aporte. El auditor tampoco será requisito de arranque ni check obligatorio del backend.

### Protocolo que aplica a cada autor

1. Trabajar solo en los archivos de su tarea y vincular el issue que se cree al autorizar la implementación.
2. Ejecutar la verificación aplicable y abrir un PR con la plantilla del repositorio.
3. Explicar alcance, pruebas reales, evidencia y decisión esperada del revisor.
4. Solicitar revisión al compañero asignado y marcar **En revisión**.
5. Esperar una aprobación real de GitHub después del último commit. No tomar silencio, un mensaje informal o el paso del tiempo como aprobación.
6. Si hay cambios solicitados, corregir, responder y volver a solicitar revisión. Una aprobación anterior al nuevo diff no se considera suficiente.
7. No fusionar, promover ni desplegar el aporte pendiente. Sí se pueden adelantar tareas independientes en otra rama sin consumir contratos no aprobados.
8. Tras aprobación y checks correctos, Jordan integra por squash. Registrar enlace, autor, revisor, commit y resultado.

No se ejecutarán aprobaciones, commits ni revisiones en nombre de Denise o AMVMesias desde la cuenta de Jordan. Si un revisor no está disponible, el PR permanece pendiente o se acuerda un sustituto distinto del autor; no hay autoaprobación.

### Puntos de aprobación

- **G0: plan.** Denise revisa este documento. Publicación y aprobación no inician implementación; se espera instrucción posterior de inicio.
- **G1: contrato.** Denise aprueba estructura/configuración de Jordan; Jordan aprueba DTO/modelo de Denise. Solo entonces se conectan ambos aportes.
- **G2: persistencia.** Jordan aprueba repositorio, reglas, índices y semillas de Denise antes de su uso cloud.
- **G3: API.** Denise aprueba Auth, servicio, transacciones y errores de Jordan antes de aceptación integrada.
- **G4: ambientes.** Cada promoción exige PR revisado y pruebas del destino anterior. Las semillas se ejecutan solo con el script ya aprobado.
- **G5: cierre.** Denise revisa informe de Jordan; se espera aprobación antes de publicarlo como final.
- **GM: auditor.** Jordan aprueba el aporte autónomo de AMVMesias; no bloquea G1–G4.

## 10. Orden de ejecución futura

1. Después de G0 e instrucción de inicio, Jordan prepara herramientas, esqueleto y matriz de ambientes. Denise prepara ER, trazabilidad y contrato. AMVMesias trabaja autónomamente.
2. Jordan y Denise revisan contratos de manera cruzada en G1. Se permiten interfaces falsas en pruebas locales mientras se revisan, pero no integración sobre contratos rechazados.
3. Denise entrega persistencia, reglas, índices y semillas; espera G2. Jordan avanza Auth/controladores mediante la interfaz de repositorio.
4. Jordan conecta servicio/API y espera G3. Denise ejecuta aceptación integrada sobre los commits aprobados.
5. Preparar cloud de dev a staging y prod académico, con datos sintéticos y G4 en cada promoción.
6. Jordan y Denise producen el conflicto controlado del README desde el IDE y capturan la herramienta de tres paneles antes de confirmar la resolución. Los tres documentan su entorno local.
7. Verificar desde clon limpio y reunir al menos tres PR del avance, aportes programados y revisiones reales de los tres integrantes.
8. Cerrar el informe en G5. Las fechas se asignarán al conocer la entrega; no inventar compromisos de calendario.

## 11. Informe académico y terminado

El informe será un Google Doc editable si la cuenta permite crearlo y un PDF `T3_Avance1_Grupo3_SymptoLeaf.pdf` de máximo seis páginas. Este plan Markdown es completo y no está sujeto a ese límite. No se generará Word como sustituto sin solicitarlo el usuario.

| Página | Contenido |
|---|---|
| 1 | Portada, integrantes, roles, repositorio y decisiones |
| 2 | Ambientes/rama/proyecto, protección y conflicto del IDE |
| 3 | Verificación reproducible, Swagger, dependencias y equivalencia Maven |
| 4 | Entidad, regla transaccional, tabla HTTP y capturas 201/400/404/409 |
| 5 | PR, autores/revisores, aportes, privacidad, capas y DTO |
| 6 | Reflexiones, dificultades, resolución y mejoras |

Responder: dependencia directa/transitiva del árbol realmente instalado; ejecución frente a desarrollo/pruebas; fases Maven hasta verify y su equivalente Python; por qué la regla está en el servicio; ventaja del DTO; comando/recursos de CI; evolución segura de un atributo.

La reflexión sobre PostgreSQL explicará que Firestore no cambia a SQL mediante una URL: se requeriría otro adaptador de repositorio, transformar datos y probar la migración. No se afirmará una capacidad inexistente.

Terminado: código en main que pasa desde clon limpio, Swagger comprobado, DECISIONES/ENTORNOS completos, variables sin secretos, tres proyectos aislados con datos sintéticos, reglas/índices verificados, commits y PR revisados de los tres integrantes, y PDF de seis páginas aprobado por Denise. No se inventarán capturas, aprobaciones ni resultados.

## 12. Estado de implementación y mantenimiento

En `main` están el esqueleto (PR #25), modelo y DTO (#27), API autenticada y CRUD (#30), repositorio e índices (#31), reglas (#34), semillas (#35) y CI (#38). La verificación reproducible pasó en Auth y Firestore Emulator. Los [anexos](anexos/README.md) registran los casos de Swagger, las revisiones y las evidencias disponibles para el informe. El [issue #39](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/39) sigue abierto para registrar los proyectos de Firebase, comprobar índices y planificar las promociones cloud.

La solicitud inicial de Google Docs se sustituyó por Markdown a petición de Jordan, después de que Drive rechazara crear el documento por cuota de almacenamiento. No existe un Google Doc nuevo asociado a esta versión.

Se utilizó asistencia de Codex para organizar y redactar el plan a partir de las fuentes del equipo. Las revisiones y aprobaciones corresponden a sus integrantes y deben quedar registradas en GitHub.
