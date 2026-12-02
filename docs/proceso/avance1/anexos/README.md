# Anexos del informe de Avance 1

Evidencias de SymptoLeaf-AI, Grupo 3. Verificación técnica de `main` en el commit [`89cfa3a`](https://github.com/GuamanJordan/symptoleaf-ai-lab2/commit/89cfa3aa7148e18e31893de530db0f473d792a80). Las capturas muestran únicamente datos sintéticos y servicios en emuladores.

## Anexo A

### Protección de main y resolución de conflictos

La API de GitHub informó una aprobación obligatoria y la invalidación de aprobaciones anteriores cuando se agrega un cambio al PR:

```text
aprobaciones_requeridas: 1
invalidar_aprobaciones_anteriores: true
```

Evidencia: [extracto de la API de GitHub](proteccion-main-api.png) y [página de configuración de ramas](https://github.com/GuamanJordan/symptoleaf-ai-lab2/settings/branches), visible con acceso administrativo. En el [PR #30](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/30#issuecomment-7332979891) consta la resolución de los conflictos en `.env.example` y `backend/README.md` en el [commit `49de603`](https://github.com/GuamanJordan/symptoleaf-ai-lab2/commit/49de6036a8cd6a6ffddce096aa356fd584d26976). El extracto confirma la protección. Las capturas de la pantalla de configuración y del IDE todavía están pendientes.

La protección de `main` exige que otra persona revise los cambios antes de integrarlos. En el PR se puede seguir cómo se resolvieron los conflictos. Falta la captura para mostrar qué herramienta del IDE se utilizó.

#### Cómo repetir el conflicto en el IDE

Para preservar el historial real, se reprodujo el conflicto en una copia de trabajo separada. Desde un clon completo que pueda acceder al PR #30:

```powershell
git fetch origin refs/pull/30/head
git worktree add --detach ../conflicto-ide-avance1 37a68f0
git -C ../conflicto-ide-avance1 merge --no-commit 7c8a637
git -C ../conflicto-ide-avance1 diff --name-only --diff-filter=U
```

Git deja `.env.example` y `backend/README.md` en conflicto. Abrir esa carpeta en Android Studio o en otro IDE JetBrains. En **Git → Resolve Conflicts**, seleccionar el README y abrir **Merge**. El panel central es el resultado: conservar la guía del CRUD, las reglas D4, las semillas D5 y el requisito de Node 24.12. Para `.env.example`, conservar la nota de `CURSOR_SIGNING_KEY` y las variables de las tres contraseñas de semillas. Tomar la captura con los tres paneles visibles antes de pulsar **Apply**.

Tras resolver ambos archivos, comparar el resultado con `git diff 49de603 -- .env.example backend/README.md`. La captura documentará una reproducción del conflicto original. No hace falta subir ni fusionar la copia de práctica. [Guía de conflictos de JetBrains](https://www.jetbrains.com/help/idea/resolve-conflicts.html).

## Anexo B

### Verificación reproducible y dependencias

La [ejecución de GitHub Actions en main](https://github.com/GuamanJordan/symptoleaf-ai-lab2/actions/runs/46798628305) terminó correctamente con `npm run verify`. Pasaron pip check, Ruff, 188 pruebas unitarias, 17 con los emuladores de Auth y Firestore y 5 de Security Rules. El [workflow](https://github.com/GuamanJordan/symptoleaf-ai-lab2/blob/89cfa3aa7148e18e31893de530db0f473d792a80/.github/workflows/avance1-verify.yml) instala las dependencias fijadas antes de ejecutar la suite.

La [salida de la verificación en un clon limpio](verificacion-clon.png) muestra el mismo resultado al instalar las dependencias desde los archivos fijados y ejecutar `npm run verify` en `89cfa3a`.

La consulta local `python -m pip show fastapi starlette` informó **FastAPI 0.165.0** como dependencia directa y **Starlette 1.10.0** como dependencia de FastAPI.

```text
FastAPI 0.165.0         dependencia directa
└── Starlette 1.10.0  requerida por FastAPI
```

La ejecución en GitHub sirve de referencia para comparar lo que pasa en una rama con lo que ya funciona en `main`. La relación entre FastAPI y Starlette explica por qué conviene revisar ambas versiones al actualizar FastAPI.

## Anexo C

### Swagger UI y respuestas observadas

![Rutas de diagnósticos en Swagger UI](swagger-endpoints.png)

La captura muestra las rutas agrupadas en Swagger. Así se puede elegir una operación y probarla por separado, desde el alta hasta la baja lógica.

| Caso ejecutado en Swagger | Esperado | Obtenido | Evidencia |
|---|---:|---:|---|
| Listar los tres diagnósticos de la cuenta A | 200 | 200 | [Lista propia de A](swagger-lista-a.png) |
| Consultar el historial vacío de la cuenta C | 200 | 200 | [Lista vacía](swagger-historial-c.png) |
| Consulta por UUID inexistente | 404 | 404 | [Respuesta de recurso inexistente](swagger-404.png) |
| Cuenta B intenta consultar un diagnóstico de A | 404 | 404 | [Acceso ajeno](swagger-ajeno.png) |
| Alta con datos válidos | 201 | 201 | [Respuesta y encabezado Location](swagger-201.png) |
| Alta con planta vacía | 400 | 400 | [Respuesta de validación](swagger-400.png) |
| Alta con confianza fuera de 0–1 | 400 | 400 | [Rango rechazado](swagger-confianza.png) |
| Actualizar un diagnóstico activo | 200 | 200 | [Actualización](swagger-actualizacion.png) |
| Dar de baja por primera vez | 200 | 200 | [Estado BAJA](swagger-primera-baja.png) |
| Segunda baja del mismo diagnóstico | 409 | 409 | [Respuesta de conflicto](swagger-409.png) |
| Actualizar un diagnóstico dado de baja | 409 | 409 | [Actualización rechazada](swagger-actualizar-baja.png) |
| Listar sin token | 401 | 401 | [Respuesta no autenticada](swagger-sin-token.png) |

Los [12 resultados](resultados-swagger.json) se observaron en Swagger UI contra Auth y Firestore Emulator, sobre el commit `89cfa3a`. Los códigos permiten distinguir un alta exitosa, una entrada inválida, falta de autenticación y una transición rechazada. La misma respuesta 404 protege la existencia de un diagnóstico ajeno. Las [pruebas HTTP con emuladores](https://github.com/GuamanJordan/symptoleaf-ai-lab2/blob/89cfa3aa7148e18e31893de530db0f473d792a80/backend/tests/test_diagnostic_api_emulator.py) también verifican paginación y bajas simultáneas.

## Anexo D

### Persistencia, semillas y ambientes

En Auth y Firestore Emulator (proyecto `demo-symptoleaf-g3`), la carga de `avance1-v1` creó **3 cuentas, 3 perfiles y 6 diagnósticos**, con 0 conflictos. El conjunto asigna tres diagnósticos a A, tres a B y ninguno a C. La suite comprueba idempotencia, omisión tras conflictos en Auth y aislamiento entre cuentas. El [registro de ambientes](https://github.com/GuamanJordan/symptoleaf-ai-lab2/blob/89cfa3aa7148e18e31893de530db0f473d792a80/config/firebase-projects.json) todavía no tiene IDs para dev, staging y prod. El [issue #39](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/39) da seguimiento a su configuración y a la validación de índices cloud.

Las semillas dejan el mismo punto de partida para repetir la demostración y comprobar que cada cuenta ve sus propios registros. En staging queda por verificar la separación entre proyectos y el estado de los índices.

## Anexo E

### Trazabilidad de los aportes

| Entrega | Autor | Revisor | Integración |
|---|---|---|---|
| [PR #30: CRUD y autenticación](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/30) | GuamanJordan | DeniseRea | `223f3b3` |
| [PR #31: repositorio e índices](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/31) | DeniseRea | GuamanJordan | `ec56ef6` |
| [PR #34: reglas Firestore](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/34) | DeniseRea | GuamanJordan | `20f1fac` |
| [PR #35: semillas](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/35) | DeniseRea | GuamanJordan | `7c8a637` |
| [PR #38: integración continua](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/38) | GuamanJordan | DeniseRea | `89cfa3a` |

La tabla permite seguir cada aporte desde su autor hasta la revisión y el commit que entró en `main`. El [issue #36](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/36) registra la tarea de Mesías como asignada.
