import pytest

from app.core.deps import PageParams
from app.schemas.common import Page
from app.services.pagination import contains_pattern


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (" ana ", "%ana%"),
        ("50%", "%50\\%%"),
        ("a_b", "%a\\_b%"),
        ("c:\\x", "%c:\\\\x%"),
    ],
)
def test_contains_pattern_escapa_comodines(text: str, expected: str) -> None:
    assert contains_pattern(text) == expected


@pytest.mark.parametrize(("total", "pages"), [(0, 0), (1, 1), (20, 1), (21, 2)])
def test_page_calcula_la_cantidad_de_paginas(total: int, pages: int) -> None:
    page = Page[int].build([], total, PageParams(page=1, size=20))
    assert page.pages == pages


def test_offset() -> None:
    assert PageParams(page=3, size=20).offset == 40
