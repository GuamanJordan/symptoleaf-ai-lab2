# Guía de GuamanJordan

**Estado:** J1/J2 implementados en rama para revisión G1; J3–J6 aún pendientes. **Rol:** ambientes, integración, Auth y API. **Revisora y aprobadora:** DeniseRea. Leer primero el [plan maestro](README.md) y las [evidencias J1/J2](EVIDENCIAS_J1_J2.md).

## 1. Antes de comenzar

El plan recibió aprobación G0 de Denise en el PR #21 y Jordan autorizó iniciar J1/J2. La preparación local se entrega para revisión; no autoriza saltar las aprobaciones de integración ni crear recursos cloud en este PR.

Tu PR documental actual se dirige a main conforme al flujo vigente. No lo fusiones hasta que Denise apruebe el último diff. No apruebes tus propios PR ni actúes con la identidad de los compañeros.

## 2. Tareas ordenadas

### J1. Preparar herramientas y base de trabajo

- Comprobar estado Git; preservar cambios ajenos; sincronizar mediante fast-forward cuando sea posible.
- Verificar Git, gh, Python, Node/npm, Java 21 y CLI Firebase. Buscar instalaciones fuera de PATH antes de instalar duplicados.
- Instalar lo necesario que falte dentro del alcance; preferir entorno virtual y dependencias locales fijadas. gcloud y Flutter solo cuando los necesite su fase.
- Documentar versiones y un comando reproducible de verificación.
- Proponer ramas develop/staging y actualización de CONTRIBUTING en un PR.

**Entregar:** inventario, instrucciones de instalación y propuesta de flujo. **Revisión:** Denise. **Esperar:** aprobación antes de aplicar el nuevo flujo compartido.

### J2. Preparar configuración y contrato con Denise

- Crear estructura de capas del backend y configuración por ambiente.
- Fijar con Denise el contrato del plan maestro: DTO, ID, estados, campos protegidos, errores, repositorio y fechas.
- Validar coincidencia ambiente/proyecto; no permitir hosts de emulador en cloud.
- Configurar emuladores Auth/Firestore y puertos. Conservar secretos fuera del repositorio.

**Entregar:** esqueleto/configuración e interfaz de repositorio, con pruebas de configuración. **Revisión:** Denise en G1. **Esperar:** aprobación del contrato antes de integrar su repositorio. Puedes avanzar pruebas con un doble del repositorio mientras tanto.

### J3. Preparar proyectos Firebase separados

- Identificar la cuenta autorizada y revisar proyectos existentes sin tocar el original.
- Crear y registrar dev, staging y prod académico conforme al plan: Auth correo/contraseña y Firestore Standard `(default)` en us-central1.
- Registrar IDs reales, ubicación, aliases, responsables y configuración no secreta.
- Configurar identidades/GitHub Environments por destino. No compartir credenciales de prod con CI de PR.
- Usar los archivos de reglas/índices de Denise solo después de su aprobación en G2.

**Entregar:** matriz en ENTORNOS y evidencias sin secretos. **Revisión:** Denise. **Esperar:** revisión del ambiente y PR antes de la promoción siguiente. La creación autorizada de proyectos se registra como operación administrativa; no sustituye revisión del código de configuración.

### J4. Implementar autenticación y CRUD

- Verificar ID tokens de Auth real o Emulator según configuración; obtener UID del token, no del cuerpo.
- Implementar POST/lista/detalle/PUT/baja del contrato y Swagger con Bearer.
- Aplicar propiedad en todas las operaciones; ajeno/inexistente = 404, token inválido = 401.
- Aplicar transacciones de actualización/baja; baja repetida o actualización de baja = 409.
- Generar UUID y fechas del servidor; proteger UID, ID, fechas, estado y metadatos sintéticos.
- Devolver 201 con Location, validación 400 y Problem Details. Marcar los registros de demostración como sintéticos desde el servidor.

**Entregar:** servicio, controladores, Auth, errores y pruebas unitarias. **Revisión:** Denise en G3. **Esperar:** aprobación del último commit antes de fusionar o promover. No corregir las pruebas esperadas para ocultar fallos del código.

### J5. Automatizar y promover

- Preparar CI sin credenciales cloud: instalación fijada, lint, pytest, emuladores y tests de Rules.
- Publicar reglas/índices al proyecto explícito de cada ambiente; comprobar índices cloud listos.
- Ejecutar el script de semillas de Denise aprobado, primero en dev, después staging y finalmente prod académico en modo sintético explícito.
- Registrar cantidades/resultado, nunca tokens o contraseñas. No vaciar bases cloud.
- Usar PR de promoción y esperar aprobación de Denise en cada G4; no promover si falta evidencia del ambiente anterior.

**Entregar:** workflows y evidencias de aislamiento y verificación. **Revisión:** Denise. **Esperar:** checks correctos y aprobación antes de cada promoción/release.

### J6. Cerrar evidencias e informe

- Coordinar con Denise el conflicto controlado desde el IDE y su captura antes de confirmar la resolución.
- Reunir resultados HTTP, capturas, autores/revisores y enlaces de PR del avance.
- Comprobar desde clon limpio y preparar README, DECISIONES y ENTORNOS finales.
- Elaborar el informe Google Docs/PDF cuando exista implementación verificable; máximo seis páginas y estructura del maestro. Si Drive sigue sin espacio, informar antes de elegir sustituto.

**Entregar:** informe con resultados reales. **Revisión:** Denise en G5. **Esperar:** aprobación antes de considerarlo final o publicarlo como entrega.

## 3. Qué debes revisar de otros

Revisar los PR de Denise: DTO/ER, propiedad de documentos, índices, Rules, semillas idempotentes y pruebas. Aprobar solo después de comprobar el último diff y las evidencias.

Revisar el auditor de AMVMesias: ejecución autónoma, fixtures, errores y unittest. No convertirlo en dependencia del backend. AMVMesias también revisará un PR documental como aporte de revisión, sin bloquear la ruta Jordan–Denise.

Tras aprobar un PR ajeno y pasar los checks, puedes integrarlo por squash. Para tus propios PR, Denise debe aprobar antes de que los integres.

## 4. Seguimiento

| Tarea | Estado inicial | Evidencia de cierre |
|---|---|---|
| J1 Herramientas y flujo | Implementado en rama; revisión pendiente | PR e inventario aprobados |
| J2 Configuración/contrato | Implementado en rama; revisión pendiente | Aprobación G1 |
| J3 Proyectos/ambientes | Pendiente | Matriz y revisión real |
| J4 Auth/API/servicio | Pendiente | Aprobación G3 y pruebas |
| J5 CI/promoción | Pendiente | Aprobaciones G4 |
| J6 Informe | Pendiente | Aprobación G5 |

Mientras esperas una revisión, puedes trabajar en una tarea independiente en otra rama. No tomes la espera como aprobación ni fusiones tu trabajo pendiente.
