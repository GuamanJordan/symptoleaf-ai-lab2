"""Audita la estructura del catálogo local de SymptoLeaf."""

import argparse
import json
from pathlib import Path


class CatalogArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        emit(False, 0, [issue("invalid_arguments", message)])
        self.exit(2)


class DuplicateKeyError(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"Clave duplicada {key!r}.")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Constante no válida en JSON: {value}.")


def issue(code, message, class_name=None):
    result = {"code": code, "message": message}
    if class_name is not None:
        result["class_name"] = class_name
    return result


def emit(valid, classes_count, errors):
    print(json.dumps({
        "valid": valid,
        "classes_count": classes_count,
        "errors": errors,
        "warnings": [],
    }))


def load_catalog(path, label, errors):
    try:
        contents = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError, ValueError) as exc:
        errors.append(issue("read_error", f"{label}: {exc}"))
        return None, 2

    try:
        data = json.loads(
            contents, object_pairs_hook=unique_object, parse_constant=reject_constant
        )
    except DuplicateKeyError as exc:
        errors.append(issue("duplicate_key", f"{label}: {exc}"))
        return None, 1
    except (ValueError, RecursionError) as exc:
        errors.append(issue("invalid_json", f"{label}: {exc}"))
        return None, 1

    if not isinstance(data, dict) or not data:
        errors.append(issue("invalid_catalog", f"{label} debe ser un objeto no vacío."))
        return None, 1
    return data, 0


def validate_classes(classes, errors):
    indices = set()
    for name, index in classes.items():
        if type(index) is not int:
            errors.append(issue("invalid_index", "El índice debe ser entero.", name))
            continue
        if index in indices:
            errors.append(issue("duplicate_index", f"Índice repetido: {index}.", name))
        indices.add(index)
    if indices != set(range(len(classes))):
        errors.append(issue("nonconsecutive_indices", "Los índices deben ser consecutivos desde cero."))


def validate_translations(translations, errors):
    for name, fields in translations.items():
        if not isinstance(fields, dict):
            errors.append(issue("invalid_translation", "La traducción debe ser un objeto.", name))
            continue
        for field in ("plant", "disease"):
            value = fields.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(issue("invalid_translation_field", f"{field} debe ser texto no vacío.", name))
        if not isinstance(fields.get("is_healthy"), bool):
            errors.append(issue("invalid_translation_field", "is_healthy debe ser booleano.", name))


def main(argv=None):
    parser = CatalogArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--classes", type=Path, required=True, help="Ruta de clases.json")
    parser.add_argument("--translations", type=Path, required=True, help="Ruta de clases_es.json")
    args = parser.parse_args(argv)
    errors = []
    classes, classes_status = load_catalog(args.classes, "--classes", errors)
    translations, translations_status = load_catalog(args.translations, "--translations", errors)

    keys = (classes or {}).keys() | (translations or {}).keys()
    for name in sorted(keys):
        if not name.strip():
            errors.append(issue("invalid_class_name", "La clave de clase debe ser texto no vacío.", name))

    if classes is not None:
        validate_classes(classes, errors)
    if translations is not None:
        validate_translations(translations, errors)
    if classes is not None and translations is not None:
        for name in sorted(classes.keys() - translations.keys()):
            errors.append(issue("missing_translation", "Falta la traducción de la clase.", name))
        for name in sorted(translations.keys() - classes.keys()):
            errors.append(issue("unexpected_translation", "La traducción no tiene una clase correspondiente.", name))

    status = max(classes_status, translations_status, int(bool(errors)))
    emit(status == 0, len(classes or {}), errors)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
