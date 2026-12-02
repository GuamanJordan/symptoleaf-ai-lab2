# Backend de SymptoLeaf-AI

Backend FastAPI con configuración por ambiente y CRUD de diagnósticos en Firestore. Swagger está en `/docs`. La ruta `/health` comprueba la disponibilidad del proceso.

## Instalar herramientas

Requiere Python 3.12, Node 24 LTS desde 24.12.0, npm 10 o superior, Java 21, Git y un IDE. Las dependencias de Firebase usadas por las pruebas de reglas requieren como mínimo Node 24.12.0. Si usas nvm, ejecuta `nvm install` y `nvm use` desde la raíz para seleccionar el mínimo indicado en `.nvmrc`.

Primero comprobar `python --version`, `node --version`, `npm --version`, `java -version`, `git --version` y `gh --version`. Buscar instalaciones existentes antes de instalar. Si falta Python, Node o Java, instalar la versión indicada desde su distribuidor oficial, preferiblemente para el usuario. Firebase CLI se instala localmente con npm, no requiere instalación global ni `firebase login` para los emuladores.

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm ci
npm run verify
```

En Linux/macOS sustituir el ejecutable del entorno virtual por `.venv/bin/python`. El comando npm de verificación detecta esa diferencia automáticamente. Si solo se quiere lint/configuración sin arrancar Java: `npm run verify:unit`.

La instalación inicial de emuladores necesita internet para descargar el componente oficial Firestore y la interfaz. No utiliza proyectos cloud. No se necesitan Docker, Flutter ni gcloud para este primer PR.

## Ejecutar la aplicación

En una terminal desde la raíz:

```powershell
npm run emulators
```

En otra terminal, también desde la raíz:

```powershell
$env:CURSOR_SIGNING_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Abrir http://127.0.0.1:8000/docs, http://127.0.0.1:8000/health y http://127.0.0.1:4000. Detener cada terminal con Ctrl+C. No se ha habilitado un puerto de API público.

Los valores locales apuntan al proyecto `demo-symptoleaf-g3` y a loopback. Para conservar la clave de firma entre reinicios, guardar `CURSOR_SIGNING_KEY` en el `.env` privado de la raíz en lugar de generarla en cada arranque. Las variables del proceso tienen precedencia. Sin clave, las rutas autenticadas de diagnósticos devuelven 503.

Para probar desde Swagger, autorizar con un ID token del Auth Emulator. El alta requiere que exista el perfil `users/{uid}` de esa cuenta en Firestore. La suite integrada crea y retira sus perfiles sintéticos de prueba. La carga reproducible de datos de demostración corresponde a D5.

`GET /api/diagnosticos` lista los diagnósticos activos por defecto. Usar `estado=BAJA` para ver los dados de baja o `estado=TODOS` para incluir ambos estados. El cursor corresponde al filtro con el que se emitió.

## Comportamiento de la configuración

- `local` y `test`: solo IDs `demo-`, Auth/Firestore emulados y credenciales anónimas de transporte. Se rechazan claves cloud y hosts que no sean loopback. El formato completo debe ser `localhost:puerto`, `127.0.0.1:puerto` u otra IP loopback válida, con IPv6 entre corchetes (por ejemplo, `[::1]:8080`); puerto ASCII entre 1 y 65535. No se admiten credenciales, espacios, controles, rutas ni delimitadores `?`/`#`, aunque su componente esté vacío.
- `dev`, `staging` y `prod`: requieren un ID previamente registrado en `config/firebase-projects.json`, distinto entre ambientes y coincidente con las variables de proyecto. Se rechaza cualquier host de emulador.
- El registro tiene valores `null`: el arranque cloud queda bloqueado hasta J3. No sustituirlos por IDs inventados ni reutilizar el Firebase original.
- La inicialización del SDK ocurre en el lifespan de la aplicación y se libera al terminar. No descubre credenciales cloud en local/test.
- El proceso sirve un solo ambiente; no ejecutar varias configuraciones Firebase distintas dentro del mismo proceso. Los procesos de CI/worktrees deben tener puertos separados si corren simultáneamente.

Las reglas D4 residen en [firestore.rules](../firestore.rules) y [firebase.json](../firebase.json) las carga en los emuladores. La API usa Admin SDK y verifica el propietario en su propia capa de servicio. El despliegue de las reglas corresponde a la fase de ambientes.

## Qué verifica npm run verify

1. `pip check` sobre el entorno virtual.
2. Ruff sobre backend.
3. pytest sin marca emulator: destinos, aislamiento, ciclo de vida y OpenAPI.
4. Firebase CLI inicia Auth/Firestore con proyecto demo y ejecuta pytest marcado emulator.
5. Una prueba crea una cuenta sintética transitoria en Auth Emulator, verifica su token, escribe/lee con Admin en Firestore Emulator y comprueba que una lectura cliente es denegada por las reglas restrictivas sobre rutas no previstas. Elimina solo esos datos locales.
6. Las pruebas del CRUD usan tokens reales de Auth Emulator y el repositorio Firestore. Verifican perfiles, aislamiento entre usuarios, paginación firmada y dos bajas simultáneas con respuestas 200 y 409.
7. La suite independiente de Security Rules (`npm run test:rules`, también ejecutada dentro de `npm run verify`) usa `@firebase/rules-unit-testing` y el SDK cliente de Firebase contra el emulador para verificar lecturas propias y ajenas de `users`, `diagnostics` y `diagnostics/{id}/chats`, rechazo de escrituras directas del cliente y rechazo de rutas desconocidas. Al terminar, la CLI detiene los emuladores.

