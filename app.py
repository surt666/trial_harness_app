"""Local web app: uv run app.py

The imperative shell: files, environment, network and memory live here, the logic in harness.py.
"""

import hashlib
import os
import re
from functools import partial
from pathlib import Path
from typing import Annotated, Literal

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, Header, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from openai import APIStatusError, OpenAI, OpenAIError

import harness

HERE = Path(__file__).parent
TEMPLATES = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True, undefined=StrictUndefined,
                        trim_blocks=True, lstrip_blocks=True)
# The only state: opened notebooks by content hash, so an entry never changes. A restart clears it.
NOTEBOOKS = {}


# --- pure ---

def render(template, **values):
    return TEMPLATES.get_template(template).render(values)


def notebook_id(name, source):
    return hashlib.sha256(f"{name}\n{source}".encode()).hexdigest()[:16]


def llm_settings(env):
    """Turn environment variables into arguments for the client and the request."""
    missing = [k for k in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY") if not env.get(k)]
    if missing:
        raise RuntimeError(f"Set {', '.join(missing)} in .env (see .env.example), then restart")
    effort = env.get("LLM_REASONING_EFFORT")
    return {
        # One retry only: free tiers count requests per day.
        "client": {"base_url": env["LLM_BASE_URL"], "api_key": env["LLM_API_KEY"],
                   "timeout": float(env.get("LLM_TIMEOUT") or 180), "max_retries": 1},
        "request": {"model": env["LLM_MODEL"], **({"reasoning_effort": effort} if effort else {})},
    }


def output_files(name, source, doc):
    """Return the files to save as {relative path: text}."""
    folder = Path("output") / re.sub(r"[^\w-]", "_", Path(name).stem)
    return {folder / "notebook.py": source, folder / f"{doc['audience']}.md": harness.to_markdown(doc, name)}


# --- side effects ---

def call_model(settings, system, prompt, schema):
    reply = OpenAI(**settings["client"]).chat.completions.create(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        response_format={"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}},
        **settings["request"])
    return reply.choices[0].message.content or ""


def save(files):
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


# --- routes; problems are normal pages because htmx does not show error responses ---

def from_htmx(hx_request: Annotated[str | None, Header()] = None):
    """Other websites can post forms to localhost, but cannot add this header."""
    if hx_request != "true":
        raise HTTPException(403, "Only the app's own page may do this")


load_dotenv()
app = FastAPI(default_response_class=HTMLResponse)
# The app reads local files, so refuse requests that reach it under another host name.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.mount("/static", StaticFiles(directory=HERE / "static"))


@app.get("/")
def page():
    return render("page.html")


@app.post("/notebook", dependencies=[Depends(from_htmx)])
def open_notebook(path: Annotated[str, Form()]):
    file = Path(path.strip()).expanduser()
    try:
        source = file.read_text(encoding="utf-8")
        cells = harness.parse_cells(source)
    except OSError as e:
        return render("problem.html", message=f"Cannot read {file}: {e.strerror}", retry=None)
    except UnicodeDecodeError:
        return render("problem.html", message="The file is not UTF-8 text", retry=None)
    except ValueError as e:
        return render("problem.html", message=str(e), retry=None)
    id = notebook_id(file.name, source)
    NOTEBOOKS[id] = {"name": file.name, "source": source}
    return render("workspace.html", id=id, audiences=harness.AUDIENCES, cells=cells, start=0, end=0)


@app.get("/code/{id}")
def code(id: str, start: int, end: int):
    if id not in NOTEBOOKS:
        return render("problem.html", message="The app was restarted. Generate the documents again.", retry=None)
    return render("code.html", cells=harness.parse_cells(NOTEBOOKS[id]["source"]), start=start, end=end)


@app.post("/documents/{id}/{audience}", dependencies=[Depends(from_htmx)])
def document(id: str, audience: Literal["manager", "developer", "agent"]):
    if id not in NOTEBOOKS:
        return render("problem.html", message="The app was restarted. Generate the documents again.", retry=None)
    name, source = NOTEBOOKS[id]["name"], NOTEBOOKS[id]["source"]
    retry = f"/documents/{id}/{audience}"
    try:
        doc = harness.generate(source, audience, partial(call_model, llm_settings(os.environ)))
    except APIStatusError as e:
        message = f"The LLM provider answered {e.status_code}: {e.response.text[:600]}"
        return render("problem.html", message=message, retry=retry)
    except (RuntimeError, OpenAIError) as e:
        return render("problem.html", message=str(e), retry=retry)
    files = output_files(name, source, doc)
    save(files)
    return render("document.html", id=id, doc=doc, saved=list(files)[-1], line_range=harness.line_range)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
