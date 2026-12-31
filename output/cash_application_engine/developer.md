# cash_application_engine.py: For a new developer

## Overview

- The notebook applies bank receipts to open customer invoices. It loads both from CSV, then loops over the receipts and tries invoice references, then an exact amount match, then a spread across the pool's invoices. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 30, L372-L376](notebook.py#L372-L376))
- Each result line has a type in `typ`: `REF`, `EXACT` or `FIFO` for cash applied to an invoice, and `WO` for a small invoice balance written off. `UNAPP` is leftover cash with a known customer, and `SUSP` is leftover cash with no customer. ([cell 26, L331-L334](notebook.py#L331-L334), [cell 30, L378-L382](notebook.py#L378-L382))
- Four widgets control a run: `src` (input folder), `run_dt` (run date, today if blank), `co` (company, default `ALL`) and `dry` (default `Y`). With the default `dry` value, the main table is not written. ([cell 3, L18-L21](notebook.py#L18-L21), [cell 3, L25-L26](notebook.py#L25-L26), [cell 37, L458-L462](notebook.py#L458-L462))
- Matching is done in USD: receipts get `amt_usd` and invoices get `open_usd`. The resulting lines are converted back to receipt currency (`amt_rc`) and document currency (`amt_dc`). ([cell 18, L187-L191](notebook.py#L187-L191), [cell 31, L390-L391](notebook.py#L390-L391))

## Structure

- Spark handles loading and preparation, then `toPandas()` pulls the data to the driver as `rp` (receipts) and `ip` (invoices). The allocation itself is a plain Python loop over `rp`. ([cell 24, L271-L272](notebook.py#L271-L272), [cell 30, L368](notebook.py#L368))
- The main Spark frames have short names: `r` is receipts, `oi` is open items, `cm` is customers, `al` is normalised customer names and aliases, and `ov` is manual overrides. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 11, L108-L111](notebook.py#L108-L111), [cell 13, L131](notebook.py#L131))
- Three dictionaries hold the allocation state: `bal` is the remaining USD balance per invoice, `meta` is the invoice attributes, and `pools` lists the invoices per customer pool. The allocation functions change the global `bal` directly, so each receipt sees what earlier receipts left. ([cell 25, L277-L281](notebook.py#L277-L281), [cell 26, L297](notebook.py#L297))
- Cell 26 defines `apply_ref`, `apply_exact`, `apply_fifo` and `do_wo` (write-off), plus `check_bal`, which counts invoices whose balance went below -0.005. A negative balance is only printed and does not stop the run. ([cell 26, L286](notebook.py#L286), [cell 26, L302](notebook.py#L302), [cell 26, L316](notebook.py#L316), [cell 26, L330](notebook.py#L330), [cell 26, L337-L341](notebook.py#L337-L341))
- The notebook runs `../shared/fin_utils`. It also calls `get_gl_map`, `notify_ar` and `log_run`, none of which are defined in this file. ([cell 5, L44](notebook.py#L44), [cell 33, L411](notebook.py#L411), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- Some code is inactive: the old v2 matching and a fuzzy name matcher are commented out. `alloc_by_aging` is defined but never called in this file. ([cell 15, L148](notebook.py#L148), [cell 20, L210-L211](notebook.py#L210-L211), [cell 23, L242](notebook.py#L242))

## Inputs and outputs

- Five CSV files are read from the `src` folder: `bank_receipts.csv`, `open_items.csv`, `customers.csv`, `ar_overrides.csv` and `fx_rates.csv`. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))
- When `dry` is `N`, the allocation lines replace the whole of `fin_cash.alloc_lines` (variable `tgt`), including its schema. Earlier runs are not kept in the table's current contents. ([cell 4, L38](notebook.py#L38), [cell 37, L458-L459](notebook.py#L458-L459))
- When `dry` is `N`, `fin_cash.open_items_after` is also fully overwritten. It holds each invoice's balance after allocation and a status of `CLEARED`, `PARTIAL` or `OPEN`. ([cell 38, L469-L474](notebook.py#L469-L474))
- When `dry` is `N`, an aging snapshot of the remaining balances by pool is appended to `fin_cash.ar_aging_snap`. Nothing removes existing rows for the same `run_dt`, so rerunning a date adds a second set. ([cell 39, L481-L486](notebook.py#L481-L486))
- The notebook passes an HTML summary to `notify_ar` and run counts to `log_run`. It then exits with JSON whose `status` is always `ok`, even when the `bad` count of reconciliation mismatches is above zero. ([cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536), [cell 47, L551](notebook.py#L551))
- The closing SQL cells query `fin_cash.alloc_lines` whatever the `dry` setting. In a dry run they therefore show what the table already held, not this run's result. ([cell 37, L458-L462](notebook.py#L458-L462), [cell 45, L541](notebook.py#L541), [cell 46, L547](notebook.py#L547))

## Data flow

- Receipts are cleaned first: commas are stripped from `amt`, and `val_dt` (value date) is parsed as `yyyy-MM-dd` or `dd/MM/yyyy`. The company `co` is then looked up from the bank account through the `bk` dictionary. ([cell 6, L49-L50](notebook.py#L49-L50), [cell 7, L58-L59](notebook.py#L58-L59))
- Two UDFs prepare the matching keys. `get_refs` extracts standalone 8-digit numbers starting with 9 from `remit_txt` into `refs`, and `nrm` normalises the payer name into `pn`. ([cell 10, L102](notebook.py#L102), [cell 12, L117-L118](notebook.py#L117-L118))
- The customer `cust` is taken from the override first, then from a referenced invoice, then from the payer name. `id_src` records which one was used as `OV`, `REF` or `NM`. ([cell 14, L137-L141](notebook.py#L137-L141))
- Receipts and invoices are linked to a `pool`, which is the customer's `parent_no`, or its own `cust_no` when there is no parent. Exact and FIFO matching can therefore pay invoices of related customers. ([cell 9, L81](notebook.py#L81), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- Receipts are processed in order of `val_dt`, then `rcpt_id`. Because invoice balances are used up along the way, this order decides which receipt gets a contested invoice. ([cell 30, L367-L368](notebook.py#L367-L368), [cell 26, L297](notebook.py#L297))
- The list `lines` becomes the pandas frame `ln`, which is joined back to receipt and invoice attributes. Each line then gets a `gl` value from its company's map: `REF`, `EXACT` and `FIFO` use the key `AR`, and other types use their own name. ([cell 31, L387-L389](notebook.py#L387-L389), [cell 33, L413-L415](notebook.py#L413-L415))

## Rules it applies

- Receipts are dropped unless the amount is positive, the value date is on or before `run_dt`, and the bank account is one of the four in `bk`. If a company is selected, receipts of other companies are dropped too. ([cell 7, L57-L62](notebook.py#L57-L62), [cell 4, L36](notebook.py#L36))
- Open items are kept only if `open_amt` is above zero and the customer is not in the hard-coded `EXCL` list (`C10077`, `C10412`). `EXCL` is applied to invoices only here, so it does not itself remove receipts. ([cell 4, L37](notebook.py#L37), [cell 8, L71-L72](notebook.py#L71-L72))
- `apply_ref` pays the referenced invoices in the order they appear in the text, up to each balance. It does not check dispute status, customer or pool, whereas the exact and FIFO steps skip disputed invoices. ([cell 26, L289-L299](notebook.py#L289-L299), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- The exact match runs only if the reference step produced no line and the customer is known. It needs an undisputed invoice in the pool within 0.01 USD (`EX_TOL`), and takes the one with the earliest `doc_dt` if several fit. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 26, L305-L309](notebook.py#L305-L309), [cell 4, L35](notebook.py#L35))
- `apply_fifo` runs only when more than `TOL` USD is left and the customer is known. A smaller remainder above 0.005 is not spread over invoices and is booked as `UNAPP`, or as `SUSP` if there is no customer. ([cell 30, L375-L382](notebook.py#L375-L382))
- `do_wo` writes off an invoice's remaining balance when it is above 0.005 and at most `TOL`. It considers only invoices that the current receipt has just paid. ([cell 26, L331-L335](notebook.py#L331-L335))
- Allocation does not compare the receipt's company (`co`) with the invoice's company (`co_cd`). With `co` set to `ALL`, cash received by one company can pay another company's invoice. ([cell 25, L280-L281](notebook.py#L280-L281), [cell 30, L372-L376](notebook.py#L372-L376), [cell 8, L73-L74](notebook.py#L73-L74))
- The summary flags customers in group `KEY` whose total unapplied cash exceeds 10,000 USD. ([cell 40, L490-L492](notebook.py#L490-L492))

## Surprises

- `TOL` is set to 0.5 at the top but reset to 5.0 in a reporting cell just before the allocation loop. The write-off limit and FIFO threshold in force are therefore 5.0 USD, and editing the first value has no effect on them. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- `apply_fifo` is not first-in, first-out: it sorts invoices by remaining balance, largest first, and uses no date. The commented-out v2 code did order by `due_dt`. ([cell 26, L320](notebook.py#L320), [cell 15, L158](notebook.py#L158))
- `MAX_WO = 250.0` looks like a write-off cap but is never used. The only upper limit in `do_wo` is `TOL`, applied per invoice, with no cap on the total. ([cell 4, L34](notebook.py#L34), [cell 26, L333-L334](notebook.py#L333-L334))
- `fx2` finds the rate as of each receipt's value date, but the join that would use it is commented out. Conversion uses `fx1`, the latest rate per currency in the file, with no check against `run_dt`. ([cell 17, L178-L180](notebook.py#L178-L180), [cell 18, L185-L186](notebook.py#L185-L186), [cell 16, L172-L173](notebook.py#L172-L173))
- Running for a single company with `dry` set to `N` still overwrites all of `fin_cash.alloc_lines` and `fin_cash.open_items_after`. The other companies' rows are lost from the current tables. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 8, L73-L74](notebook.py#L73-L74), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- `dry` guards only the table writes. `notify_ar` and `log_run` are called in a dry run too, and the HTML built here does not say that the run was dry. ([cell 43, L525-L532](notebook.py#L525-L532), [cell 44, L536](notebook.py#L536))
- The data quality count `rcpt_no_dt` will always be 0. Receipts with an empty or unparseable `val_dt` were already dropped by the earlier date filter, so the check cannot reveal them. ([cell 7, L57](notebook.py#L57), [cell 19, L198](notebook.py#L198))
- Any difference between a receipt and its lines, whatever its size, is added to the receipt's last non-`WO` line before the reconciliation check runs. A clean "recon mismatches" count is therefore weak evidence that the allocation was right. ([cell 32, L398-L403](notebook.py#L398-L403), [cell 34, L421-L425](notebook.py#L421-L425))
