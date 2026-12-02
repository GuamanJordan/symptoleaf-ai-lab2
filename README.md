# SymptoLeaf-AI — Laboratorio del proceso del equipo

Repositorio académico del laboratorio de Construcción y Evolución de Software, NRC 36848.

El equipo está integrado por Jordan Guaman, Denise Rea y Mesias Mariscal. El proyecto base es SymptoLeaf-AI, una aplicación de diagnóstico de enfermedades en plantas.

El equipo organiza el trabajo en GitHub Projects. Cada cambio se desarrolla en una rama vinculada a un issue y se integra mediante un pull request revisado.

## Equipo y colaboración

| Integrante | GitHub | Rol en Sprint 1 |
|---|---|---|
| Jordan Guaman | @GuamanJordan | Calidad y DevOps |
| Denise Rea | @DeniseRea | Analista |
| Mesias Mariscal | @AMVMesias | Líder |

Jordan administra el repositorio y el Project, crea y asigna issues y acepta los PR de Denise y Mesias. En el reparto actualizado, Denise revisa el PR de colaboración de Jordan y Jordan lo fusiona tras la aprobación. Para modelado y proceso, Denise revisa y Jordan aprueba y fusiona. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) para el flujo con Git y GitHub CLI.

## Documentación del curso

Consulta [inicio](docs/01-inicio/), [requisitos](docs/02-requisitos/), [modelado](docs/03-modelado/), [diagrama editable de Tarea 3](docs/03-modelado/Tarea_NRC36848_Grupo03_SymptoLeaf_Diagrama.drawio) y [proceso del equipo](docs/proceso/PROCESO.md), incorporados mediante pull requests del equipo.

## Plan del Avance 1

El [plan maestro](docs/proceso/avance1/README.md) reúne el alcance del CRUD FastAPI/Firestore, ambientes Firebase vinculados a ramas, instalación de herramientas, datos sintéticos y puntos de aprobación. Las guías de [GuamanJordan](docs/proceso/avance1/GuamanJordan.md), [DeniseRea](docs/proceso/avance1/DeniseRea.md) y [AMVMesias](docs/proceso/avance1/AMVMesias.md) detallan tareas, entregables y a quién esperar para aprobar cada aporte. Su publicación es documental; no ejecuta el plan técnico ni sustituye revisiones reales.

El plan recibió aprobación G0 en el [PR #21](https://github.com/GuamanJordan/symptoleaf-ai-lab2/pull/21). En `main` ya están el CRUD de diagnósticos con autenticación, las reglas de Firestore, las semillas sintéticas y la verificación en GitHub Actions. El [README del backend](backend/README.md) describe la instalación y ejecución. `npm run verify` es el equivalente de verificación adoptado para el taller y Swagger está en `/docs`.

La [matriz de entornos](docs/proceso/ENTORNOS.md) distingue lo que ya funciona con emuladores de los proyectos cloud, que siguen pendientes en el [issue #39](https://github.com/GuamanJordan/symptoleaf-ai-lab2/issues/39). Los [anexos del informe](docs/proceso/avance1/anexos/README.md) reúnen las pruebas y sus resultados.

## Flujo de trabajo

- Organizar tareas e iteraciones en GitHub Projects.
- Vincular cada rama y pull request con un issue.
- Usar la [plantilla de pull request](.github/pull_request_template.md) y solicitar revisión de otro integrante.
- Consultar la [guía de configuración del Project](docs/01-inicio/github-project.md).
