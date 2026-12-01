# Guía de AMVMesias

**Estado:** pendiente de inicio técnico. **Rol:** auditor autónomo del catálogo local. **Revisor y aprobador:** GuamanJordan. Leer primero el [plan maestro](README.md).

## 1. Independencia del aporte

Tu herramienta no dependerá de Firebase, credenciales, backend, migraciones, semillas ni PR pendientes de Jordan o Denise. El backend no la importará y no será un check obligatorio para compilar, probar o promover el CRUD.

Los catálogos de entrada ya existen en el repositorio base y el esquema está definido abajo. Puedes desarrollar con fixtures propios sin esperar su copia o una entrega de otro compañero. No necesitas modelos ONNX ni configurar Flutter.

La independencia es técnica. Debes participar en revisión de PR porque el taller exige que los tres programen y revisen. No comiences hasta que se autorice la implementación; publicar este plan no inicia tu tarea.

## 2. Qué construir

Crear un programa Python de biblioteca estándar en `tools/catalog_audit/`, con CLI, fixtures, README y pruebas `unittest`. No agregar paquetes al backend ni modificar archivos de Jordan o Denise.

Entradas por argumentos: `--classes <ruta>` y `--translations <ruta>`.

- clases.json: objeto de class_name a índice entero, por ejemplo `{ "Tomato___healthy": 0 }`.
- clases_es.json: objeto de class_name a `{ "plant": "Tomate", "disease": "Saludable", "is_healthy": true }`.

Validar:

1. Archivos legibles y JSON válido, sin claves duplicadas en ningún objeto.
2. Ambos objetos no vacíos y con exactamente las mismas class_name.
3. Índices enteros no booleanos, únicos y consecutivos desde cero.
4. Traducciones con plant/disease de texto no vacío y is_healthy booleano.
5. Claves class_name de texto no vacío.

Salida estándar: un objeto JSON con `valid`, `classes_count`, `errors` y `warnings`. Cada error incluirá `code`, `message` y `class_name` cuando corresponda. Los errores de invocación/lectura también producirán resumen JSON cuando sea posible; no imprimir trazas completas para fallos esperados.

Códigos de salida: 0 válido; 1 catálogo inconsistente o JSON inválido/duplicado; 2 error de argumentos o lectura del archivo. No modificar los archivos de entrada.

## 3. Tareas y puntos de espera

### M1. Preparar rama y fixtures

Después de la autorización de inicio, sincroniza la base disponible y crea una rama vinculada al issue de tu tarea. La base será develop si ya existe y está aprobada; si aún no existe, utiliza main para no quedar bloqueado. Jordan ajustará la base del PR al integrar, sin exigirte esperar la infraestructura del CRUD.

Prepara dos fixtures válidos mínimos con categorías del ejemplo. Para el conjunto real, permite pasar rutas al repositorio base sin copiarlas ni modificarlas. No publiques assets privados o modelos.

**Entregar:** fixtures y estructura del módulo. No necesitas una entrega técnica de Jordan o Denise para continuar M2.

### M2. Implementar CLI y pruebas

Implementa las validaciones anteriores. Añade pruebas de caso válido, claves distintas, índice repetido, hueco en índices, booleano como índice, traducción vacía, is_healthy incorrecto, JSON roto, clave duplicada y archivo inexistente. Verifica JSON de salida, códigos y que las entradas no cambien.

Documenta comandos exactos para ejecutar programa y `unittest`. El resultado del catálogo real debe presentarse como auditoría estructural, no como verificación de precisión ONNX.

**Entregar:** código, pruebas y README. **Revisión:** Jordan. Puedes abrir un PR de borrador para comentarios, pero no tomar comentarios como aprobación.

### M3. Publicar y esperar aprobación

Abre PR con plantilla, issue, archivos, comandos y resultados reales. Solicita revisión a GuamanJordan y marca En revisión.

**Esperar:** aprobación real de Jordan posterior al último commit y checks aplicables correctos. No fusionar ni aprobar tu propio PR. Si Jordan pide cambios, corrige, responde y solicita revisión de nuevo. Jordan integra por squash cuando corresponda.

Mientras esperas, puedes mejorar pruebas en tu rama y atender comentarios; cualquier nuevo diff requiere nueva revisión. No modifiques Rules, configuración Firebase ni código del CRUD para adelantar la integración.

### M4. Revisar un PR documental

Revisa un PR documental de Jordan o Denise sobre trazabilidad, evidencias o informe. Comprueba fuentes, referencias y que los resultados no sean supuestos. Deja un comentario sustantivo y aprobación o solicitud de cambios desde tu cuenta.

Esta revisión es complementaria: no será la única aprobación exigida para la ruta crítica Jordan–Denise. La asignación de un PR documental no bloquea M1–M3 ni el avance del CRUD.

## 4. Qué no debes esperar ni bloquear

- No esperar cuentas Firebase, datos cloud, emuladores o un backend terminado.
- No pedir que Jordan o Denise generen fixtures: usa los incluidos en tu módulo.
- No convertir el resultado de tu auditoría en requisito del despliegue del CRUD.
- Sí esperar la aprobación ajena para fusionar tu propio aporte.
- No declarar que revisaste un PR hasta haberlo revisado desde tu cuenta.

## 5. Seguimiento y entrega

| Tarea | Estado inicial | Evidencia de cierre |
|---|---|---|
| M1 Fixtures y rama | Pendiente | Archivos propios y rama |
| M2 CLI y pruebas | Pendiente | Comandos y unittest correctos |
| M3 PR del auditor | Pendiente | Aprobación de Jordan y fusión |
| M4 Revisión ajena | Pendiente | Enlace al review desde tu cuenta |

Tu contribución final comprende código programado por ti, pruebas, instrucciones, resultado estructural real, commits propios, PR aprobado por Jordan y una revisión a otro integrante. No acredita por sí sola funcionamiento de ONNX, Firebase o el CRUD.
