# cash_application_engine.py: For an AI coding agent

## Invariants

- Treat the effective tolerance as 5.0, not 0.5: cell 29 reassigns `TOL` before allocation, changing both the FIFO entry threshold and the write-off limit. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- Preserve or deliberately change the allocation order: REF first; EXACT only if REF added no lines; then FIFO if the remainder exceeds `TOL` and a customer exists. ([cell 30, L372-L376](notebook.py#L372-L376))
- `WO` lines carry leftover invoice balance, not receipt cash; keep them out of receipt reconciliations. ([cell 26, L334-L335](notebook.py#L334-L335), [cell 32, L397](notebook.py#L397))
- Keep `doc_no` unique: balances are keyed on it alone, so duplicates, including across companies, silently collapse to one balance. ([cell 25, L277](notebook.py#L277))

## Shared state and ordering

- Rerun cell 25 before rerunning cell 30: allocation mutates the global `bal`, so a second pass allocates against already consumed balances. ([cell 25, L277](notebook.py#L277), [cell 26, L297](notebook.py#L297), [cell 30, L366](notebook.py#L366))
- Run cell 29 before cell 30. Rerunning cell 4 afterwards resets `TOL` to 0.5 and changes allocation results without any error. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361))
- Rerun cell 14 before rerunning cell 18; cell 18 joins `r_rate` onto `rr` itself, so a second run duplicates the column. ([cell 18, L185](notebook.py#L185))
- `dry=N` overwrites `alloc_lines` and `open_items_after` entirely; with a single `co` selected, other companies' rows are lost. ([cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474), [cell 7, L62](notebook.py#L62), [cell 8, L74](notebook.py#L74))
- `ar_aging_snap` is appended, so reruns duplicate snapshots. The three writes are separate, so a mid-run failure can leave the tables inconsistent. ([cell 39, L486](notebook.py#L486), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))

## Risky areas

- A missing FX rate is only counted. A NaN receipt amount can poison referenced invoice balances, or produce no line at all because the remainder comparisons are false. ([cell 18, L192](notebook.py#L192), [cell 26, L296-L297](notebook.py#L296-L297), [cell 30, L378](notebook.py#L378))
- REF allocation checks neither dispute, customer, nor company, so referenced disputed or other customers' invoices get paid and possibly written off. ([cell 26, L292-L299](notebook.py#L292-L299), [cell 30, L377](notebook.py#L377))
- `apply_fifo` is not FIFO: it pays the largest open balance first. `alloc_by_aging` is never called, so editing it changes nothing. ([cell 26, L320](notebook.py#L320), [cell 23, L242](notebook.py#L242))
- Conversion uses each currency's latest rate in the file, not the value-date rate; `fx2` is computed but its join is commented out. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L186](notebook.py#L186))
- Customer identification picks arbitrarily among multiple matches, both for several referenced invoices (`first`) and for shared aliases (`dropDuplicates`). ([cell 13, L126](notebook.py#L126), [cell 13, L129](notebook.py#L129))
- Overrides are not deduplicated, so repeated `rcpt_id` rows multiply receipts; the duplicate check only warns, and allocation would apply that cash again. ([cell 13, L132](notebook.py#L132), [cell 19, L204-L205](notebook.py#L204-L205), [cell 30, L368-L370](notebook.py#L368-L370))
- A clean run can stop at cell 27 when every receipt is identified, because `createDataFrame` gets an empty pandas frame without a schema. ([cell 27, L345](notebook.py#L345), [cell 27, L347](notebook.py#L347))
- Receipts with non-positive or unparsed amounts, null or future value dates, or unmapped bank accounts are dropped without being listed. ([cell 7, L57](notebook.py#L57), [cell 7, L60](notebook.py#L60))

## How to check a change is safe

- Stub `notify_ar` and `log_run` before testing: `dry=Y` does not gate them, and the notification includes suspense payer names. ([cell 43, L530](notebook.py#L530), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- Do not trust `recon mismatches: 0`: cell 32 first pushes any receipt difference into its last line. Inspect the difference count and maximum printed at L400. ([cell 32, L400](notebook.py#L400), [cell 32, L403](notebook.py#L403))
- Assert every `rp.rcpt_id` appears in `ln`, `r_rate` and `i_rate` have no nulls, and per-invoice allocations plus write-offs never exceed `open_usd`; `check_bal` only prints. ([cell 26, L338-L341](notebook.py#L338-L341), [cell 30, L383](notebook.py#L383), [cell 18, L192](notebook.py#L192))
- Count null `val_dt` before cell 7; `dq["rcpt_no_dt"]` is always zero because the date filter has already removed those rows. ([cell 7, L57](notebook.py#L57), [cell 19, L198](notebook.py#L198))
- In dry runs, inspect `out`, not the SQL cells, which read the saved table. Exit `status` is hard-coded `ok`. ([cell 45, L541](notebook.py#L541), [cell 47, L551](notebook.py#L551))
