# cash_application_engine.py: For an AI coding agent

## Invariants

- Keep allocation arithmetic in USD: each receipt starts with `rem = amt_usd`, and invoice balances are loaded from `open_usd`. ([cell 30, L370](notebook.py#L370), [cell 25, L277](notebook.py#L277))
- Preserve or deliberately change the match order: REF always runs first, EXACT runs only if REF added no line and `cust` is set, and FIFO runs only if `rem > TOL` and `cust` is set. ([cell 30, L372-L376](notebook.py#L372-L376))
- Do not assume disputed invoices are never paid. EXACT and FIFO exclude them, but `apply_ref` checks only that the document exists and has a positive balance, with no dispute, customer, pool or company test. ([cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319), [cell 26, L292-L296](notebook.py#L292-L296))
- "FIFO" is not oldest-first: it consumes the largest remaining balance first. EXACT picks the earliest `doc_dt` among balances within `EX_TOL` of the remainder. ([cell 26, L320](notebook.py#L320), [cell 26, L305](notebook.py#L305), [cell 26, L308-L309](notebook.py#L308-L309))
- Customer identity takes precedence in the order override, then invoice reference, then normalized name. The reference and name picks use `first` and `dropDuplicates` with no explicit ordering, so ambiguous matches have no defined winner. ([cell 14, L137](notebook.py#L137), [cell 13, L126](notebook.py#L126), [cell 13, L129](notebook.py#L129))
- All conversions use the latest rate per currency in the file, regardless of value date or `run_dt`. The value-date rate `fx2` is computed, but the join that would apply it is commented out. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L186](notebook.py#L186))

## Shared state and ordering

- Run cell 29 before cell 30. `TOL` starts at 0.5 and is reassigned to 5.0 in cell 29, so skipping that cell changes both the FIFO gate and the write-off threshold. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- Re-run cell 25 before re-running cell 30. Cell 30 resets `lines`, but the allocation functions deplete the global `bal` in place. ([cell 30, L366](notebook.py#L366), [cell 26, L297](notebook.py#L297), [cell 25, L277](notebook.py#L277))
- Receipt processing order determines who consumes shared invoices: `rp` is sorted by `val_dt`, then `rcpt_id`, before the loop. ([cell 30, L367-L368](notebook.py#L367-L368))
- Cell 38 derives post-allocation balances from the mutated `bal`, and cell 39 builds the aging snapshot from those `ip` columns. Run them in that order, after cell 30. ([cell 38, L466](notebook.py#L466), [cell 39, L478-L479](notebook.py#L478-L479))
- Cell 18 joins new columns onto `rr` and reassigns it. Rebuild `rr` from cell 14 before re-running cell 18, or `r_rate` is joined a second time. ([cell 18, L185](notebook.py#L185), [cell 14, L136](notebook.py#L136))
- `dry` guards only the three table writes. `notify_ar` and `log_run` are called even on dry runs. ([cell 37, L458-L459](notebook.py#L458-L459), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))

## Risky areas

- Do not run `dry=N` for a single company without handling replacement. Inputs are filtered to `co_f`, but both `alloc_lines` and `open_items_after` are overwritten as whole tables, and `alloc_lines` may also have its schema replaced. ([cell 7, L62](notebook.py#L62), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- `ar_aging_snap` is appended, so each repeated `dry=N` run adds another set of rows, including for the same `run_dt`. ([cell 39, L486](notebook.py#L486))
- Guard missing FX rates before changing allocation. Null rates are only counted and printed, while `apply_ref`'s `<= 0` tests and `min` do not explicitly reject NaN amounts or balances, which can corrupt `bal` or let an unrated invoice absorb a receipt. ([cell 18, L192](notebook.py#L192), [cell 26, L290-L297](notebook.py#L290-L297))
- Check null pools: unmatched customers get a null `pool` from left joins, and `pools` groups invoices by that value without excluding nulls. A null-pool receipt with a `cust` can therefore reach unrelated null-pool invoices. ([cell 18, L189](notebook.py#L189), [cell 25, L281](notebook.py#L281), [cell 26, L317-L319](notebook.py#L317-L319))
- Duplicate receipt rows, for example from repeated `rcpt_id` values in the override file, are not removed. The duplicate check only prints a warning and execution continues into allocation. ([cell 13, L132](notebook.py#L132), [cell 19, L204-L205](notebook.py#L204-L205))
- Do not treat a clean reconciliation as proof of correct allocation. Cell 32 pushes any nonzero receipt difference, whatever its size, into the last non-WO line before the checks run. ([cell 32, L399](notebook.py#L399), [cell 32, L402-L403](notebook.py#L402-L403))
- Editing `MAX_WO` or `alloc_by_aging` changes nothing, since neither is used. Write-offs are limited per touched document by `TOL`. ([cell 4, L34](notebook.py#L34), [cell 23, L242](notebook.py#L242), [cell 26, L333-L334](notebook.py#L333-L334))

## How to check a change is safe

- Run with `dry=Y` first, and account for its side effects: stub or disable the AR notification and run logging if they must not fire. ([cell 3, L21](notebook.py#L21), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- Inspect cell 32's maximum difference, not only cell 34's mismatch count, because cell 32 first moves each nonzero difference onto a non-WO line. A nonzero plug count can come from per-line rounding alone; for differences larger than rounding explains, check causes including duplicate `rcpt_id` rows multiplying lines in the merge. ([cell 31, L388](notebook.py#L388), [cell 31, L390](notebook.py#L390), [cell 32, L400](notebook.py#L400), [cell 32, L403](notebook.py#L403), [cell 34, L425](notebook.py#L425))
- Separately assert that every `rp.rcpt_id` appears in `ln`. A receipt with no lines gets a missing `alloc`, which the `> 0.001` mismatch filter does not select. ([cell 34, L422-L424](notebook.py#L422-L424))
- Confirm `check_bal()` returns 0, and also assert that no `bal` value or `ln.amt_usd` is NaN. `check_bal` only selects values below -0.005. ([cell 26, L338](notebook.py#L338), [cell 30, L383](notebook.py#L383))
- Compare the line-type summary, the `id_src` by `typ` table and the fully-applied rate with a baseline from the same inputs. ([cell 34, L428-L429](notebook.py#L428-L429), [cell 35, L435-L436](notebook.py#L435-L436), [cell 35, L439](notebook.py#L439))
- Do not use the SQL cells to validate a dry run. They read the persisted `alloc_lines` table, which a dry run does not write. ([cell 37, L462](notebook.py#L462), [cell 45, L541](notebook.py#L541), [cell 46, L547](notebook.py#L547))
