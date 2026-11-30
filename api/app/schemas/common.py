"""Esquemas comunes a todos los módulos."""

import math
from collections.abc import Sequence
from typing import Generic, Self, TypeVar

from pydantic import BaseModel

from app.core.deps import PageParams

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Respuesta paginada: {items, total, page, size, pages}."""

    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    @classmethod
    def build(cls, items: Sequence[T], total: int, params: PageParams) -> Self:
        return cls(
            items=list(items),
            total=total,
            page=params.page,
            size=params.size,
            pages=math.ceil(total / params.size),
        )
