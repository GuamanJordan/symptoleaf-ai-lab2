# Entornos de SymptoLeaf-AI

El CRUD con autenticación, las reglas de Firestore, las semillas y CI están integrados en `main` y se verifican con emuladores. Los tres proyectos cloud todavía no se han registrado ni recibido despliegues. Su preparación se sigue en el [issue #39](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/39).

## Matriz y responsables

| Entorno | APP_ENV | Rama/contexto | Auth y Firestore | Responsable | Estado |
|---|---|---|---|---|---|
| Local | local | Rama de cada autor | Emuladores, proyecto demo | Cada integrante | API y semillas verificadas con datos sintéticos |
| Pruebas | test | Revisión local y GitHub Actions | Emuladores efímeros | Jordan y Denise | CI en main y PR, verificación completa con `npm run verify` |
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
| SEED_PASSWORD_A, SEED_PASSWORD_B y SEED_PASSWORD_C | Cuando se ejecutan las semillas | Contraseñas configuradas en el entorno o en un archivo privado `.env.seeds` |

El registro de IDs cloud está versionado en `config/firebase-projects.json` y permanece vacío hasta J3. Un mismo ID no puede representar dos ambientes. No usar sufijos de colección como sustituto de proyectos independientes.

## Diferencias y transición

Local/test usan credenciales anónimas de transporte y Auth Emulator. La API ya verifica el token y obtiene el UID para aplicar la propiedad de cada diagnóstico. En cloud se necesitan credenciales y tokens del proyecto correspondiente.

Los emuladores cargan `firestore.rules`. Las reglas permiten lecturas propias y bloquean escrituras directas de clientes. Como Firebase Admin omite las reglas, CI ejecuta por separado las pruebas de autorización de la API y las pruebas de Rules con el SDK cliente.

Los emuladores no acreditan disponibilidad de índices cloud, permisos IAM ni cuotas reales. Staging comprobará estos aspectos después de G2 y la creación autorizada de proyectos en J3. Producción académica tendrá semillas explícitas sintéticas, nunca se copiarán datos reales del Firebase original.

## Revisión y promoción

El flujo vigente integra cambios mediante PR revisados hacia `main`. La integración continua ya ejecuta la verificación sobre los PR y los cambios a `main` y está preparada para `develop` y `staging`. El registro de proyectos e índices y las promociones cloud quedan en J3/J5. La primera tarea es iniciar sesión con la cuenta Firebase autorizada y registrar los proyectos antes de preparar el primer destino compartido.
