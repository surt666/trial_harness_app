# cash_application_engine.py: For a new developer

## Overview

- The notebook titles itself "cash app v3". It reads bank receipts and open invoices ("open items") as CSV files, which it then matches and allocates. ([cell 1, L3](notebook.py#L3), [cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67))
- Allocation is a row-by-row pandas loop. Each receipt goes through `apply_ref` (document numbers found in the remittance text), then possibly `apply_exact` and `apply_fifo`, then `do_wo` (small write-offs). ([cell 30, L368](notebook.py#L368), [cell 30, L372](notebook.py#L372), [cell 30, L374](notebook.py#L374), [cell 30, L376](notebook.py#L376), [cell 30, L377](notebook.py#L377))
- The `dry` widget defaults to "Y". The allocation table `tgt` (`fin_cash.alloc_lines`) is written only when `dry` is "N". ([cell 3, L21](notebook.py#L21), [cell 37, L458-L459](notebook.py#L458-L459), [cell 4, L38](notebook.py#L38))

## Structure

- Setup defines the widgets `src`, `run_dt`, `co` (company) and `dry`; an empty `run_dt` becomes today's date. It then runs `../shared/fin_utils`. ([cell 3, L18-L21](notebook.py#L18-L21), [cell 3, L25-L26](notebook.py#L25-L26), [cell 5, L44](notebook.py#L44))
- Constants include `bk` (bank account to company code), `EXCL` (excluded customer numbers), `EX_TOL` (exact-match tolerance) and `TOL` (a threshold that is reassigned later). ([cell 4, L33](notebook.py#L33), [cell 4, L35-L37](notebook.py#L35-L37), [cell 29, L361](notebook.py#L361))
- The allocation helpers `apply_ref`, `apply_exact`, `apply_fifo`, `do_wo` and `check_bal` work on the shared dictionaries `bal` (USD balance per document), `meta` (invoice fields) and `pools` (documents per customer pool). ([cell 25, L277-L279](notebook.py#L277-L279), [cell 26, L286](notebook.py#L286), [cell 26, L337](notebook.py#L337))
- Of the two functions in the aging cell, `alloc_by_aging` is never called in this file. `aging_rpt` is used later for the aging snapshot. ([cell 23, L242](notebook.py#L242), [cell 23, L263](notebook.py#L263), [cell 39, L481](notebook.py#L481))
- The old v2 matching code and a fuzzy name matcher (`difflib`) are commented out. The fuzzy one is noted as parked because of false positives. ([cell 15, L148-L149](notebook.py#L148-L149), [cell 20, L209](notebook.py#L209), [cell 20, L230](notebook.py#L230))

## Inputs and outputs

- Besides receipts and open items, inputs under `src` are `customers.csv` (`cm`), `ar_overrides.csv` (`ov`, manual receipt-to-customer assignments) and `fx_rates.csv` (`fx`). ([cell 9, L80](notebook.py#L80), [cell 13, L131-L132](notebook.py#L131-L132), [cell 16, L169](notebook.py#L169))
- With `dry` = "N", `fin_cash.alloc_lines` is overwritten, including its schema, with `out`, the allocation lines plus a load timestamp `ld_ts`. ([cell 36, L453](notebook.py#L453), [cell 37, L459](notebook.py#L459))
- Also only when `dry` is "N", `fin_cash.open_items_after` (post-allocation invoice balances) is overwritten. ([cell 38, L473-L474](notebook.py#L473-L474))
- Also only when `dry` is "N", the aging snapshot is appended to `fin_cash.ar_aging_snap`, so rerunning adds more rows. ([cell 39, L485-L486](notebook.py#L485-L486))
- An HTML summary is passed to `notify_ar`, run statistics go to `log_run`, and the notebook exits with a JSON result. Neither call is inside a `dry` check. ([cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536), [cell 47, L551](notebook.py#L551))

## Data flow

- Receipts `r` get a numeric `amt`, a parsed `val_dt` (value date, two accepted formats), a company `co` from `bk`, extracted `refs` and a normalised payer name `pn`. ([cell 6, L49-L50](notebook.py#L49-L50), [cell 7, L59](notebook.py#L59), [cell 12, L117-L118](notebook.py#L117-L118))
- Customer candidates are `c_ref` (the first customer among invoices matching the refs) and `c_nm` (exact match of `pn` against the alias and name list `al`). When several qualify, no ordering decides which one is kept. ([cell 13, L124-L126](notebook.py#L124-L126), [cell 13, L128-L129](notebook.py#L128-L129))
- In `rr`, the customer `cust` is chosen as override, then reference, then name, and `id_src` records which (`OV`, `REF`, `NM` or null). `pool` is the parent customer number if present, otherwise the customer's own. ([cell 14, L137](notebook.py#L137), [cell 14, L138-L141](notebook.py#L138-L141), [cell 9, L81](notebook.py#L81))
- Receipt and invoice amounts are converted to USD (`amt_usd`, `open_usd`), then collected to pandas as `rp` (receipts) and `ip` (invoices). ([cell 18, L187](notebook.py#L187), [cell 18, L191](notebook.py#L191), [cell 24, L271](notebook.py#L271), [cell 24, L272](notebook.py#L272))
- The `lines` list becomes DataFrame `ln`, with `amt_rc` (amount in receipt currency), `amt_dc` (in document currency) and a per-receipt line number. ([cell 31, L387](notebook.py#L387), [cell 31, L390-L392](notebook.py#L390-L392))
- Each line gets a GL value `gl` from `get_gl_map` for its company. `REF`, `EXACT` and `FIFO` use the `AR` key, while other types use their own name as the key. ([cell 33, L411](notebook.py#L411), [cell 33, L413-L414](notebook.py#L413-L414))

## Rules it applies

- Receipts are dropped if `amt` is not positive or `val_dt` is after `run_dt` (null values fail these filters too), or if the bank account is not in `bk`. A specific `co` selection also filters by company. ([cell 7, L57](notebook.py#L57), [cell 7, L60-L62](notebook.py#L60-L62))
- Invoices are kept only if `open_amt` is positive and the customer is not in `EXCL` (C10077, C10412), and are filtered by company when `co` is not ALL. ([cell 8, L71-L72](notebook.py#L71-L72), [cell 8, L73-L74](notebook.py#L73-L74), [cell 4, L37](notebook.py#L37))
- A reference in the remittance text is a standalone 8-digit number starting with 9. Receipts are processed in order of `val_dt`, then `rcpt_id`, so earlier ones consume balances first. ([cell 10, L102](notebook.py#L102), [cell 30, L367](notebook.py#L367))
- `apply_exact` runs only if `apply_ref` added no line and a customer is known. It picks an undisputed pool invoice whose balance is within `EX_TOL` (0.01 USD) of the remainder, taking the oldest `doc_dt` first. ([cell 30, L373](notebook.py#L373), [cell 26, L305](notebook.py#L305), [cell 26, L308-L309](notebook.py#L308-L309))
- The pool-wide `apply_fifo` step runs only if the remainder exceeds `TOL` and a customer is known. Any remainder above 0.005 becomes `UNAPP` (customer known) or `SUSP` (no customer). ([cell 30, L375](notebook.py#L375), [cell 30, L378-L382](notebook.py#L378-L382))
- `do_wo` writes off (`WO`) any balance above 0.005 and at most `TOL` on a document this receipt paid. `MAX_WO` = 250.0 is never used. ([cell 26, L331](notebook.py#L331), [cell 26, L333-L335](notebook.py#L333-L335), [cell 4, L34](notebook.py#L34))
- The data-quality counts in `dq` are printed, and only duplicate receipts trigger a warning. `rcpt_no_dt` should always be 0, because null dates were already filtered out of `r`. ([cell 19, L203-L205](notebook.py#L203-L205), [cell 19, L198](notebook.py#L198), [cell 7, L57](notebook.py#L57))

## Surprises

- `apply_fifo` is not first-in-first-out: it sorts by `-bal[d]`, so the largest open balance is paid first, regardless of date. ([cell 26, L316](notebook.py#L316), [cell 26, L320](notebook.py#L320))
- `TOL` starts at 0.5 but is reset to 5.0 in a diagnostics cell before the allocation loop. In a top-to-bottom run, both the write-off limit and the FIFO threshold are therefore 5.0 (USD balances). ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- `apply_ref` checks neither the dispute flag nor the customer or pool, unlike the dispute and pool limits in `apply_exact` and `apply_fifo`. A quoted document number can therefore pay a disputed invoice or another customer's invoice. ([cell 26, L292-L296](notebook.py#L292-L296), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- A value-date FX rate (`fx2`) is computed but only counted, and the join that would use it is commented out. Conversions use the latest rate per currency in the file (`fx1`), with no limit on `run_dt`. ([cell 17, L181](notebook.py#L181), [cell 18, L186](notebook.py#L186), [cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185](notebook.py#L185))
- Before reconciliation, every nonzero difference between a receipt and its non-`WO` lines, of any size, is added to the last such line's `amt_rc`. The later mismatch check therefore tests figures that were already forced to agree. ([cell 32, L399](notebook.py#L399), [cell 32, L403](notebook.py#L403), [cell 34, L424](notebook.py#L424))
- The overwrite of `alloc_lines` replaces all earlier runs. Running with one company selected leaves only that company's lines in the table. ([cell 7, L62](notebook.py#L62), [cell 37, L459](notebook.py#L459))
- A dry run still calls `notify_ar`. The final SQL cells query the saved `fin_cash.alloc_lines` table, so in a dry run they do not show the current run's lines. ([cell 43, L532](notebook.py#L532), [cell 37, L462](notebook.py#L462), [cell 45, L541](notebook.py#L541))
- `nrm` strips company suffixes with plain substring replacement, not whole words. For example, " CO" is also removed from the start of any later word beginning with "CO". ([cell 10, L92-L93](notebook.py#L92-L93))
