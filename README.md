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

## Generated documents

For `cash_application_engine.py`, written with `claude-opus-5-6`:

- [For a manager](output/cash_application_engine/manager.md)
- [For a new developer](output/cash_application_engine/developer.md)
- [For an AI coding agent](output/cash_application_engine/agent.md)

![A citation clicked in the manager document](screenshots/manager.png)

More screenshots: [developer](screenshots/developer.png), [AI agent](screenshots/agent.png).

Two more examples, on public tutorial notebooks from 2016 that the prompts were tried on:

- [Databricks Data Import](<Databricks Data Import.py>): [manager](output/Databricks_Data_Import/manager.md), [developer](output/Databricks_Data_Import/developer.md), [AI agent](output/Databricks_Data_Import/agent.md)
- [Movie Recommendations with MLlib](<Movie Recommendations with MLlib.py>): [manager](output/Movie_Recommendations_with_MLlib/manager.md), [developer](output/Movie_Recommendations_with_MLlib/developer.md), [AI agent](output/Movie_Recommendations_with_MLlib/agent.md)

## Model comparison

One run per model on the sample notebook, so some differences are chance. Three numbers are manager / developer / coding agent.

| | Opus 5.6 | Sonnet 5.6 | Qwen 3.8 27B (local) |
|---|---|---|---|
| Claims published | 14 / 28 / 23 | 14 / 27 / 22 | 9 / 27 / 23 |
| Words | 345 / 776 / 630 | 300 / 617 / 464 | 137 / 387 / 707 |
| Claims left out | 0 | 0 | 1 |
| False claims found when reading them | none | none | several |

- **Opus and Sonnet** agree on the main risks: a one-company run overwrites all companies (L459), disputed invoices can still be paid (L292), and "FIFO" pays the largest invoice first (L320). Sonnet writes less.
- **Qwen** is not reliable enough to use unread. Its manager document says disputed invoices are never paid, which its own developer document contradicts. It approved that claim itself, which is why a different model should do the support check.

The Opus documents are the ones above. The others are in `comparisons/`: [Sonnet](comparisons/claude-sonnet-5-6) and [Qwen](comparisons/qwen3.8-27b-local).

## Switch provider

Change `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in `.env`. Any provider with an OpenAI-compatible API that supports JSON schema output (`response_format: json_schema`) should work, including a local Ollama or llama.cpp server. Raise `LLM_TIMEOUT` (seconds per request, default 180) for slow local models, and set `LLM_REASONING_EFFORT=none` if a model never stops thinking. The notebook's code is sent to that provider, so use a local model for confidential code.

## How a claim gets published

1. **Parse.** The notebook is split into cells that keep their line numbers in the file.
2. **Static hints.** Python's own parser finds constants that are reassigned and names that are never used. The model gets these as facts.
3. **Draft.** The model returns claims as JSON. Each has line numbers and an exact quote.
4. **Quote check, in code.** The quote must be at the cited lines, inside one cell. If the line numbers are wrong but the quote occurs in one place only, the numbers are corrected.
5. **Support check, by the model.** A second call judges whether the cited code shows that the claim is true. A claim without a verdict fails.
6. **One repair round.** Failed claims go back with the reason and are checked again. Those that still fail are left out and listed in the app.

## Architecture principles

- **The model proposes, code verifies.** Nothing reaches a document without passing the checks above.
- **Pure core, thin shell.** `harness.py` holds the logic as pure functions on plain data. `app.py` holds the side effects: files, environment, network and memory.
- **Effects are passed in.** Only `ask`, `review` and `generate` call the model, through a function they are given. Tests pass a fake one, so they need no key or network.
- **Functions and data, not objects.** The project defines no classes. Claims, cells and documents are dicts and lists, and functions return new values instead of changing their input. Model replies are validated against typed shapes when they arrive.
- **Problems are values.** A failed check returns the reason next to the result, so it can be sent back for repair and shown to the user. Exceptions are kept for what stops a whole run.
- **One piece of state.** Opened notebooks are kept in memory under a hash of their content, so an entry never changes. A restart clears it.
- **HTML from the server.** Jinja2 templates escape all notebook and model text. htmx swaps the fragments in, so the project has no JavaScript of its own.

## Design decisions

- **The model never writes the document.** It returns claims, and code builds the page from those that pass. Headings are fixed in code, so uncited text cannot slip in.
- **Limits, not targets.** Each section has a maximum number of claims and each reader a word limit. A minimum made the model pad documents about small notebooks.
- **The prompts name kinds of problems, not examples.** The writer gets a general list of what goes wrong in notebooks, ranked by harm to the reader. Nothing in it comes from the sample notebook.
- **The cell number comes from the line number.** The model cannot get it wrong.
- **Missing beats wrong.** A rejected claim is dropped and reported, not shown with a warning.
- **The whole notebook goes in one prompt.** The rules are scattered across cells, so splitting it would hide conflicts such as a setting that is changed 300 lines later.
- **One client for all providers.** Switching is configuration, not code.
- **Local only.** The server reads files from disk, so it listens on 127.0.0.1, refuses other host names, and refuses form posts from other websites.
- **htmx is a local copy** (`static/htmx.min.js`, version 2.0.11), so the page needs no CDN.

## Limits

- The quote check proves that the code exists. That the claim is *true* rests on a model's judgement, and by default it is the same model that wrote it.
- That judgement is weak on small models. On the sample notebook, `gemini-3.6-flash` approved its own claim that payments go "first-in-first-out", although the code pays the largest invoice first (cell 26, L320). Read the documents before relying on them.
- Generating all three documents takes at least 6 requests, more with repairs. Gemini's free tier allowed 20 per model per day in December 2026.
- The checks cannot tell what is missing from a document.
- A notebook must fit in the model's context window.
- Only Databricks `.py` notebooks are supported.

## What I would do next

1. Talk to a manager, a developer and someone who works with coding agents. Watch them use the documents, and ask whether the scope is right, what is missing, and whether they want them shorter or more detailed. The current limits per section are my guess.
2. Score documents against a list of known traps in the sample notebook, to compare models and prompts.
3. Use a different model for the support check.
4. Reopen saved documents in the app.
5. Support `.ipynb` and follow `%run` into other notebooks.
