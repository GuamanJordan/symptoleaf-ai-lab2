# Guía de DeniseRea

**Estado:** pendiente de inicio técnico. **Rol:** datos, persistencia, Rules y calidad. **Revisor y aprobador:** GuamanJordan. Leer primero el [plan maestro](README.md).

## 1. Primera acción: revisar el plan

Revisa el PR documental de Jordan: confirma las equivalencias del Anexo F, alcance del CRUD, ambientes separados, datos sintéticos incluso en prod académico y reparto de responsabilidades. Deja observaciones o una aprobación explícita de GitHub sobre el último diff.

No apruebes en nombre de otro integrante. La aprobación G0 valida el documento; la implementación esperará una instrucción posterior de inicio de Jordan. Tus futuros PR deben ser aprobados por Jordan.

## 2. Tareas ordenadas

### D1. Decisiones, ER y trazabilidad

- Documentar DIAGNOSTICO y USUARIO del ER, aclarando que las relaciones Firestore no son claves foráneas SQL.
- Registrar las extensiones: estado, fecha de modificación, versión y metadatos sintéticos.
- Conciliar HU-01…HU-08 con HU1…HU11, RF y CU, conservando IDs y enlaces existentes.
- Mantener chat general, ONNX/Gemini y conversaciones fuera del CRUD de este avance.

**Entregar:** DECISIONES y tabla de equivalencias. **Revisión:** Jordan. **Esperar:** aprobación antes de tratar el modelo propuesto como contrato compartido.

### D2. Modelo y DTO

- Crear modelo de dominio y DTO de creación, actualización y respuesta según el maestro.
- Limpiar espacios y validar nombres, confianza finita 0–1, tamaños y URL HTTP/HTTPS.
- Rechazar atributos extra y campos protegidos. Convertir Timestamp a ISO 8601 UTC al responder.
- Acordar interfaz de repositorio con Jordan: lista propia con cursor, detalle, creación y operaciones transaccionales.

**Entregar:** DTO/modelo y pruebas de validación. **Revisión:** Jordan en G1. **Esperar:** aprobación antes de integrar cambios incompatibles. Puedes preparar fixtures locales de manera independiente.

### D3. Repositorio e índices

- Implementar adaptador Firestore inyectable, sin dependencias de controller ni reglas en las vistas.
- Consultar por UID y estado en Firestore; ordenar por fecha y resolver empates por ID.
- Implementar cursor validado, 50 resultados por defecto y máximo 100.
- Preparar soporte de transacciones para que Jordan aplique propietario/estado en una única operación.
- Versionar los dos índices del maestro y documentar cómo comprobar que estén listos en staging.

**Entregar:** repositorio, índices y pruebas de persistencia en Emulator. **Revisión:** Jordan en G2. **Esperar:** aprobación antes de desplegar configuración o conectar el aporte al ambiente compartido.

### D4. Security Rules y sus pruebas

- Denegar rutas no previstas. Permitir lecturas propias de perfiles/diagnósticos y de chats mediante propiedad del padre.
- Denegar escrituras directas de cliente; las escrituras del módulo pasan por FastAPI.
- Probar con SDK cliente cuentas A/B/C y sesión anónima. Usar rules-unit-testing, no Firebase Admin para acreditar Rules.
- Separar resultados de autorización de API y Security Rules: Admin omite estas reglas.

**Entregar:** Rules y suite Node fijada con lockfile. **Revisión:** Jordan en G2. **Esperar:** aprobación y pruebas antes de publicarlas en dev. No tocar el proyecto Firebase original.

### D5. Datos sintéticos reproducibles

- Preparar cuentas A/B/C con correos example.com y contraseñas externas al repositorio.
- Sembrar tres diagnósticos para A y tres para B; C permanece sin registros.
- Usar categorías del catálogo, valores artificiales e imágenes nulas; marcar is_synthetic y dataset_id.
- Derivar UID/UUID reproducibles por ambiente; comprobar perfiles y referencias.
- Implementar dry-run, creación solo de faltantes y registro de conflictos sin sobrescribir.
- Proteger destino por allowlist; prod académico solo mediante modo sintético explícito.
- Probar interrupción/reanudación e idempotencia. No introducir limpieza cloud automática.

**Entregar:** script, fixtures, instrucciones y pruebas. **Revisión:** Jordan en G2. **Esperar:** aprobación antes de cualquier carga cloud. Mientras tanto probar únicamente en emuladores. Jordan ejecutará la carga aprobada durante la fase autorizada de ambientes.

### D6. Aceptación integrada y evidencias

- Preparar la tabla de respuestas esperadas antes de probar.
- Sobre la API aprobada, verificar 201/400/401/404/409, Location, campos, timestamps y persistencia.
- Probar A contra B, C vacío, token de otro proyecto, baja doble y dos solicitudes concurrentes.
- Probar paginación e índices en staging, y verificar separación de los tres proyectos cloud.
- Registrar obtenido, ambiente, commit y captura. Si falla, reportar un defecto y verificar la corrección; no alterar la expectativa para simular éxito.
- Colaborar en el conflicto del IDE y aportar la configuración real de tu entorno.

**Entregar:** pruebas y evidencias. **Revisión:** Jordan para tu PR. **Esperar:** aprobación antes de fusionarlo. La revisión que hagas de la API de Jordan es una revisión distinta, no autoaprobación de tus pruebas.

## 3. Qué debes revisar y aprobar de Jordan

1. **G0:** este plan y sus guías; solo aprobación documental.
2. **G1:** esqueleto/configuración/contrato y rechazo de destinos incompatibles.
3. **G3:** verificación de token, propiedad, transacciones, estados y Problem Details.
4. **G4:** separación de ambientes, CI sin secretos, índices listos y semillas sintéticas por destino.
5. **G5:** informe con máximo seis páginas, respuestas y evidencias reales.

En cada revisión, comprobar el diff más reciente y solicitar correcciones si procede. Si el autor cambia el código, revisar nuevamente antes de aprobar. Jordan integra tras tu aprobación y checks correctos; no hay obligación de aprobar por calendario.

## 4. Seguimiento

| Tarea | Estado inicial | Evidencia de cierre |
|---|---|---|
| D1 Decisiones y trazabilidad | Pendiente | PR aprobado por Jordan |
| D2 DTO/modelo | Pendiente | G1 y validaciones |
| D3 Repositorio/índices | Pendiente | G2 y consultas comprobadas |
| D4 Rules | Pendiente | G2 y pruebas SDK cliente |
| D5 Semillas | Pendiente | G2 e idempotencia |
| D6 Aceptación | Pendiente | Tabla y PR aprobado |

Mientras esperas aprobación puedes adelantar pruebas o documentación que no dependan de cambios rechazados. No despliegues ni fusiones tu aporte pendiente.
