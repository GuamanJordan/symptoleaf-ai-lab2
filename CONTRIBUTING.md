# Contribuir a SymptoLeaf-AI

1. Toma un issue asignado por Jordan y pásalo a En progreso. Mantén un máximo de dos issues simultáneos en ese estado.
2. Actualiza main con git pull --ff-only origin main. Crea una rama tipo/número-descripción, por ejemplo docs/12-inicio-y-requisitos.
3. Haz commits con el formato tipo: descripción en presente (#issue). Sube la rama con git push -u origin HEAD.
4. Abre el PR con gh pr create, base main y Closes #N. Pasa el issue a En revisión.
5. Solicita revisión a otro integrante. Jordan acepta y fusiona los PR de Denise y Mesias; Denise revisa y comenta el PR de modelado de Mesias. En el reparto actualizado del PR de colaboración de Jordan, Denise revisa y aprueba, y Jordan fusiona tras esa aprobación. El autor nunca aprueba su propio PR. La retrospectiva de Mesias la revisa, aprueba y fusiona Jordan.
6. Responde observaciones en el PR y sube nuevos commits. Repite la revisión si cambió el diff. Integra por squash y confirma el estado Hecho.
7. Cambia los documentos del curso mediante PR revisado. Desde la semana 5, registra las pruebas aplicables en el PR.

## Propuesta J1/J2 de ramas para el Avance 1

Hasta que Denise apruebe el PR J1/J2, siguen vigentes las ramas por issue dirigidas a main indicadas arriba. Esta propuesta no crea ni protege ramas remotas por sí sola.

Después de esa aprobación, Jordan preparará develop y staging desde main y propondrá/aplicará su protección con PR y aprobación ajena. Las ramas de trabajo nacerán de develop; una promoción revisada llevará cambios a staging y después a main. Mientras las ramas y protecciones no estén registradas, no se describirá ese flujo como activo.

Jordan solicita revisión a Denise para sus aportes; Denise y AMVMesias solicitan revisión a Jordan. Nadie aprueba su propio PR. Cualquier cambio posterior al review exige revisión actualizada; no fusionar ni desplegar mientras se espera aprobación. Se pueden adelantar tareas independientes en otra rama.

Cada PR técnico incluye el comando de verificación ejecutado y su resultado. Para J1/J2 usar `npm run verify` desde la raíz con herramientas/dependencias de [backend/README.md](backend/README.md). No declarar pruebas del futuro CRUD como ejecutadas por el solo arranque del esqueleto.

## Definición de terminado

- [ ] El PR enlaza un issue con Closes #N y cumple sus criterios de aceptación.
- [ ] La rama, los commits y el título del PR siguen las convenciones.
- [ ] La documentación afectada está actualizada, cuando aplica.
- [ ] Desde la semana 5, se ejecutaron y pasaron las pruebas aplicables.
- [ ] Otro integrante dejó un comentario y el responsable de aceptación aprobó el PR después de resolver los hilos.
- [ ] El cambio entró por squash y el issue vinculado quedó en Hecho.
