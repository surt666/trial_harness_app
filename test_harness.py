from pathlib import Path

import pytest

import harness

SOURCE = Path(__file__).with_name("cash_application_engine.py").read_text()
LINES = SOURCE.split("\n")
CELLS = harness.parse_cells(SOURCE)


def test_cells_keep_file_line_numbers():
    settings = next(c for c in CELLS if c["start"] == 33)
    assert (settings["n"], settings["end"], settings["lines"][0]) == (4, 40, "TOL = 0.5")
    assert [CELLS[0]["kind"], CELLS[4]["kind"], CELLS[-2]["kind"]] == ["md", "run", "sql"]
    for cell in CELLS:
        assert cell["lines"] == LINES[cell["start"] - 1:cell["end"]]


def test_other_files_are_refused():
    with pytest.raises(ValueError):
        harness.parse_cells("print('hi')")


def test_static_hints_find_the_reset_tolerance_and_dead_limit():
    hints = "\n".join(harness.static_hints(SOURCE))
    assert "TOL is assigned different constants: 0.5 at L33, 5.0 at L361" in hints
    assert "MAX_WO (L34) is never used" in hints


def cite(start, end, quote):
    return harness.locate(harness.Citation(start=start, end=end, quote=quote), SOURCE, CELLS)


def test_citation_must_match_the_code():
    assert cite(361, 361, "TOL = 5.0")["cell"] == next(c["n"] for c in CELLS if c["start"] <= 361 <= c["end"])
    assert cite(1, 2, "MAX_WO = 250.0")["start"] == 34  # wrong lines, unique quote: corrected
    for bad in [(33, 33, "TOL = 9.9"), (33, 33, "T"), (33, 48, "TOL = 0.5"), (999, 999, "import re, os")]:
        with pytest.raises(ValueError):
            cite(*bad)
