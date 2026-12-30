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
