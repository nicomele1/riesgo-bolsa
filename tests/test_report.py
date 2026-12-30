import re

import pytest

from riesgo_bolsa.config import PROJECT_ROOT
from riesgo_bolsa.report import DOCUMENTS, apply_blocks, build_blocks, number

BLOCK = re.compile(r"<!-- BEGIN:(\w+) -->\n.*?<!-- END:\1 -->", re.DOTALL)


def test_numbers_use_spanish_format() -> None:
    assert number(1234567.891, 1) == "1.234.567,9"
    assert number(-0.0001) == "0"


def test_only_marked_text_is_replaced() -> None:
    text = "antes\n<!-- BEGIN:x -->\nviejo\n<!-- END:x -->\ndespués"
    expected = "antes\n<!-- BEGIN:x -->\nnuevo\n<!-- END:x -->\ndespués"
    assert apply_blocks(text, {"x": "nuevo"}) == expected


@pytest.mark.parametrize("name", DOCUMENTS)
def test_documents_match_the_versioned_tables(name) -> None:
    text = (PROJECT_ROOT / name).read_text(encoding="utf-8")
    assert BLOCK.search(text)
    assert apply_blocks(text, build_blocks(PROJECT_ROOT / "reports/tables")) == text


def test_readme_has_no_handwritten_results() -> None:
    prose = BLOCK.sub("", (PROJECT_ROOT / "README.md").read_text(encoding="utf-8"))
    assert not re.search(r"\d+,\d|\d[\d.]*\s*(COP|%|millones|GWh)", prose)
