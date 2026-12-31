# cash_application_engine.py: For a new developer

## Overview

- The notebook allocates bank receipts to open customer invoices in USD. For each receipt it tries `apply_ref`, `apply_exact` and `apply_fifo`, writes off small invoice residuals, then records any remainder as unapplied or suspense. ([cell 30, L372-L382](notebook.py#L372-L382))
- Widget `dry` defaults to `Y`, so a default run computes everything but skips the three Delta table writes. Set it to `N` to save. ([cell 3, L21](notebook.py#L21), [cell 37, L458-L459](notebook.py#L458-L459), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486))

## Structure

- Spark prepares receipts (`rr`) and open items (`oi2`). Both are then pulled to the driver as pandas frames `rp` and `ip`, and allocation runs there one receipt at a time. ([cell 24, L271-L272](notebook.py#L271-L272), [cell 30, L368](notebook.py#L368))
- The allocation functions change the global `bal` (remaining USD per invoice). Rerunning the loop cell resets `lines` but not `bal`, so rerun the cell that builds `bal` first. ([cell 25, L277](notebook.py#L277), [cell 26, L297](notebook.py#L297), [cell 30, L366](notebook.py#L366))
- `get_gl_map`, `notify_ar` and `log_run` are not defined in this file. The only notebook it includes is `../shared/fin_utils`, so look for them there first. ([cell 5, L44](notebook.py#L44), [cell 33, L411](notebook.py#L411), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- `alloc_by_aging` is never called. Its oldest-first allocation, which skips disputed items, is not what the notebook runs. ([cell 23, L242-L248](notebook.py#L242-L248))

## Inputs and outputs

- With `dry` = `N`, `fin_cash.alloc_lines` and `fin_cash.open_items_after` are fully overwritten. Running with `co` set to one company therefore removes the other companies' rows and all earlier runs. ([cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474), [cell 7, L61-L62](notebook.py#L61-L62), [cell 8, L73-L74](notebook.py#L73-L74))
- `fin_cash.ar_aging_snap` is appended to with no check for an existing `run_dt`, so repeating a live run duplicates that date's aging snapshot. ([cell 39, L483-L486](notebook.py#L483-L486))
- `notify_ar` is called even in a dry run, with HTML that includes payer names and amounts for suspense receipts. The call passes no dry-run flag. ([cell 43, L530-L532](notebook.py#L530-L532))
- Five CSV files are read from the `src` folder: bank receipts, open items, customers, manual customer overrides and FX rates. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))

## Data flow

- All amounts convert to USD at the latest rate per currency in the file, even one dated after `run_dt`. The value-date rates in `fx2` are computed, but their join is commented out. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185-L187](notebook.py#L185-L187))
- A receipt's customer (`cust`) comes from the override (`OV`), then an invoice reference in the remittance text (`REF`), then a payer name or alias match (`NM`). `id_src` records which one was used. ([cell 14, L137-L141](notebook.py#L137-L141))
- When references or a name match several customers, one is picked arbitrarily: `F.first` and `dropDuplicates` have no ordering. The chosen customer can differ between runs. ([cell 13, L126-L129](notebook.py#L126-L129))
- `pool` is the customer's parent number, or its own number if it has no parent. Exact and `FIFO` matching search the whole pool, so a receipt can pay a sister company's invoice. ([cell 9, L81](notebook.py#L81), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- In the output, `amt_rc` is the amount in receipt currency and `amt_dc` the amount in invoice currency. Both are converted back from `amt_usd`. ([cell 31, L390-L391](notebook.py#L390-L391))

## Rules it applies

- `apply_ref` pays any open invoice whose number appears in the remittance text. Unlike the exact and `FIFO` steps, it checks neither dispute status nor customer pool. ([cell 26, L289-L299](notebook.py#L289-L299), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- `do_wo` writes off the remaining balance (`WO`) of an invoice this receipt touched when it is at most `TOL` USD. `MAX_WO` = 250 is never used, so it caps nothing. ([cell 26, L331-L335](notebook.py#L331-L335), [cell 4, L34](notebook.py#L34))
- Receipts are silently dropped if the amount is missing or not positive, the value date is missing or after `run_dt`, or the bank account is not in the hard-coded `bk` map. ([cell 7, L57-L60](notebook.py#L57-L60))
- Open items with zero or negative amounts, and all items of the two customers in `EXCL`, are removed. They cannot be paid and are also missing from `open_items_after` and the aging snapshot. ([cell 8, L71-L72](notebook.py#L71-L72), [cell 4, L37](notebook.py#L37))
- `apply_exact` runs only if no reference line was created and a customer is known. It takes the undisputed pool invoice within 0.01 USD that has the earliest document date. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 26, L305-L309](notebook.py#L305-L309), [cell 4, L35](notebook.py#L35))
- Money left over becomes `UNAPP` (unapplied) if the customer is known, or `SUSP` (suspense) if not. Remainders of 0.005 USD or less get no line. ([cell 30, L378-L382](notebook.py#L378-L382))

## Surprises

- `apply_fifo` is not first-in-first-out: it sorts by remaining balance, largest first, and ignores due and document dates. Its lines are still labelled `FIFO`. ([cell 26, L320-L327](notebook.py#L320-L327))
- `TOL` is set to 0.5 at the top but reset to 5.0 in a totals cell before allocation. Write-offs therefore go up to 5 USD, and remainders of 5 USD or less skip `apply_fifo`. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- A receipt with no FX rate and no matched reference gets no output line, because its missing USD amount fails every comparison. The receipt-level check `bad` misses it too, but the company check can print `CO RECON BREAK`. ([cell 18, L187](notebook.py#L187), [cell 26, L305](notebook.py#L305), [cell 30, L375](notebook.py#L375), [cell 30, L378](notebook.py#L378), [cell 34, L424](notebook.py#L424), [cell 41, L501-L502](notebook.py#L501-L502), [cell 41, L507-L508](notebook.py#L507-L508))
- The SQL cells query `fin_cash.alloc_lines` even in a dry run. They show the last saved run, or fail before the notebook's exit call if the table does not exist yet. ([cell 45, L541](notebook.py#L541), [cell 37, L461-L462](notebook.py#L461-L462))
- Duplicate `rcpt_id` values, including from repeated overrides, only print a warning. The later merge multiplies their lines, and the reconciliation `concat` should then fail on the non-unique index. ([cell 19, L204-L205](notebook.py#L204-L205), [cell 14, L136](notebook.py#L136), [cell 31, L388](notebook.py#L388), [cell 34, L422](notebook.py#L422))
- The receipt reconciliation proves little: an earlier cell adds any difference, whatever its size, to the receipt's last non-write-off line. Mismatches that remain are only printed and do not stop the write. ([cell 32, L401-L403](notebook.py#L401-L403), [cell 34, L424-L427](notebook.py#L424-L427))
- The `rcpt_no_dt` quality check is always 0, because the earlier date filter has already removed receipts with a missing `val_dt`. Unparseable dates are therefore never reported. ([cell 19, L198](notebook.py#L198), [cell 7, L57](notebook.py#L57))
