# cash_application_engine.py: For a new developer

## Overview

- This cash application notebook allocates bank receipts to open invoices in USD, producing allocation lines typed REF, EXACT, FIFO, WO (write-off), UNAPP (unapplied) or SUSP (no customer). ([cell 30, L372](notebook.py#L372), [cell 26, L334](notebook.py#L334), [cell 30, L380-L382](notebook.py#L380-L382))
- Widgets set the source folder `src`, cut-off date `run_dt` (blank means today), company filter `co`, and `dry` (default Y), which gates the table writes. ([cell 3, L18-L21](notebook.py#L18-L21), [cell 3, L26](notebook.py#L26), [cell 37, L458](notebook.py#L458))

## Structure

- Spark prepares `r` (receipts), `oi` (open invoices), `cm` (customers) and `al` (name aliases); pandas copies `rp` (receipts) and `ip` (invoices) then feed a row-by-row allocation loop. ([cell 6, L48](notebook.py#L48), [cell 11, L108](notebook.py#L108), [cell 24, L271-L272](notebook.py#L271-L272), [cell 30, L368](notebook.py#L368))
- The allocation state is `bal` (remaining USD per invoice), `meta` (invoice attributes) and `pools` (invoices per parent customer, or the customer itself if it has no parent). ([cell 25, L277-L278](notebook.py#L277-L278), [cell 25, L281](notebook.py#L281), [cell 9, L81](notebook.py#L81))
- The loop depletes `bal` in place, so rerunning cell 30 without first rebuilding `bal` (cell 25) allocates against already-reduced balances. ([cell 25, L277](notebook.py#L277), [cell 26, L297](notebook.py#L297), [cell 30, L366](notebook.py#L366))
- Leftovers with no effect on allocation include the commented-out v2 and fuzzy matching, `fx2` (value-date rates, its join commented out), and the never-called `alloc_by_aging`. ([cell 15, L148](notebook.py#L148), [cell 20, L230](notebook.py#L230), [cell 18, L186](notebook.py#L186), [cell 23, L242](notebook.py#L242))

## Inputs and outputs

- Inputs under `src` are bank_receipts.csv, open_items.csv and customers.csv, plus the files for manual customer overrides (ar_overrides.csv) and exchange rates (fx_rates.csv). ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))
- With `dry`=N, allocation lines overwrite `fin_cash.alloc_lines` (`tgt`), schema included, and post-run invoice status overwrites `fin_cash.open_items_after`. ([cell 4, L38](notebook.py#L38), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- The aging snapshot `fin_cash.ar_aging_snap` is appended, so rerunning the same `run_dt` with `dry`=N adds its rows again. ([cell 39, L483](notebook.py#L483), [cell 39, L486](notebook.py#L486))
- The final SQL cells query the saved `fin_cash.alloc_lines`, so after a dry run they do not show this run's lines. ([cell 37, L462](notebook.py#L462), [cell 45, L541](notebook.py#L541), [cell 46, L547](notebook.py#L547))

## Data flow

- Customer `cust` is the first available of override `c_ov`, invoice-reference match `c_ref` (8-digit numbers starting 9 in `remit_txt`), then payer-name match `c_nm`; `id_src` records OV, REF or NM. ([cell 10, L102](notebook.py#L102), [cell 14, L137-L138](notebook.py#L137-L138))
- When several customers match, `c_ref` takes `first` and `c_nm` keeps one via `dropDuplicates`, both without ordering; ambiguous aliases are only counted in `multi_alias`. ([cell 13, L126](notebook.py#L126), [cell 13, L129](notebook.py#L129), [cell 19, L202](notebook.py#L202))
- Receipts and invoices convert to USD at each currency's latest rate in the file, not limited by `run_dt` or value date. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L187](notebook.py#L187), [cell 18, L191](notebook.py#L191))
- Lines `ln` get receipt-currency `amt_rc`, invoice-currency `amt_dc` and a `gl` account from `get_gl_map` (REF, EXACT and FIFO map to "AR"). ([cell 31, L390-L391](notebook.py#L390-L391), [cell 33, L411](notebook.py#L411), [cell 33, L413](notebook.py#L413))

## Rules it applies

- Receipts are dropped without a message if `amt` is not positive, `val_dt` is after `run_dt` or unparsed, or `bank_acct` is not in `bk`; so `rcpt_no_dt` is always zero. ([cell 7, L57](notebook.py#L57), [cell 7, L60](notebook.py#L60), [cell 19, L198](notebook.py#L198))
- REF pays any referenced invoice in `bal`, even if disputed or belonging to another customer; EXACT and FIFO skip disputed invoices. ([cell 26, L292-L296](notebook.py#L292-L296), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- EXACT runs only if REF created no line: among pool invoices within 0.01 USD (`EX_TOL`) of the remainder, it takes the earliest `doc_dt`. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 26, L305](notebook.py#L305), [cell 26, L308-L309](notebook.py#L308-L309))
- EXACT and FIFO search the whole customer pool without comparing company codes, so with `co`=ALL a receipt can clear another company's invoice. ([cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319), [cell 25, L280-L281](notebook.py#L280-L281))
- Invoices of customers C10077 and C10412 (`EXCL`) are removed before matching and allocation. ([cell 4, L37](notebook.py#L37), [cell 8, L72](notebook.py#L72))
- Name normaliser `nrm` removes suffixes by plain substring replacement, so " CO" or " INC" is also cut from the start of longer words, affecting name matching. ([cell 10, L92-L93](notebook.py#L92-L93), [cell 13, L128](notebook.py#L128))

## Surprises

- `dry`=Y is not side-effect free: `notify_ar` still receives HTML with suspense payer names and amounts, and `log_run` is still called. ([cell 43, L530](notebook.py#L530), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- A single-company run with `dry`=N overwrites both `alloc_lines` and `open_items_after` with only that company's data, removing other companies' rows. ([cell 7, L62](notebook.py#L62), [cell 8, L74](notebook.py#L74), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- "FIFO" is not first-in-first-out: it pays the largest remaining balance first, ignoring invoice and due dates. ([cell 26, L320](notebook.py#L320))
- `TOL` starts at 0.5 but becomes 5.0 before allocation. `do_wo` writes off 0.005–5 USD balances on invoices the receipt just allocated to, and FIFO needs over 5 USD remaining. `MAX_WO` is unused. ([cell 4, L33](notebook.py#L33), [cell 4, L34](notebook.py#L34), [cell 29, L361](notebook.py#L361), [cell 26, L331](notebook.py#L331), [cell 26, L333](notebook.py#L333), [cell 30, L375](notebook.py#L375))
- Before reconciliation, cell 32 plugs per-receipt differences into the last non-`WO` line, which can hide allocation errors. Remaining mismatches are only printed or counted in `bad`, and the exit status is still "ok". ([cell 32, L403](notebook.py#L403), [cell 34, L425](notebook.py#L425), [cell 41, L508](notebook.py#L508), [cell 47, L551](notebook.py#L551))
- A missing FX rate is only counted. A receipt without one has a NaN amount: it gets no UNAPP/SUSP line, and referencing an invoice turns that invoice's balance into NaN. ([cell 18, L192](notebook.py#L192), [cell 26, L296-L297](notebook.py#L296-L297), [cell 30, L378](notebook.py#L378))
- Duplicate `rcpt_id` rows, for example from several overrides for one receipt, are each allocated; the duplicate check only prints a warning. ([cell 14, L136](notebook.py#L136), [cell 19, L204-L205](notebook.py#L204-L205), [cell 30, L368-L370](notebook.py#L368-L370))
