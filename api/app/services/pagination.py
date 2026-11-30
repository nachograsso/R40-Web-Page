"""Paginación y búsqueda de texto en consultas SELECT."""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.deps import PageParams


def paginate(db: Session, stmt: Select[Any], params: PageParams) -> tuple[list[Any], int]:
    """Devuelve (ítems de la página, total de resultados)."""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(db.scalars(stmt.limit(params.size).offset(params.offset)))
    return items, total


LIKE_ESCAPE = "\\"


def contains_pattern(text: str) -> str:
    """Patrón ILIKE '%texto%' que toma %, _ y la barra del usuario como literales.

    Usar con `columna.ilike(pattern, escape=LIKE_ESCAPE)`.
    """
    escaped = text.strip()
    for char in (LIKE_ESCAPE, "%", "_"):
        escaped = escaped.replace(char, LIKE_ESCAPE + char)
    return f"%{escaped}%"
