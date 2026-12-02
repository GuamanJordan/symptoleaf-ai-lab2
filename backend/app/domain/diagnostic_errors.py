class DiagnosticNotFound(Exception):
    """El diagnóstico no está disponible para el propietario."""


class DiagnosticInactive(Exception):
    """El diagnóstico ya está dado de baja."""


class DiagnosticProfileRequired(Exception):
    """La cuenta necesita un perfil para crear un diagnóstico."""
