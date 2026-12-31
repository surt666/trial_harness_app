# cash_application_engine.py: For an AI coding agent

## Invariants

- Keep `rcpt_id` unique in `rr` and `rp`. A duplicate override multiplies receipts at the join; a duplicate receipt row passes through. Either way the later merge multiplies lines, and the duplicate check only prints a warning. ([cell 14, L136](notebook.py#L136), [cell 31, L388](notebook.py#L388), [cell 19, L204-L205](notebook.py#L204-L205))
- Keep `doc_no` unique in `ip`, including across companies. `to_dict("index")` raises on a duplicate index, so one repeated document number stops the run. ([cell 25, L278](notebook.py#L278))
- In any allocation step, reduce `bal[d]`, reduce `rem` and append a line for the same USD amount. `bal` later becomes the reported closing balance, so a missed update corrupts it. ([cell 26, L297-L299](notebook.py#L297-L299), [cell 38, L466](notebook.py#L466))
- Exclude `WO` lines when tying lines to receipt cash. They write off the invoice's remaining balance and do not consume `rem`. ([cell 26, L334](notebook.py#L334), [cell 32, L397](notebook.py#L397))
- When adding a line type, either map it to `AR` in `_gl` or ensure every company's GL map has that key. Other types are looked up by their own name. ([cell 33, L413-L414](notebook.py#L413-L414))

## Shared state and ordering

- Treat the effective `TOL` as 5.0 USD, not 0.5: cell 29 reassigns it before allocation. Skipping cell 29 or rerunning cell 4 afterwards changes the results. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361))
- `TOL` controls two rules: the largest invoice residual written off, and the receipt remainder that must be exceeded before FIFO runs. Split it before tuning either rule. ([cell 26, L333](notebook.py#L333), [cell 30, L375](notebook.py#L375))
- Rerun cell 25 before every rerun of cell 30. Cell 30 resets `lines` but not `bal`, so a second pass allocates against already reduced balances. ([cell 25, L277](notebook.py#L277), [cell 30, L366](notebook.py#L366))
- After rerunning cell 31, rerun cells 32, 33 and 36 in order. Cell 31 rebuilds `ln`, discarding the rounding corrections, `gl`, `run_dt` and filled `cust_no` added later. ([cell 31, L387](notebook.py#L387), [cell 32, L403](notebook.py#L403), [cell 33, L415-L416](notebook.py#L415-L416), [cell 36, L449](notebook.py#L449))
- Do not read the final SQL cells as dry-run output: they query the saved table, which a dry run does not write. If that table does not exist yet, the dry run fails there. ([cell 37, L462](notebook.py#L462), [cell 45, L541](notebook.py#L541))

## Risky areas

- With `dry=N`, `alloc_lines` and `open_items_after` are fully overwritten. A run for one company or an older date erases all other companies and dates. ([cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474), [cell 7, L62](notebook.py#L62))
- `dry=Y` only skips table writes. `notify_ar`, whose content includes suspense payer names and amounts, and `log_run` are still called; stub both before testing. ([cell 43, L530](notebook.py#L530), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- A receipt currency without an FX rate gives a NaN `rem`. Without a usable reference, the receipt gets no line at all; with one, `apply_ref` turns the invoice balance into NaN. ([cell 18, L187](notebook.py#L187), [cell 26, L296-L297](notebook.py#L296-L297), [cell 30, L378](notebook.py#L378))
- `apply_fifo` is not first-in-first-out: it pays the largest USD balance first and ignores due and document dates. Confirm the intended rule before changing the sort. ([cell 26, L320](notebook.py#L320))
- `apply_ref` pays any referenced open invoice without checking dispute status or customer. Only EXACT and FIFO skip disputed items, so an override customer's receipt can still clear another customer's invoice. ([cell 26, L292-L296](notebook.py#L292-L296), [cell 26, L319](notebook.py#L319))
- Pools are keyed by customer parent only, not company. With `co=ALL`, cash received by one company can clear another company's invoices, so results can differ from single-company runs. ([cell 25, L280-L281](notebook.py#L280-L281), [cell 26, L319](notebook.py#L319))
- Each `dry=N` run appends to `ar_aging_snap` with no delete or merge. Rerunning the same `run_dt` duplicates its rows; delete that date's rows first. ([cell 39, L486](notebook.py#L486))
- USD conversion uses the latest rate in the file, even if later than `run_dt` or the value date. The value-date rates in `fx2` are computed, but their join is commented out. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L186](notebook.py#L186))

## How to check a change is safe

- Do not accept zero recon mismatches as proof. Cell 32 pushes any difference, whatever its size, into the receipt's last line before cell 34 compares; assert that `d` is only cents before the correction. ([cell 32, L403](notebook.py#L403), [cell 34, L424](notebook.py#L424))
- Assert that every `rp.rcpt_id` appears in `ln`. A receipt with no lines gives NaN, which `bad` misses, and `full` counts it as fully applied. ([cell 34, L422-L424](notebook.py#L422-L424), [cell 35, L438](notebook.py#L438))
- For each `doc_no`, assert that opening `open_usd` equals its line total, including WO, plus closing `bal`, with no NaN. `check_bal` only reports negative balances and never stops the run. ([cell 26, L338-L341](notebook.py#L338-L341))
- Count null `val_dt` and unmapped `bank_acct` before cell 7 filters them out. `rcpt_no_dt` runs after the date filter, so it is always 0. ([cell 7, L57](notebook.py#L57), [cell 7, L60](notebook.py#L60), [cell 19, L198](notebook.py#L198))
- Before comparing outputs, list receipts matching several customers by reference or name. Both picks are unordered, so the chosen customer can change between runs without a code change. ([cell 13, L126](notebook.py#L126), [cell 13, L129](notebook.py#L129))
