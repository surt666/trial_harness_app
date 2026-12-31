import json
from pathlib import Path

import pytest

import harness

SOURCE = Path(__file__).with_name("cash_application_engine.py").read_text()
LINES = SOURCE.split("\n")
CELLS = harness.parse_cells(SOURCE)
SMALL = "\n".join([harness.HEADER, "limit = 10", "", harness.CELL_MARK, "", "# MAGIC %sql", "# MAGIC select 1", ""])


def claim(id=1, text="a claim", quote="TOL = 0.5", start=33, end=33, section="What it does"):
    return {"id": id, "section": section, "text": text, "citations": [{"start": start, "end": end, "quote": quote}]}


def located(id=1, text="a claim", section="What it does"):
    return {"id": id, "section": section, "text": text,
            "citations": [{"cell": 4, "start": 33, "end": 33, "quote": "TOL = 0.5"}]}


# reading the notebook

def test_parse_cells_keeps_file_line_numbers():
    assert harness.parse_cells(SMALL) == [
        {"n": 1, "kind": "python", "start": 2, "end": 2, "lines": ["limit = 10"]},
        {"n": 2, "kind": "sql", "start": 6, "end": 7, "lines": ["# MAGIC %sql", "# MAGIC select 1"]},
    ]
    assert len(CELLS) == 47
    assert all(c["lines"] == LINES[c["start"] - 1:c["end"]] for c in CELLS)


def test_parse_cells_accepts_a_dated_header():
    dated = SMALL.replace(harness.HEADER, harness.HEADER + " exported at Mon, 28 Mar 2016 15:39:58 UTC")
    assert harness.parse_cells(dated) == harness.parse_cells(SMALL)


def test_parse_cells_refuses_other_files():
    with pytest.raises(ValueError, match="Not a Databricks notebook"):
        harness.parse_cells("print('hi')")


def test_static_hints():
    hints = harness.static_hints(SOURCE)
    assert "TOL is assigned different constants: 0.5 at L33, 5.0 at L361" in hints
    assert "MAX_WO (L34) is never used in this file" in hints
    assert "alloc_by_aging (L242) is never used in this file" in hints
    undefined = {h.split()[0] for h in hints if "not defined" in h}
    assert {"notify_ar", "spark"} <= undefined and not {"nrm", "len", "F"} & undefined
    assert harness.static_hints("x = 1\nprint x") == [
        "This file is not valid Python 3 (L2: Missing parentheses in call to 'print'. Did you mean print(...)?), "
        "so names and constants were not analysed"]


# checking claims

@pytest.mark.parametrize("start, end, quote, expected", [
    (361, 361, "TOL = 5.0", (29, 361, 361)),
    (1, 2, "MAX_WO = 250.0", (4, 34, 34)),          # wrong lines, unique quote: corrected
    (33, 34, "L33| TOL = 0.5\nL34| MAX_WO = 250.0", (4, 33, 34)),  # copied line prefixes
])
def test_locate_finds_the_quote(start, end, quote, expected):
    found, problem = harness.locate({"start": start, "end": end, "quote": quote}, SOURCE, CELLS)
    assert found and problem is None
    assert (found["cell"], found["start"], found["end"]) == expected


@pytest.mark.parametrize("start, end, quote, expected", [
    (33, 33, "TOL = 9.9", "is not at L33-L33"),
    (33, 33, "T", "too short"),
    (33, 48, "TOL = 0.5", "not inside one cell"),
    (999, 999, "# COMMAND ----------", "is not at L999"),  # occurs many times: no guess
])
def test_locate_reports_the_problem(start, end, quote, expected):
    found, problem = harness.locate({"start": start, "end": end, "quote": quote}, SOURCE, CELLS)
    assert found is None and expected in problem


def test_check_quotes_splits_good_from_bad():
    claims = [claim(1), claim(2, quote="TOL = 7"), claim(3, section="Gossip"), claim(4) | {"citations": []}]
    good, bad = harness.check_quotes(claims, ["What it does"], SOURCE, CELLS)
    assert good == {1: located(1)}
    assert bad == {2: "quote 'TOL = 7' is not at L33-L33", 3: "unknown section 'Gossip'", 4: "no citation"}


def test_apply_verdicts_fails_claims_without_support():
    verdicts = [{"id": 1, "supported": True}, {"id": 2, "supported": False, "reason": "wrong"}, {"id": 3, "supported": False}]
    good, bad = harness.apply_verdicts({1: "a", 2: "b", 3: "c", 4: "d"}, verdicts)
    assert good == {1: "a"}
    assert bad == {2: "wrong", 3: "not supported by the cited code", 4: "reviewer gave no verdict"}


