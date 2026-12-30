"""Turns a Databricks notebook into documents whose every claim is checked against the code."""

import ast
import re
from collections import defaultdict
from itertools import pairwise

from pydantic import BaseModel

HEADER = "# Databricks notebook source"
CELL_MARK = "# COMMAND ----------"


def parse_cells(source):
    """Split on Databricks markers; line numbers are 1-based positions in the file."""
    lines = source.split("\n")
    if lines[0].strip() != HEADER:
        raise ValueError(f"Not a Databricks notebook: line 1 must be '{HEADER}'")
    marks = [0, *(i for i, l in enumerate(lines) if l.strip() == CELL_MARK), len(lines)]
    cells = []
    for before, after in pairwise(marks):
        body = [i for i in range(before + 1, after) if lines[i].strip()]
        if body:
            magic = re.match(r"# MAGIC %(\w+)", lines[body[0]])
            cells.append({
                "n": len(cells) + 1,
                "kind": magic[1] if magic else "python",
                "start": body[0] + 1,
                "end": body[-1] + 1,
                "lines": lines[body[0]:body[-1] + 1],
            })
    return cells


def static_hints(source):
    """Facts the parser can prove, so the model does not have to spot them."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    constants, defined, used = defaultdict(list), {}, set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used.add(node.id)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            defined[node.name] = node.lineno
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    defined.setdefault(target.id, node.lineno)
                    if isinstance(node.value, ast.Constant):
                        constants[target.id].append((node.lineno, node.value.value))
    hints = [
        f"{name} is assigned different constants: " + ", ".join(f"{v!r} at L{l}" for l, v in found)
        for name, found in constants.items() if len({v for _, v in found}) > 1
    ]
    return hints + [f"{n} (L{l}) is never used in this file" for n, l in defined.items() if n not in used]


class Citation(BaseModel):
    start: int
    end: int
    quote: str


class Claim(BaseModel):
    id: int = 0
    section: str
    text: str
    citations: list[Citation]


class Draft(BaseModel):
    claims: list[Claim]


class Verdict(BaseModel):
    id: int
    supported: bool
    reason: str = ""


class Verdicts(BaseModel):
    verdicts: list[Verdict]


def squash(text):
    return " ".join(text.split())


def locate(citation, source, cells):
    """Return the citation as verified {cell, start, end, quote}; raise ValueError if the code is not there."""
    lines = source.split("\n")
    raw = re.sub(r"(?m)^L\d+\| ?", "", citation.quote).strip()
    quote = squash(raw)
    if len(quote) < 6:
        raise ValueError(f"quote {quote!r} is too short to prove anything")
    start, end = citation.start, citation.end
    in_range = 1 <= start <= end <= len(lines)
    if not in_range or quote not in squash("\n".join(lines[start - 1:end])):
        # Right quote, wrong line numbers: fix it only when there is a single possible place.
        size = raw.count("\n") + 1
        hits = [i for i in range(len(lines)) if quote in squash("\n".join(lines[i:i + size]))]
        if len(hits) != 1:
            raise ValueError(f"quote {quote!r} is not at L{start}-L{end}")
        start, end = hits[0] + 1, min(hits[0] + size, len(lines))
    for cell in cells:
        if cell["start"] <= start and end <= cell["end"]:
            return {"cell": cell["n"], "start": start, "end": end, "quote": raw}
    raise ValueError(f"L{start}-L{end} is not inside one cell")
