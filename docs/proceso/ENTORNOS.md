# Entornos de SymptoLeaf-AI

Estado de este aporte: J1/J2, preparación local para revisión G1 de Denise. Ningún proyecto cloud fue creado ni se publicaron reglas o datos cloud.

## Matriz y responsables

| Entorno | APP_ENV | Rama/contexto | Auth y Firestore | Responsable | Estado |
|---|---|---|---|---|---|
| Local | local | Rama de cada autor | Emuladores, proyecto demo | Cada integrante | Configurado; ver evidencia J1/J2 |
| Pruebas | test | Revisión local; CI en J5 | Emuladores efímeros | Jordan y Denise | Comando local implementado; pipeline pendiente J5 |
| Desarrollo compartido | dev | develop propuesta | Proyecto separado | Jordan, revisión Denise | No creado; registro null |
| Preproducción | staging | staging propuesta | Proyecto separado | Jordan, aceptación Denise | No creado; registro null |
| Producción académica | prod | main | Proyecto separado, datos sintéticos | Jordan, revisión Denise | No creado; registro null |

Los cuatro tipos del taller se cubren con local, pruebas, preproducción y producción; se añade desarrollo compartido. Todas las futuras bases usarán datos sintéticos. AMVMesias no requiere estos ambientes para desarrollar su auditor.

## Equipo local

Git, IDE con UTF-8, Python 3.12, Node 24 LTS desde 24.12.0, npm >=10 y Java 21. Firebase CLI 15.37.0 se instala en node_modules con `npm ci`. Ver [instalación y ejecución](../../backend/README.md). No publicar nombres/correos de configuración privada en las capturas.

Auth Emulator escucha 127.0.0.1:9099; Firestore, 127.0.0.1:8080; UI, 127.0.0.1:4000; API, 127.0.0.1:8000. El ID compartido de los emuladores es demo-symptoleaf-g3. Son procesos locales, no bases cloud.

## Variables (solo nombres y finalidad)

| Variable | Ambientes | Uso |
|---|---|---|
| APP_ENV | Todos | Selección validada de ambiente |
| FIREBASE_PROJECT_ID | Todos | Proyecto explícito del SDK |
| GOOGLE_CLOUD_PROJECT | Todos | Debe coincidir con el anterior |
| FIRESTORE_DATABASE_ID | Todos | Base (default) |
| FIRESTORE_EMULATOR_HOST | Solo local/test | Host y puerto sin esquema |
| FIREBASE_AUTH_EMULATOR_HOST | Solo local/test | Host y puerto sin esquema |
| GOOGLE_APPLICATION_CREDENTIALS | Cloud, si procede | Ruta privada de credenciales; preferir ADC/identidad federada |
| CURSOR_SIGNING_KEY | Ambientes con el repositorio activo | Secreto aleatorio de al menos 32 bytes. Usar la misma clave entre procesos de un ambiente. |

El registro de IDs cloud está versionado en `config/firebase-projects.json` y permanece vacío hasta J3. Un mismo ID no puede representar dos ambientes. No usar sufijos de colección como sustituto de proyectos independientes.

## Diferencias y transición

Local/test usan credenciales anónimas de transporte y Auth Emulator; no son credenciales válidas en Firebase cloud. Cloud necesitará credenciales del ambiente correspondiente y tokens verificados del proyecto correcto. El servicio todavía no implementa autenticación de solicitudes: esa tarea es J4.

Las reglas locales deniegan todas las lecturas/escrituras de clientes. Admin puede escribir en el emulador porque omite Rules; por eso las pruebas de propiedad de API y de Rules deberán mantenerse separadas. Estas reglas de arranque no se desplegarán a los ambientes cloud.

Los emuladores no acreditan disponibilidad de índices cloud, permisos IAM ni cuotas reales. Staging comprobará estos aspectos después de G2 y la creación autorizada de proyectos en J3. Producción académica tendrá semillas explícitas sintéticas, nunca se copiarán datos reales del Firebase original.

## Revisión y promoción

El flujo futuro develop → staging → main se propone en CONTRIBUTING. Este PR se revisa contra main, que es el flujo vigente. No se han creado ni protegido ramas compartidas nuevas. Aplicar el nuevo flujo después de aprobación de Denise y registrar cada promoción mediante PR.
