import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app
import harness

NOTEBOOK = Path(__file__).with_name("cash_application_engine.py")
SOURCE = NOTEBOOK.read_text()
HTMX = {"HX-Request": "true"}
ENV = {"LLM_BASE_URL": "http://llm", "LLM_MODEL": "m", "LLM_API_KEY": "k"}
CLAIM = {"id": 1, "section": "Invariants", "text": "<script>alert(1)</script>",
         "citations": [{"cell": 29, "start": 361, "end": 361, "quote": 'TOL = 5.0 "'}]}
DOC = harness.build_document("agent", [CLAIM, {**CLAIM, "id": 2}], {1: CLAIM}, {2: "<b>wrong</b>"})


# pure functions

def test_llm_settings():
    settings = app.llm_settings(ENV)
    assert settings["client"] == {"base_url": "http://llm", "api_key": "k", "timeout": 180, "max_retries": 1}
    assert "reasoning_effort" not in settings["request"]
    tuned = app.llm_settings({**ENV, "LLM_TIMEOUT": "1200", "LLM_REASONING_EFFORT": "none"})
    assert (tuned["client"]["timeout"], tuned["request"]["reasoning_effort"]) == (1200, "none")
    with pytest.raises(RuntimeError, match="Set LLM_MODEL, LLM_API_KEY in .env"):
        app.llm_settings({"LLM_BASE_URL": "http://llm", "LLM_API_KEY": ""})


def test_output_files_stay_in_the_output_folder():
    files = app.output_files("../../x y.py", "code", DOC)
    assert list(files) == [Path("output/x_y/notebook.py"), Path("output/x_y/agent.md")]


def test_notebook_id_depends_on_name_and_content():
    assert app.notebook_id("a", "x") == app.notebook_id("a", "x")
    assert len({app.notebook_id("a", "x"), app.notebook_id("b", "x"), app.notebook_id("a", "y")}) == 3


def test_document_html_escapes_model_text_and_links_citations():
    html = app.render("document.html", id="abc", doc=DOC, saved="f", line_range=harness.line_range)
    assert "<script>" not in html and "<b>" not in html and "&lt;script&gt;" in html
    assert 'hx-get="/code/abc?start=361&amp;end=361"' in html and "show:#L361:top" in html
    assert "cell 29 · L361" in html and "1 claim(s) left out" in html


def test_code_html_highlights_only_the_cited_lines():
    cells = harness.parse_cells(SOURCE)
    html = app.render("code.html", cells=cells, start=33, end=34)
    assert re.findall(r'class="row hit" id="(L\d+)"', html) == ["L33", "L34"]
    assert html.count('class="row') == sum(len(c["lines"]) for c in cells)


# routes

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    return TestClient(app.app, base_url="http://localhost", headers=HTMX)


def open_notebook(client):
    html = client.post("/notebook", data={"path": str(NOTEBOOK)}).text
    return re.findall(r'hx-post="(/documents/[^"]+)"', html)


def test_open_notebook_starts_three_documents(client):
    assert [url.split("/")[-1] for url in open_notebook(client)] == ["manager", "developer", "agent"]


def test_open_notebook_explains_problems(client, tmp_path):
    (tmp_path / "binary.py").write_bytes(b"\xff\xfe")
    for path, message in [("/nope.py", "Cannot read /nope.py"), (harness.__file__, "Not a Databricks notebook"),
                          ("binary.py", "not UTF-8")]:
        response = client.post("/notebook", data={"path": path})
        assert response.status_code == 200 and message in response.text


def test_document_is_shown_and_saved(client, monkeypatch, tmp_path):
    draft = {**CLAIM, "text": "Tolerance is 5.0", "citations": [{"start": 361, "end": 361, "quote": "TOL = 5.0"}]}
    replies = iter([{"claims": [draft]}, {"verdicts": [{"id": 1, "supported": True}]}])
    monkeypatch.setattr(app, "call_model", lambda *_: json.dumps(next(replies)))
    html = client.post(open_notebook(client)[2]).text
    assert "Tolerance is 5.0" in html and "Saved to output/cash_application_engine/agent.md" in html
    folder = tmp_path / "output/cash_application_engine"
    assert "[cell 29, L361](notebook.py#L361)" in (folder / "agent.md").read_text()
    assert (folder / "notebook.py").read_text() == SOURCE
    code_url = re.findall(r'hx-get="([^"]+)"', html)[0].replace("&amp;", "&")
    assert 'class="row hit" id="L361"' in client.get(code_url).text


def test_provider_failure_offers_a_retry(client, monkeypatch):
    def down(*_):
        raise RuntimeError("provider is down")
    monkeypatch.setattr(app, "call_model", down)
    url = open_notebook(client)[0]
    response = client.post(url)
    assert response.status_code == 200 and "provider is down" in response.text and f'hx-post="{url}"' in response.text


def test_restart_is_explained(client):
    assert "restarted" in client.post("/documents/gone/agent").text
    assert "restarted" in client.get("/code/gone?start=1&end=1").text


def test_other_websites_are_refused(client):
    outsider = TestClient(app.app, base_url="http://localhost")
    assert outsider.post("/notebook", data={"path": str(NOTEBOOK)}).status_code == 403
    assert outsider.post("/documents/x/agent").status_code == 403
    assert client.get("/", headers={"host": "evil.example"}).status_code == 400