def test_merge_repairs_keeps_the_latest_problem():
    assert harness.merge_repairs({1: "a"}, {2: "x", 3: "y", 4: "z"}, {2: "b"}, {3: "still"}) == (
        {1: "a", 2: "b"}, {3: "still", 4: "z"})


# prompts

def test_prompts_carry_lines_hints_and_problems():
    context = harness.notebook_context(["a hint"], harness.parse_cells(SMALL))
    assert "a hint" in context and "--- cell 2 (sql) ---\nL6| # MAGIC %sql\nL7| # MAGIC select 1" in context
    writer = harness.writer_prompt(harness.AUDIENCES["agent"], context)
    assert "\nRisky areas: at most 8\n" in writer and context in writer
    assert harness.checker_prompt(context, {7: located(7)}).endswith("CLAIMS\n7. a claim  [cites L33-L33]")
    repair = harness.repair_prompt(writer, [claim(1), claim(2, "bad one")], {2: "wrong"})
    assert "bad one" in repair and "PROBLEM: wrong" in repair and '"id": 1' not in repair


def test_strip_fences():
    assert harness.strip_fences('```json\n{"a": 1}\n```').strip() == '{"a": 1}'
    assert harness.strip_fences('{"a": 1}') == '{"a": 1}'


# the document

def test_claims_are_numbered_and_selected_without_changing_the_input():
    drafts = [claim(9), claim(9)]
    assert [c["id"] for c in harness.number_claims(drafts)] == [1, 2]
    assert [c["id"] for c in drafts] == [9, 9]
    unnumbered = {k: v for k, v in claim().items() if k != "id"}
    assert harness.claims_with_ids([claim(1), claim(2), claim(2, "newer"), unnumbered], {2}) == [claim(2, "newer")]


def test_document_and_markdown():
    draft = [claim(1, "sound"), claim(2, "dropped")]
    doc = harness.build_document("manager", draft, {1: located(1, "sound")}, {2: "wrong"})
    assert doc["sections"][0]["claims"] == [located(1, "sound")]
    assert doc["rejected"] == [{"text": "dropped", "reason": "wrong"}]
    text = harness.to_markdown(doc, "nb.py")
    assert text.startswith("# nb.py: For a manager\n\n## What it does\n\n- sound ([cell 4, L33](notebook.py#L33))\n")
    assert "_No claim in this section passed the checks._" in text and "1 claim(s) were left out" in text
    assert harness.line_range({"start": 3, "end": 5}) == "L3-L5"


# talking to the model

def test_only_claims_that_pass_both_checks_are_published():
    # Given a draft with a sound claim, a fabricated quote, an unsupported claim and one the reviewer skips
    replies = iter([
        {"claims": [claim(1, "sound"), claim(2, "fabricated", "TOL = 7"), claim(3, "unsupported"), claim(4, "skipped")]},
        {"verdicts": [{"id": 1, "supported": True}, {"id": 3, "supported": False, "reason": "wrong"}]},
        # When the repair fixes 2, leaves 3 out and repeats 4
        {"claims": [claim(2, "repaired"), claim(4, "skipped")]},
        {"verdicts": [{"id": 2, "supported": True}, {"id": 4, "supported": False, "reason": "still wrong"}]},
    ])
    doc = harness.generate(SOURCE, "manager", lambda *_: json.dumps(next(replies)))
    # Then only 1 and 2 are published, and the rest is reported
    assert [c["text"] for c in doc["sections"][0]["claims"]] == ["sound", "repaired"]
    assert doc["rejected"] == [{"text": "unsupported", "reason": "wrong"}, {"text": "skipped", "reason": "still wrong"}]


def test_strict_schema_closes_every_object():
    schema = harness.strict_schema(harness.VERDICTS.json_schema())
    verdict = schema["$defs"]["Verdict"]
    assert verdict["required"] == ["id", "reason", "supported"]  # reasoning before the verdict
    assert schema["additionalProperties"] is False and verdict["additionalProperties"] is False


def test_invalid_json_is_retried_once_then_reported():
    replies = iter(["oops", '{"claims": []}'])
    assert harness.ask(lambda *_: next(replies), "", "", harness.DRAFT) == {"claims": []}
    with pytest.raises(RuntimeError, match="valid JSON"):
        harness.ask(lambda *_: "oops", "", "", harness.DRAFT)