Las pruebas de API con Firebase Admin y las de Rules con SDK cliente permanecen separadas, ya que Admin omite las Security Rules. Los índices deberán verificarse además en staging durante J3/J5.

El script normaliza su entorno de prueba a IDs demo y elimina credenciales de servicio de sus procesos hijos; no ejecuta despliegues. Si falta una dependencia o un emulador no arranca, devuelve error. Los logs y las carpetas de herramientas no se versionan.

GitHub Actions ejecuta este mismo comando en los PR y los pushes a `main`, `develop` y `staging`. La tarea «Backend y reglas en emuladores» usa un proyecto demo y ejecuta las pruebas sin credenciales cloud.

## Dependencias fijadas

`requirements.in` y `requirements-dev.in` contienen dependencias directas. Sus `.txt`, generados con pip-tools, fijan también las transitivas. `package-lock.json` fija las herramientas Node. Usar `npm ci` y los `.txt` desde un clon limpio; no instalar versiones `latest` durante la revisión.

Para actualizar deliberadamente dependencias, desde la raíz y con el entorno preparado:

```powershell
.\.venv\Scripts\pip-compile.exe --resolver=backtracking --strip-extras --no-emit-index-url --no-emit-trusted-host --output-file backend/requirements.txt backend/requirements.in
.\.venv\Scripts\pip-compile.exe --resolver=backtracking --strip-extras --no-emit-index-url --no-emit-trusted-host --output-file backend/requirements-dev.txt backend/requirements-dev.in
```

Revisar el diff y repetir la verificación. No regenerar los locks como paso rutinario de ejecución. Firebase Admin 7.8.0 exige HTTPX 0.28.1; se fija la misma versión para las pruebas.

## Repositorio de diagnósticos e índices

`FirestoreDiagnosticRepository` recibe la instancia Firebase de la aplicación y una clave de firma inyectada. El servicio puede usar `run_transaction` para leer con `get_owned` y guardar con `save` en la misma transacción. La paginación consulta por UID y estado opcional en Firestore, aplica el orden descendente por fecha e ID y toma el siguiente cursor de la última fila de la página. El cursor liga el UUID de esa fila al UID y filtro mediante HMAC-SHA256. El adaptador comprueba el formato y la firma antes de leer el documento de referencia.

Cargar `CURSOR_SIGNING_KEY` como secreto de configuración. Usar un valor aleatorio de al menos 32 bytes y compartirlo entre los procesos del mismo ambiente para que puedan continuar la misma paginación. Tras rotar la clave, el cliente debe volver a la primera página.

Ejecutar `npm run verify` para comprobar la persistencia en el emulador. Los dos [índices compuestos](../firestore.indexes.json) cubren las variantes con y sin filtro de estado. Firestore incorpora `__name__` en la misma dirección que `created_at`. [Orden final de los índices](https://firebase.google.com/docs/firestore/query-data/index-overview#default_ordering_and_the__name___field)

Después de la aprobación correspondiente en G2 y con el proyecto de staging registrado, comprobar los índices de `diagnostics` en la consola o listar sus especificaciones con la CLI de Google Cloud.

```bash
gcloud firestore indexes composite list --project="$STAGING_PROJECT_ID" --database='(default)' --format=json
```

Confirmar que figuren los dos índices en estado `READY`. Ejecutar en staging las consultas de un UID sintético con y sin filtro de estado, con un límite que produzca varias páginas. Verificar el desempate por ID cuando coincidan las fechas y que el recorrido excluya diagnósticos de otra cuenta. Guardar proyecto, commit y resultado de ambas consultas. [Referencia del comando](https://docs.cloud.google.com/sdk/gcloud/reference/firestore/indexes/composite/list)

## Semillas sintéticas reproducibles (D5)

El cargador idempotente [app/seeds](app/seeds/avance1.py) siembra las tres cuentas ficticias `A`, `B` y `C` (`@example.com`) definidas en [semillas_avance1.json](app/seeds/semillas_avance1.json), sus perfiles en `users/{uid}` y tres diagnósticos para `A` y tres para `B` (`C` permanece sin diagnósticos, con `is_synthetic=true` y `dataset_id="avance1-v1"`). Los UID y UUID de diagnóstico se derivan de forma reproducible por ambiente y proyecto.

Las contraseñas privadas (`SEED_PASSWORD_A`, `SEED_PASSWORD_B`, `SEED_PASSWORD_C`) se leen desde variables de entorno o desde `.env.seeds` en la raíz (ignorado por Git y separado de `.env` para no introducir claves extra en `Settings`). Nunca se imprimen en salida ni en logs.

Con emuladores en marcha (o apuntando a un ambiente cloud registrado tras G2/J3):

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m app.seeds --dry-run
.\.venv\Scripts\python.exe -m app.seeds
```

Para `APP_ENV=prod`, el script rechaza cualquier ejecución que no incluya `--synthetic-mode`. Ante documentos existentes que difieran de la fixture, registra el conflicto y no sobrescribe datos.
Si hay un conflicto de UID o correo en Auth, omite el perfil y los diagnósticos de esa cuenta y continúa con las demás. El reporte, incluido el de `--dry-run`, contabiliza esas omisiones en `profiles.skipped` y `diagnostics.skipped`.
