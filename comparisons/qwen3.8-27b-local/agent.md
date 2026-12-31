# cash_application_engine.py: For an AI coding agent

## Invariants

- TOL is 0.5 at L33 but overwritten to 5.0 at L361. apply_fifo and do_wo execute after L361, so they use 5.0, not the original 0.5. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 30, L375](notebook.py#L375), [cell 26, L333](notebook.py#L333))
- apply_fifo does not implement FIFO by due date. It sorts candidate documents by balance descending (L320), not by age or due_dt, so the oldest invoice is not consumed first. ([cell 26, L320](notebook.py#L320))
- apply_exact uses a tolerance of 0.01 (EX_TOL) to match a receipt against a single open item, while apply_fifo uses a remainder threshold of 5.0 (TOL) to trigger, which are distinct checks. ([cell 26, L305](notebook.py#L305), [cell 30, L375](notebook.py#L375))
- The reconciliation at L397 sums only lines where typ != 'WO', but L398 compares that sum against the full receipt amt. Any WO line for a receipt makes d non-zero, and L403 adjusts the last non-WO line to hide the difference. ([cell 32, L397-L403](notebook.py#L397-L403))
- do_wo writes a WO line for a document even if the receipt already has UNAPP or SUSP lines. The WO amount is subtracted from bal but not from rem, so the receipt still records the full remainder as unapplied. ([cell 26, L330-L335](notebook.py#L330-L335), [cell 30, L378-L382](notebook.py#L378-L382))

## Shared state and ordering

- The bal dictionary is mutated by every apply_ref, apply_exact, apply_fifo, and do_wo call. The final balances in bal are only meaningful after the full loop at L368–L383 completes. ([cell 25, L277](notebook.py#L277), [cell 26, L297](notebook.py#L297), [cell 26, L311](notebook.py#L311), [cell 26, L325](notebook.py#L325), [cell 26, L335](notebook.py#L335))
- rp is sorted by val_dt then rcpt_id at L367 before the allocation loop. Changing this sort order changes which receipts consume balances first, altering every downstream line and the bal state. ([cell 30, L367](notebook.py#L367))
- Cell 39 (aging report) uses ag.open_usd = ag.open_usd_after, which comes from bal after all allocations. It must run after cell 30. The table write uses mode("append"), so re-running appends duplicate rows. ([cell 39, L478-L480](notebook.py#L478-L480), [cell 39, L485-L486](notebook.py#L485-L486))
- Cell 38 sets ip.open_usd_after from bal and writes fin_cash.open_items_after with mode("overwrite"). It depends on bal being fully updated by cell 30 and must run after it. ([cell 38, L466](notebook.py#L466), [cell 38, L473-L474](notebook.py#L473-L474))
- Cell 37 writes fin_cash.alloc_lines with mode("overwrite") and overwriteSchema. A partial run that stops before cell 37 leaves the table from the previous run untouched. ([cell 37, L458-L459](notebook.py#L458-L459))

## Risky areas

- notify_ar(h) at L532 sends an email/HTML report outside the notebook. It executes regardless of the dry flag, so even a dry run notifies external recipients. ([cell 43, L532](notebook.py#L532), [cell 37, L458-L462](notebook.py#L458-L462))
- log_run at L536 writes an audit record outside the notebook and runs even in dry mode. A failed or partial run still logs. ([cell 44, L536](notebook.py#L536))
- The reconciliation check at L424 flags discrepancies greater than 0.001, which effectively treats 2-decimal-place rounding errors (max 0.005) as acceptable noise in the final ledger match. ([cell 31, L390](notebook.py#L390), [cell 34, L424](notebook.py#L424))
- The CO recon at L505 compares bank receipts (bt, in local currency) against allocation lines (lt, in local currency via amt_rc). If r_rate or i_rate is missing, amt_usd is null and the sum is wrong, but no null check is done here. ([cell 41, L501-L505](notebook.py#L501-L505), [cell 18, L189-L192](notebook.py#L189-L192))
- apply_exact uses EX_TOL (0.01) at L35 and matches |bal - rem| <= 0.01. If multiple documents match, it picks the one with the earliest doc_dt (L308). The choice is arbitrary if doc_dt ties exist. ([cell 4, L35](notebook.py#L35), [cell 26, L305-L309](notebook.py#L305-L309))
- x2 (name match) at L128 drops duplicates by rcpt_id keeping an arbitrary row. If a receipt matches multiple customers by normalized name, the chosen cust_no is nondeterministic across Spark runs. ([cell 13, L128-L129](notebook.py#L128-L129))
- The SQL cells at L545 and L551 query fin_cash.alloc_lines, which is only populated if dry == "N". In a dry run these queries return empty or stale data from the previous run. ([cell 46, L545-L547](notebook.py#L545-L547), [cell 37, L458-L462](notebook.py#L458-L462))
- alloc_by_aging (L242) and aging_rpt (L263) are defined but alloc_by_aging is never called. aging_rpt is called at L481, so the aging bucket logic at L246–L248 is dead code and not used in the snap output. ([cell 23, L242-L261](notebook.py#L242-L261), [cell 39, L481](notebook.py#L481))

## How to check a change is safe

- After changing any apply_* function or the sort at L367, run cell 34 and verify bad (recon mismatches) is 0. If bad > 0, the allocation no longer fully accounts for each receipt. ([cell 34, L421-L425](notebook.py#L421-L425))
- After changing the allocation loop, run cell 41 and confirm cr.diff is zero for all companies. A non-zero diff means bank receipts and allocation lines do not reconcile per company. ([cell 41, L505-L508](notebook.py#L505-L508))
- After changing do_wo or any bal mutation, run cell 26's check_bal (called at L383) and confirm it returns 0. A non-zero return means some document has a negative balance. ([cell 26, L337-L341](notebook.py#L337-L341), [cell 30, L383](notebook.py#L383))
- After changing the FX join (cells 16–18), run cell 18's print (L192) and confirm both null counts are 0. Non-zero counts mean some receipts or invoices have no rate, making amt_usd or open_usd null. ([cell 18, L192](notebook.py#L192))
- After changing the customer join (cells 13–14), run cell 19's dq["rcpt_no_cust"] and confirm it is 0. A non-zero count means some receipts have no customer and will all become SUSP. ([cell 19, L199](notebook.py#L199), [cell 30, L381-L382](notebook.py#L381-L382))
