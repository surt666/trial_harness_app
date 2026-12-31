from pathlib import Path

from fastapi.testclient import TestClient

import app
import harness

SOURCE = Path(__file__).with_name("cash_application_engine.py").read_text()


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
        raise RuntimeError("no key")
    monkeypatch.setattr(app, "complete", down)
    assert client.post("/api/generate", json=job).json() == {"detail": "no key"}
