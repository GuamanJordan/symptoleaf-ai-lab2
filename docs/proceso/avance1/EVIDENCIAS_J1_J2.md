# Evidencias del primer aporte de Jordan (J1/J2)

**Fecha local:** 30 de noviembre de 2026, America/Guayaquil. **Issue:** [#22](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/22). **Autor:** GuamanJordan. **Revisión humana solicitada:** DeniseRea, G1. Estas comprobaciones no sustituyen su aprobación.

## Herramientas verificadas e instalación

| Herramienta | Versión comprobada | Acción |
|---|---|---|
| Git | 2.56.0.windows.1 | Reutilizada |
| GitHub CLI | 2.102.0 | Reutilizada, cuenta GuamanJordan |
| Python | 3.12.10 | Entorno virtual .venv creado para el repositorio |
| Node seleccionado | 24.22.3 | Runtime portable existente; no se sustituyó Node global |
| Node global | 26.7.0 | No usado para validar Firebase por incompatibilidad de superstatic |
| npm | 11.19.0 | Reutilizado para instalar desde package-lock |
| Java | Temurin 21.0.12.1 | Reutilizada |
| Firebase CLI | 15.37.0 | Instalada localmente en node_modules |
| Firestore Emulator | 1.22.0 | Instalado en caché local; no se versiona el binario |
| pip-tools | 7.7.0 | Instalado en .venv; generación de locks |

Firebase CLI no estaba disponible en PATH; se instaló como herramienta local. No fue necesario instalar gcloud, Flutter ni Docker para J1/J2.

La selección de Node 24 fue para los procesos de este proyecto. Las instrucciones generales requieren Node 24 LTS o 22 en PATH; el runtime portable usado por Codex no es una ruta que los compañeros deban reproducir.

## Dependencias directas y compatibilidad

FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic Settings 2.16.3 y Firebase Admin 7.8.0. Herramientas: pytest 9.2.0, Ruff 0.17.6, HTTPX 0.28.1 y pip-tools 7.7.0. Los .txt y package-lock fijan también transitivas.

El resolutor detectó que Firebase Admin exige HTTPX 0.28.1, por lo que se utilizó esa versión en pruebas en lugar de 0.29.0. No se forzó una instalación incompatible. pip check termina sin requisitos rotos.

## Comprobaciones iniciales de J1/J2

| Comprobación | Resultado |
|---|---|
| pip check | No broken requirements found |
| Ruff | All checks passed |
| pytest sin emuladores | 33 passed, 1 deselected |
| pytest con emuladores | 1 passed, 33 deselected |
| Total | 34 pruebas correctas en los dos grupos |
| SDK Firebase local | Inicialización con credenciales anónimas; liberación al terminar |
| API | /health devuelve ok; /docs y OpenAPI responden; el CRUD sigue ausente |
| Destinos | Rechazo de ID cloud en local, hosts externos, mezcla de proyectos y cloud no registrado |
| Auth Emulator | Cuenta sintética transitoria y verificación real del ID token |
| Firestore Emulator | Escritura/lectura de una sonda sintética mediante Admin |
| Rules de arranque | Lectura del cliente autenticado denegada (403) |
| Limpieza local | Cuenta y sonda eliminadas; Auth/Firestore detenidos por emulators:exec |

Comando común para revisión: `npm run verify`, con Node compatible y el entorno virtual instalado. `npm run verify:unit` ejecuta únicamente el grupo sin emuladores. Ver [backend/README.md](../../../backend/README.md).

Starlette emite una advertencia de deprecación sobre su TestClient con HTTPX; las pruebas pasan. HTTPX se conserva por la dependencia de Firebase Admin. La advertencia no es un resultado de error de la aplicación.

## Incidencia de instalación resuelta

La descarga automática del JAR oficial se interrumpió por una conexión de red terminada. Se reanudó la descarga del mismo artefacto oficial y se comprobaron 136707194 bytes y SHA-256 `9b6498b7f62714d67f48f59b3818883cd682dbcd46b9f59511de81c97bb5166c`, publicados en downloadableEmulatorInfo.json de Firebase CLI 15.37.0. Solo después se copió a la caché de emuladores. No se modificó el código de Firebase CLI ni se desactivaron verificaciones.

## Reproducción desde clon limpio

El 1 de diciembre de 2026 se verificó el commit `0dd77449bfdb72ef7b72c1bc93a7f7ba9bb57eba` en un clon local independiente, sin cambios de trabajo. Se creó otro entorno virtual, se instalaron los .txt fijados y se ejecutó `npm ci` para crear node_modules de nuevo. Después se ejecutó `npm run verify` con Node 24: pip check y Ruff correctos, 33 pruebas unitarias y una prueba de emuladores correctas; salida final 0 y árbol Git limpio. Solo se reutilizaron las cachés normales de descargas y del JAR oficial verificado, no los entornos instalados del repositorio de desarrollo.

La ampliación documental inicial y la integración D1 de Denise no cambiaron los archivos ejecutables de ese commit. La corrección posterior de configuración G1 se verifica por separado en la sección siguiente.

## Correcciones solicitadas por Denise en G1 (1 de diciembre de 2026)

La revisión detectó que urlsplit separaba delimitadores vacíos y permitía conservar destinos originales mal formados. Se sustituyó ese análisis por validación de la cadena completa host:puerto, puerto ASCII 1–65535 y comprobación de IP loopback. Se rechazan query/fragment vacíos, credenciales, controles, espacios, rutas y puertos inválidos. IPv6 loopback permanece admitido entre corchetes, sin modificar su representación.

Las pruebas cubren ambos parámetros (Firestore y Auth), incluidos los tres casos reportados: `127.0.0.1:8080?`, `127.0.0.1:8080#` y `@127.0.0.1:8080`. También verifican localhost/IPv4/IPv6 válidos y límites de puerto.

El contrato HTTP ahora diferencia explícitamente token ausente/inválido/expirado/de otro proyecto (401) de diagnóstico inexistente o ajeno con autenticación válida (404). La autenticación se comprueba primero. Se trata de una aclaración del contrato J4, no de implementación anticipada del CRUD.

Resultado de `npm run verify` para esta corrección: pip check y Ruff correctos, **102 pruebas unitarias correctas y una prueba integrada de Auth/Firestore Emulator correcta (103 en total)**, salida 0. Esta ejecución corresponde al nuevo código y se realizó en el repositorio de trabajo; la prueba de clon limpio anterior documenta expresamente la versión inicial.

## Revisión del aporte D1 de Denise

Se revisó el [PR #24](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/24) sobre el commit a53737cb07e347e26a7b0d5e0961d4c72f057719: modelo/propiedad, campos del ER, baja lógica y trazabilidad de once historias a ocho agrupaciones. Sus doce enlaces relativos de DECISIONES.md se resolvieron y el cambio de enlace del plan maestro apunta al nuevo documento. No se encontraron diferencias bloqueantes con el contrato G1.

Por instrucción expresa de Jordan se registró aprobación desde GuamanJordan y se integró por squash. La aprobación es solo de D1 y permite continuar su modelo/DTO; Denise todavía debe revisar el aporte J1/J2 de Jordan antes de su integración.

## Límites de la evidencia

No se han creado proyectos Firebase cloud, ramas compartidas develop/staging, índices definitivos, semillas del avance ni el CRUD. La sonda local de conexión no es una semilla del producto. La prueba de Rules restrictivas no acredita la futura política de propiedad de Denise; esa suite y la aceptación cloud se realizarán en sus fases respectivas.

El contrato de integración y el flujo de ramas siguen sujetos a aprobación G1 de Denise antes de integrar el repositorio o activar el flujo compartido.
