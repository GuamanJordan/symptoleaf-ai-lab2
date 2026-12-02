# Auditor del catálogo local

Comprueba la estructura y la correspondencia de `clases.json` y `clases_es.json` con Python 3 y su biblioteca estándar. Se ejecuta de forma independiente del backend y Firebase. Los archivos de entrada se abren solo para lectura.

Desde la raíz del repositorio, ejecuta el auditor con los ejemplos incluidos:

```sh
python -m tools.catalog_audit --classes tools/catalog_audit/fixtures/clases.json --translations tools/catalog_audit/fixtures/clases_es.json
```

Para auditar el catálogo real, indica las rutas a los archivos de un clon del [repositorio base](https://github.com/AMVMesias/SymptoLeaf-AI). Este ejemplo supone que los dos repositorios están en el mismo directorio:

```sh
python -m tools.catalog_audit --classes ../SymptoLeaf-AI/app/assets/modelo/clases.json --translations ../SymptoLeaf-AI/app/assets/modelo/clases_es.json
```

La salida es un objeto JSON con `valid`, `classes_count`, `errors` y `warnings`. `classes_count` cuenta las entradas del objeto de clases que se pudo leer y analizar. Cada error tiene `code`, `message` y, si identifica una clase, `class_name`. Los archivos deben estar en UTF-8.

| Código de salida | Resultado |
| --- | --- |
| `0` | Catálogo válido. |
| `1` | JSON inválido, claves duplicadas o catálogo inconsistente. |
| `2` | Argumentos incorrectos o archivo ilegible. |

## Pruebas

```sh
python -B -m unittest discover -s tools/catalog_audit -v
```

La auditoría comprueba el catálogo y las traducciones. La precisión del modelo ONNX se evalúa por separado.
