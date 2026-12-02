"""Punto de entrada CLI para las semillas sintéticas del Avance 1."""

from __future__ import annotations

import argparse
import json
import sys

from app.seeds.avance1 import run_seed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.seeds",
        description="Carga idempotente de cuentas y diagnósticos sintéticos (avance1-v1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Informa las acciones pendientes sin modificar Auth ni Firestore.",
    )
    parser.add_argument(
        "--synthetic-mode",
        action="store_true",
        help="Confirmación explícita obligatoria para ejecutar en prod académico.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = run_seed(dry_run=args.dry_run, synthetic_mode=args.synthetic_mode)
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    has_conflicts = (
        report.auth_users.conflicts
        + report.profiles.conflicts
        + report.diagnostics.conflicts
    ) > 0
    return 2 if has_conflicts else 0


if __name__ == "__main__":
    raise SystemExit(main())
