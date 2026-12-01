# Backend: preparación J1/J2

Backend FastAPI con configuración por ambiente, Firebase Emulator Suite y persistencia de diagnósticos preparada para el servicio de J4. Las rutas disponibles son `/health`, `/docs` y `/openapi.json`. Health comprueba la disponibilidad del proceso.

## Instalar herramientas

Requiere Python 3.12, Node 24 LTS (también se admite 22), npm 10 o superior, Java 21, Git y un IDE. La dependencia superstatic de Firebase CLI no admite Node 26; seleccionar Node 24 antes de ejecutar npm. `.nvmrc` documenta la versión mayor; si se utiliza un gestor compatible, ejecutar `nvm use 24`. No es obligatorio instalar un gestor de versiones.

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
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Abrir http://127.0.0.1:8000/docs, http://127.0.0.1:8000/health y http://127.0.0.1:4000. Detener cada terminal con Ctrl+C. No se ha habilitado un puerto de API público.

No hace falta crear `.env` para local: los valores predeterminados apuntan al proyecto `demo-symptoleaf-g3` y a loopback. Para configurar explícitamente, copiar `.env.example` a `.env` en la raíz y conservarlo fuera de Git. Las variables del proceso tienen precedencia sobre `.env`.

## Comportamiento de la configuración

- `local` y `test`: solo IDs `demo-`, Auth/Firestore emulados y credenciales anónimas de transporte. Se rechazan claves cloud y hosts que no sean loopback. El formato completo debe ser `localhost:puerto`, `127.0.0.1:puerto` u otra IP loopback válida, con IPv6 entre corchetes (por ejemplo, `[::1]:8080`); puerto ASCII entre 1 y 65535. No se admiten credenciales, espacios, controles, rutas ni delimitadores `?`/`#`, aunque su componente esté vacío.
- `dev`, `staging` y `prod`: requieren un ID previamente registrado en `config/firebase-projects.json`, distinto entre ambientes y coincidente con las variables de proyecto. Se rechaza cualquier host de emulador.
- El registro tiene valores `null`: el arranque cloud queda bloqueado hasta J3. No sustituirlos por IDs inventados ni reutilizar el Firebase original.
- La inicialización del SDK ocurre en el lifespan de la aplicación y se libera al terminar. No descubre credenciales cloud en local/test.
- El proceso sirve un solo ambiente; no ejecutar varias configuraciones Firebase distintas dentro del mismo proceso. Los procesos de CI/worktrees deben tener puertos separados si corren simultáneamente.

`config/firestore.bootstrap.rules` fue el punto de arranque local inicial. Las reglas definitivas residen en [firestore.rules](../firestore.rules) y son las que carga [firebase.json](../firebase.json) en los emuladores.

## Qué verifica npm run verify

1. `pip check` sobre el entorno virtual.
2. Ruff sobre backend.
3. pytest sin marca emulator: destinos, aislamiento, ciclo de vida y OpenAPI.
4. Firebase CLI inicia Auth/Firestore con proyecto demo y ejecuta pytest marcado emulator.
5. Una prueba crea una cuenta sintética transitoria en Auth Emulator, verifica su token, escribe/lee con Admin en Firestore Emulator y comprueba que una lectura cliente es denegada por las reglas restrictivas sobre rutas no previstas. Elimina solo esos datos locales.
6. La suite independiente de Security Rules (`npm run test:rules`, también ejecutada dentro de `npm run verify`) usa `@firebase/rules-unit-testing` y el SDK cliente de Firebase contra el emulador para verificar lecturas propias y ajenas de `users`, `diagnostics` y `diagnostics/{id}/chats`, rechazo de escrituras directas del cliente y rechazo de rutas desconocidas; al terminar, la CLI detiene los emuladores.

Las pruebas de API con Firebase Admin y las de Rules con SDK cliente permanecen separadas, ya que Admin omite las Security Rules. Los índices deberán verificarse además en staging durante J3/J5.

El script normaliza su entorno de prueba a IDs demo y elimina credenciales de servicio de sus procesos hijos; no ejecuta despliegues. Si falta una dependencia o un emulador no arranca, devuelve error. Los logs y las carpetas de herramientas no se versionan.

## Dependencias fijadas

`requirements.in` y `requirements-dev.in` contienen dependencias directas. Sus `.txt`, generados con pip-tools, fijan también las transitivas. `package-lock.json` fija las herramientas Node. Usar `npm ci` y los `.txt` desde un clon limpio; no instalar versiones `latest` durante la revisión.

Para actualizar deliberadamente dependencias, desde la raíz y con el entorno preparado:

```powershell
.\.venv\Scripts\pip-compile.exe --resolver=backtracking --strip-extras --no-emit-index-url --no-emit-trusted-host --output-file backend/requirements.txt backend/requirements.in
.\.venv\Scripts\pip-compile.exe --resolver=backtracking --strip-extras --no-emit-index-url --no-emit-trusted-host --output-file backend/requirements-dev.txt backend/requirements-dev.in
```

Revisar el diff y repetir la verificación. No regenerar los locks como paso rutinario de ejecución. Firebase Admin 7.8.0 exige HTTPX 0.28.1; se fija la misma versión para las pruebas.

## Próxima integración

Consultar [el contrato G1](../docs/proceso/avance1/CONTRATO_G1.md) y [los ambientes](../docs/proceso/ENTORNOS.md) para la integración del servicio de J4.

## Repositorio de diagnósticos e índices

`FirestoreDiagnosticRepository` recibe la instancia Firebase de la aplicación y una clave de firma inyectada. El servicio puede usar `run_transaction` para leer con `get_owned` y guardar con `save` en la misma transacción. La paginación consulta por UID y estado opcional en Firestore, aplica el orden descendente por fecha e ID y toma el siguiente cursor de la última fila de la página. El cursor liga el UUID de esa fila al UID y filtro mediante HMAC-SHA256. El adaptador comprueba el formato y la firma antes de leer el documento de referencia.

Al conectar el repositorio en J4, cargar `CURSOR_SIGNING_KEY` como secreto de configuración. Usar un valor aleatorio de al menos 32 bytes y compartirlo entre los procesos del mismo ambiente para que puedan continuar la misma paginación. Pasar `settings.cursor_signing_key.get_secret_value()` como argumento `cursor_signing_key` del adaptador. Tras rotar la clave, el cliente debe volver a la primera página.

Ejecutar `npm run verify` para comprobar la persistencia en el emulador. Los dos [índices compuestos](../firestore.indexes.json) cubren las variantes con y sin filtro de estado. Firestore incorpora `__name__` en la misma dirección que `created_at`. [Orden final de los índices](https://firebase.google.com/docs/firestore/query-data/index-overview#default_ordering_and_the__name___field)

Después de la aprobación correspondiente en G2 y con el proyecto de staging registrado, comprobar los índices de `diagnostics` en la consola o listar sus especificaciones con la CLI de Google Cloud.

```bash
gcloud firestore indexes composite list --project="$STAGING_PROJECT_ID" --database='(default)' --format=json
```

Confirmar que figuren los dos índices en estado `READY`. Ejecutar en staging las consultas de un UID sintético con y sin filtro de estado, con un límite que produzca varias páginas. Verificar el desempate por ID cuando coincidan las fechas y que el recorrido excluya diagnósticos de otra cuenta. Guardar proyecto, commit y resultado de ambas consultas. [Referencia del comando](https://docs.cloud.google.com/sdk/gcloud/reference/firestore/indexes/composite/list)
