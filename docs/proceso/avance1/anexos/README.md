# Anexos del informe de Avance 1

Evidencias de SymptoLeaf-AI, Grupo 3. Verificación técnica de `main` en el commit [`89cfa3a`](https://github.com/GuamanJordan/symptoleaf-ai-lab2/commit/89cfa3aa7148e18e31893de530db0f473d792a80). Las capturas muestran únicamente datos sintéticos y servicios en emuladores.

## Anexo A

### Protección de main y resolución de conflictos

La API de GitHub informó una aprobación obligatoria y la invalidación de aprobaciones anteriores cuando se agrega un cambio al PR:

```text
aprobaciones_requeridas: 1
invalidar_aprobaciones_anteriores: true
```

Fuente: [reglas de la rama main](https://github.com/GuamanJordan/symptoleaf-ai-lab2/settings/branches), visibles para quien tenga acceso a la configuración. En el [PR #30](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/30#issuecomment-7332979891) consta la resolución de los conflictos en `.env.example` y `backend/README.md` en el [commit `49de603`](https://github.com/GuamanJordan/symptoleaf-ai-lab2/commit/49de6036a8cd6a6ffddce096aa356fd584d26976). Quedan pendientes las capturas de la configuración de main y de la herramienta de tres paneles del IDE.

La protección de `main` exige que otra persona revise los cambios antes de integrarlos. En el PR se puede seguir cómo se resolvieron los conflictos. Falta la captura para mostrar qué herramienta del IDE se utilizó.

## Anexo B

### Verificación reproducible y dependencias

La [ejecución de GitHub Actions en main](https://github.com/GuamanJordan/symptoleaf-ai-lab2/actions/runs/46798628305) terminó correctamente con `npm run verify`. Pasaron pip check, Ruff, 188 pruebas unitarias, 17 con los emuladores de Auth y Firestore y 5 de Security Rules. El [workflow](https://github.com/GuamanJordan/symptoleaf-ai-lab2/blob/89cfa3aa7148e18e31893de530db0f473d792a80/.github/workflows/avance1-verify.yml) instala las dependencias fijadas antes de ejecutar la suite.

La consulta local `python -m pip show fastapi starlette` informó **FastAPI 0.165.0** como dependencia directa y **Starlette 1.10.0** como dependencia de FastAPI.

La ejecución en GitHub sirve de referencia para comparar lo que pasa en una rama con lo que ya funciona en `main`. La relación entre FastAPI y Starlette explica por qué conviene revisar ambas versiones al actualizar FastAPI.

## Anexo C

### Swagger UI y respuestas observadas

![Rutas de diagnósticos en Swagger UI](swagger-endpoints.png)

La captura muestra las rutas agrupadas en Swagger. Así se puede elegir una operación y probarla por separado, desde el alta hasta la baja lógica.

| Caso ejecutado en Swagger | Esperado | Obtenido | Evidencia |
|---|---:|---:|---|
| Alta con datos válidos | 201 | 201 | [Respuesta y encabezado Location](swagger-201.png) |
| Alta con planta vacía | 400 | 400 | [Respuesta de validación](swagger-400.png) |
| Consulta por UUID inexistente | 404 | 404 | [Respuesta de recurso inexistente](swagger-404.png) |
| Segunda baja del mismo diagnóstico | 409 | 409 | [Respuesta de conflicto](swagger-409.png) |

La tabla muestra que cada caso devolvió el código previsto. Con esos códigos el cliente puede confirmar el alta, señalar qué entrada debe corregirse o avisar que el diagnóstico falta o ya está dado de baja. Las [pruebas HTTP con emuladores](https://github.com/GuamanJordan/symptoleaf-ai-lab2/blob/89cfa3aa7148e18e31893de530db0f473d792a80/backend/tests/test_diagnostic_api_emulator.py) también cubren autenticación, aislamiento entre cuentas, paginación y baja concurrente.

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
