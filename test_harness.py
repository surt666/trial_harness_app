import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app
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
    assert "notify_ar is not defined in this file" in hints
    assert "nrm is not defined" not in hints and "len is not defined" not in hints


def cite(start, end, quote):
    return harness.locate(harness.Citation(start=start, end=end, quote=quote), SOURCE, CELLS)


def test_citation_must_match_the_code():
    assert cite(361, 361, "TOL = 5.0")["cell"] == next(c["n"] for c in CELLS if c["start"] <= 361 <= c["end"])
    assert cite(1, 2, "MAX_WO = 250.0")["start"] == 34  # wrong lines, unique quote: corrected
    for bad in [(33, 33, "TOL = 9.9"), (33, 33, "T"), (33, 48, "TOL = 0.5"), (999, 999, "import re, os")]:
        with pytest.raises(ValueError):
            cite(*bad)


def claim(id, text, quote, line=33):
    return {"id": id, "section": "What it does", "text": text,
            "citations": [{"start": line, "end": line, "quote": quote}]}


def test_only_claims_that_pass_both_checks_are_published():
    # Given a draft with a sound claim, a fabricated quote, an unsupported claim and one the reviewer skips
    replies = iter([
        {"claims": [claim(1, "sound", "TOL = 0.5"), claim(2, "fabricated", "TOL = 7"),
                    claim(3, "unsupported", "TOL = 0.5"), claim(4, "skipped", "TOL = 0.5")]},
        {"verdicts": [{"id": 1, "supported": True}, {"id": 3, "supported": False, "reason": "wrong"}]},
        # When the repair fixes 2, leaves 3 out and repeats 4
        {"claims": [claim(2, "repaired", "TOL = 0.5"), claim(4, "skipped", "TOL = 0.5")]},
        {"verdicts": [{"id": 2, "supported": True}, {"id": 4, "supported": False, "reason": "still wrong"}]},
    ])
    doc = harness.generate(SOURCE, "manager", lambda system, prompt: json.dumps(next(replies)))
    # Then only 1 and 2 are published, and the rest is reported
    assert [c["text"] for c in doc["sections"][0]["claims"]] == ["sound", "repaired"]
    assert doc["rejected"] == [{"text": "unsupported", "reason": "wrong"}, {"text": "skipped", "reason": "still wrong"}]
    assert "- sound ([cell 4, L33](notebook.py#L33-L33))" in harness.to_markdown(doc, "nb")


def test_invalid_json_is_retried_once_then_reported():
    fenced = "```json\n{\"claims\": []}\n```"
    replies = iter(["oops", fenced])
    assert harness.ask(lambda s, p: next(replies), "", "", harness.Draft).claims == []
    with pytest.raises(harness.LLMError):
        harness.ask(lambda s, p: "oops", "", "", harness.Draft)


def test_api_reads_notebooks_and_reports_problems(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(app, "complete", lambda s, p: '{"claims": []}')
    client = TestClient(app.app, base_url="http://localhost")
    loaded = client.post("/api/notebook", json={"path": harness.__file__.replace("harness.py", "cash_application_engine.py")})
    assert loaded.json()["source"] == SOURCE
    assert client.post("/api/notebook", json={"path": "/nope.py"}).status_code == 400
    assert client.post("/api/notebook", json={"path": harness.__file__}).status_code == 400
    assert client.get("/", headers={"host": "evil.example"}).status_code == 400
    job = {"name": "../../x y.py", "source": SOURCE, "audience": "agent"}
    assert client.post("/api/generate", json=job).json()["saved"] == "output/x_y/agent.md"
    assert (tmp_path / "output/x_y/agent.md").exists()

    def down(system, prompt):
        raise harness.LLMError("no key")
    monkeypatch.setattr(app, "complete", down)
    assert client.post("/api/generate", json=job).json() == {"detail": "no key"}
