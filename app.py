"""Local web app: uv run app.py"""

import os
import re
from pathlib import Path
from typing import Literal

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from openai import APIStatusError, OpenAI, OpenAIError, omit
from pydantic import BaseModel

import harness

load_dotenv()
app = FastAPI()
# The app reads local files, so refuse requests that reach it under another host name.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class NotebookPath(BaseModel):
    path: str


class Job(BaseModel):
    name: str
    source: str
    audience: Literal["manager", "developer", "agent"]


def complete(system, prompt):
    missing = [k for k in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY") if not os.getenv(k)]
    if missing:
        raise harness.LLMError(f"Set {', '.join(missing)} in .env (see .env.example), then restart")
    client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"],
                    timeout=float(os.getenv("LLM_TIMEOUT", "180")), max_retries=1)  # free tiers count requests per day
    reply = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        reasoning_effort=os.getenv("LLM_REASONING_EFFORT") or omit,  # pyright: ignore[reportArgumentType]
    )
    return reply.choices[0].message.content or ""


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/api/notebook")
def notebook(req: NotebookPath):
    path = Path(req.path.strip()).expanduser()
    try:
        source = path.read_text(encoding="utf-8")
        return {"name": path.name, "source": source, "cells": harness.parse_cells(source)}
    except OSError as e:
        raise HTTPException(400, f"Cannot read {path}: {e.strerror}")
    except ValueError as e:
        raise HTTPException(400, "The file is not UTF-8 text" if isinstance(e, UnicodeDecodeError) else str(e))


@app.post("/api/generate")
def generate(job: Job):
    try:
        doc = harness.generate(job.source, job.audience, complete)
    except APIStatusError as e:
        raise HTTPException(502, f"The LLM provider answered {e.status_code}: {e.response.text[:600]}")
    except (harness.LLMError, OpenAIError) as e:
        raise HTTPException(502, str(e))
    folder = Path("output") / re.sub(r"[^\w-]", "_", Path(job.name).stem)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "notebook.py").write_text(job.source, encoding="utf-8")
    (folder / f"{job.audience}.md").write_text(harness.to_markdown(doc, job.name), encoding="utf-8")
    return doc | {"saved": str(folder / f"{job.audience}.md")}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
