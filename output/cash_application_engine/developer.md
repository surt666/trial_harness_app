# cash_application_engine.py: For a new developer

## Overview

- The notebook allocates bank receipts to customer open items. For each receipt it tries references first (`apply_ref`), then an exact amount match (`apply_exact`), then a spread over the remaining items (`apply_fifo`); the last two run only under conditions. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 30, L372-L376](notebook.py#L372-L376))
- Money left over above 0.005 USD becomes an `UNAPP` (unapplied) line if the receipt has a customer, or a `SUSP` (suspense) line if it has none. ([cell 30, L378-L382](notebook.py#L378-L382))
- Four widgets control a run: `src` (input folder), `run_dt` (run date, today if blank), `co` (company, default `ALL`) and `dry` (dry run, default `Y`). With the default `dry` value, no tables are written. ([cell 3, L18-L26](notebook.py#L18-L26), [cell 37, L458-L462](notebook.py#L458-L462))
- The header calls this version 3 and says not to use the v2 notebook. The old v2 matching is still in the file, but it is fully commented out. ([cell 1, L3-L4](notebook.py#L3-L4), [cell 15, L148](notebook.py#L148))

## Structure

- The first half prepares data in Spark. Receipts and open items are then pulled to the driver as the pandas frames `rp` and `ip`, and receipts are allocated one at a time in a Python loop. ([cell 24, L271-L272](notebook.py#L271-L272), [cell 30, L368](notebook.py#L368))
- The allocation functions share global dictionaries: `bal` (remaining USD per document), `meta` (document attributes) and `pools` (documents per customer pool). They change `bal` in place, so each receipt sees what earlier receipts left. ([cell 25, L277-L281](notebook.py#L277-L281), [cell 26, L297](notebook.py#L297))
- Two helpers are wrapped as Spark UDFs: `nrm` normalises names and `get_refs` extracts document numbers from remittance text. ([cell 10, L97](notebook.py#L97), [cell 10, L104](notebook.py#L104))
- The notebook runs `../shared/fin_utils`. It also calls `get_gl_map`, `notify_ar` and `log_run`, none of which is defined in this file. ([cell 5, L44](notebook.py#L44), [cell 33, L411](notebook.py#L411), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- Some code is inactive: `alloc_by_aging` is defined but never used in this file, and a fuzzy name-matching block is commented out and marked as parked because of false positives. ([cell 23, L242](notebook.py#L242), [cell 20, L230](notebook.py#L230))

## Inputs and outputs

- Five CSV files are read from `src`: `bank_receipts.csv`, `open_items.csv`, `customers.csv`, `ar_overrides.csv` (receipt-to-customer overrides) and `fx_rates.csv`. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))
- When `dry` is `N`, the allocation lines replace the whole of `fin_cash.alloc_lines` (variable `tgt`), including its schema. ([cell 4, L38](notebook.py#L38), [cell 37, L458-L459](notebook.py#L458-L459))
- When `dry` is `N`, `fin_cash.open_items_after` is also overwritten. It holds each loaded open item's amount before and after allocation, plus a status. ([cell 38, L471-L474](notebook.py#L471-L474))
- When `dry` is `N`, an aging snapshot by pool is appended to `fin_cash.ar_aging_snap`. It covers items with more than 0.005 USD still open. ([cell 39, L480-L486](notebook.py#L480-L486))
- In the allocation output, `amt_rc` is the amount in the receipt's currency, `amt_dc` is the amount in the document's currency and `amt_usd` is the USD amount. `ln` is the line number within a receipt and `typ` is the allocation type. ([cell 31, L390-L392](notebook.py#L390-L392), [cell 36, L450](notebook.py#L450))
- The notebook exits with a JSON string holding receipt, line and mismatch counts. Its `status` is hard-coded to `ok`, so a caller must check `bad` to detect reconciliation mismatches. ([cell 47, L551](notebook.py#L551))

## Data flow

- Receipts (`r`) have commas stripped from `amt`, and `val_dt` (value date) is parsed in either of two formats. The company `co` is then derived from the bank account through the hard-coded map `bk`. ([cell 6, L49-L50](notebook.py#L49-L50), [cell 4, L36](notebook.py#L36), [cell 7, L59](notebook.py#L59))
- Each customer gets a `pool`, which is its parent number or, if that is missing, its own number. The pool is joined to both receipts and open items, so a payment can clear items of related customers. ([cell 9, L81](notebook.py#L81), [cell 14, L142](notebook.py#L142), [cell 18, L189](notebook.py#L189))
- Receipts and open items are converted to USD with the latest rate per currency (`fx1`). The joins are left joins, so a missing rate gives a null USD amount; the notebook only prints how many there are. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185-L192](notebook.py#L185-L192))
- Receipts are processed by `val_dt`, then `rcpt_id`, so earlier receipts get first claim on open balances. ([cell 30, L367-L368](notebook.py#L367-L368))
- USD lines are converted back to receipt and document currency. Any difference from the receipt amount is then added to the receipt's last non-write-off line, and to `amt_dc` as well when both currencies are the same. ([cell 31, L390-L391](notebook.py#L390-L391), [cell 32, L401-L405](notebook.py#L401-L405))
- The `gl` value is looked up per receipt company. `REF`, `EXACT` and `FIFO` lines share the key `AR`, while other types use their own name as the key. ([cell 33, L412-L414](notebook.py#L412-L414))
- After allocation, the remaining `bal` values are mapped back to the open items. An item is `CLEARED` at zero, `PARTIAL` if below its original amount, and otherwise `OPEN`. ([cell 38, L466-L469](notebook.py#L466-L469))

## Rules it applies

- Receipts are dropped if the amount is not positive, the value date is after `run_dt` or unparsed, or the bank account is not in `bk`. Because null dates are already gone, the later `rcpt_no_dt` quality check cannot find any. ([cell 7, L57-L60](notebook.py#L57-L60), [cell 19, L198](notebook.py#L198))
- Open items are kept only if `open_amt` is positive and the customer is not one of the two hard-coded in `EXCL`. This filter is on open items; the receipt filters do not check `EXCL`. ([cell 4, L37](notebook.py#L37), [cell 8, L71-L72](notebook.py#L71-L72), [cell 7, L57-L62](notebook.py#L57-L62))
- The customer comes from the override first (`OV`), then a referenced document (`REF`), then a normalised name or alias match (`NM`). If several customers match by reference or name, one is taken with no explicit ordering. ([cell 14, L137-L141](notebook.py#L137-L141), [cell 13, L126-L129](notebook.py#L126-L129))
- A reference is any standalone 8-digit number starting with 9 in `remit_txt`. `apply_ref` pays these documents in the order found, without checking that they belong to the receipt's customer, pool or company. ([cell 10, L102](notebook.py#L102), [cell 12, L117](notebook.py#L117), [cell 26, L289-L299](notebook.py#L289-L299))
- The exact match runs only if references produced no line and a customer is known. It needs an undisputed item in the pool within `EX_TOL` (0.01 USD) of the remaining amount, and takes the one with the earliest `doc_dt`. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 4, L35](notebook.py#L35), [cell 26, L305-L309](notebook.py#L305-L309))
- `apply_fifo` runs only if a customer is known and more than `TOL` (5.0 by then) remains. A smaller leftover above 0.005 USD is not spread over other items and becomes `UNAPP`. ([cell 29, L361](notebook.py#L361), [cell 30, L375-L380](notebook.py#L375-L380))
- After each receipt, `do_wo` writes off the remaining balance of any document that receipt touched, if the balance is above 0.005 and at most `TOL` USD. The write-off gets its own `WO` line. ([cell 26, L331-L335](notebook.py#L331-L335))
- `nrm` removes company suffixes by plain substring replacement, not by whole word. The entry ` CO` therefore also cuts the start of longer words, for example turning `ACME CORP` into `ACME RP`. ([cell 10, L92-L93](notebook.py#L92-L93))

## Surprises

- `apply_fifo` is not first-in, first-out: it sorts items by largest remaining balance and ignores dates. The commented-out v2 code did order by `due_dt`. ([cell 26, L320](notebook.py#L320), [cell 15, L158](notebook.py#L158))
- `TOL` is set to 0.5 at the top but reset to 5.0 in a reporting cell just before the allocation loop, so write-offs of up to 5 USD per document are allowed. `MAX_WO = 250.0` looks like a write-off cap but is never used. ([cell 4, L33-L34](notebook.py#L33-L34), [cell 29, L361](notebook.py#L361), [cell 26, L333](notebook.py#L333))
- Disputed items are protected only on some paths. `apply_exact` and `apply_fifo` skip them, but `apply_ref` has no dispute check, so a disputed invoice quoted in the remittance text is paid. ([cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319), [cell 26, L292-L299](notebook.py#L292-L299))
- Value-date exchange rates are computed in `fx2`, but the join that would use them is commented out. The rate used is the latest in the file, with no limit to `run_dt`, so rerunning an old date can give different USD amounts. ([cell 17, L180-L181](notebook.py#L180-L181), [cell 18, L186](notebook.py#L186), [cell 16, L172-L173](notebook.py#L172-L173))
- A live run for a single company still overwrites all of `fin_cash.alloc_lines` and `fin_cash.open_items_after`, which removes the other companies' rows and earlier run dates. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 8, L73-L74](notebook.py#L73-L74), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- The aging snapshot is appended with no check for existing rows, so running the same `run_dt` twice with `dry` set to `N` adds its rows twice. ([cell 39, L483-L486](notebook.py#L483-L486))
- The `dry` check guards only the table writes: `notify_ar(h)` is called without checking `dry`, and `log_run` is also called unconditionally, with `dry` passed to it as a value. The closing SQL cells query `fin_cash.alloc_lines`, which a dry run has not updated. ([cell 37, L458-L459](notebook.py#L458-L459), [cell 37, L461-L462](notebook.py#L461-L462), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486), [cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536), [cell 45, L541](notebook.py#L541), [cell 46, L547](notebook.py#L547))
- The reconciliation check runs after line amounts have been adjusted to equal the receipt amount, so it is weak evidence that allocation was right. The size of the correction is only printed, with no limit applied. ([cell 32, L398-L403](notebook.py#L398-L403), [cell 34, L421-L425](notebook.py#L421-L425))
