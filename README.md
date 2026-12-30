# Notebook explainer

A local web app that reads a Databricks notebook and writes three documents about it: for a manager, a new developer and an AI coding agent. Every claim cites a cell and line. Clicking a citation shows that code.

The notebook is only read, never run, so no Databricks account is needed.

## Start

Needs [uv](https://docs.astral.sh/uv/).

1. Copy `.env.example` to `.env` and add an API key. For Gemini, create one in [Google AI Studio](https://aistudio.google.com/apikey).
2. Start the app:

```bash
uv run app.py
```

3. Open http://127.0.0.1:8000 and enter the path to a notebook, for example `cash_application_engine.py`.

Documents are saved in `output/<notebook name>/`, next to a copy of the notebook that their citations link to.

Run the tests with `uv run pytest`. They need no API key.

## Switch provider

Change `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in `.env`. Any provider with an OpenAI-compatible API that supports JSON output should work, including a local Ollama or llama.cpp server. Raise `LLM_TIMEOUT` (seconds per request, default 180) for slow local models, and set `LLM_REASONING_EFFORT=none` if a model never stops thinking. The notebook's code is sent to that provider, so use a local model for confidential code.

## How a claim gets published

1. **Parse.** The notebook is split into cells that keep their line numbers in the file.
2. **Static hints.** Python's own parser finds constants that are reassigned and names that are never used. The model gets these as facts.
3. **Draft.** The model returns claims as JSON. Each has line numbers and an exact quote.
4. **Quote check, in code.** The quote must be at the cited lines, inside one cell. If the line numbers are wrong but the quote occurs in one place only, the numbers are corrected.
5. **Support check, by the model.** A second call judges whether the cited code shows that the claim is true. A claim without a verdict fails.
6. **One repair round.** Failed claims go back with the reason and are checked again. Those that still fail are left out and listed in the app.

## Design decisions

- **The model never writes the document.** It returns claims, and code builds the page from those that pass. Headings are fixed in code, so uncited text cannot slip in.
- **The cell number comes from the line number.** The model cannot get it wrong.
- **Missing beats wrong.** A rejected claim is dropped and reported, not shown with a warning.
- **The whole notebook goes in one prompt.** The rules are scattered across cells, so splitting it would hide conflicts such as a setting that is changed 300 lines later.
- **One client for all providers.** Switching is configuration, not code.
- **Local only.** The server listens on 127.0.0.1 and refuses other host names, because it reads files from disk.

## Limits

- The quote check proves that the code exists. That the claim is *true* rests on a model's judgement, and by default it is the same model that wrote it.
- That judgement is weak on small models. On the sample notebook, `gemini-3.6-flash` approved its own claim that payments go "first-in-first-out", although the code pays the largest invoice first (cell 26, L320). Read the documents before relying on them.
- Generating all three documents takes at least 6 requests, more with repairs. Gemini's free tier allowed 20 per model per day in December 2026.
- The checks cannot tell what is missing from a document.
- A notebook must fit in the model's context window.
- Only Databricks `.py` notebooks are supported.

## What I would do next

1. Score documents against a list of known traps in the sample notebook, to compare models and prompts.
2. Use a different model for the support check.
3. Reopen saved documents in the app.
4. Support `.ipynb` and follow `%run` into other notebooks.
