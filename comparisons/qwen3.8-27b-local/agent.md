# cash_application_engine.py: For an AI coding agent

## Invariants

- The constant MAX_WO is defined as 250.0 at L34 but is never referenced anywhere else in the file, making it dead code. ([cell 4, L34](notebook.py#L34))

## Shared state and ordering

- The dictionary bal, initialized at L277, is mutated by the apply_ref, apply_exact, and apply_fifo functions (L297, L311, L325) and read by do_wo (L333) during the sequential iteration over receipts in L368. ([cell 25, L277](notebook.py#L277), [cell 26, L297](notebook.py#L297), [cell 26, L311](notebook.py#L311), [cell 26, L325](notebook.py#L325), [cell 26, L333](notebook.py#L333), [cell 30, L368](notebook.py#L368))
- The list lines, initialized at L366, is appended to by the apply_ref, apply_exact, apply_fifo, do_wo, and the main loop (L299, L313, L327, L334, L380), and is subsequently converted into a DataFrame at L387. ([cell 30, L366](notebook.py#L366), [cell 26, L299](notebook.py#L299), [cell 26, L313](notebook.py#L313), [cell 26, L327](notebook.py#L327), [cell 26, L334](notebook.py#L334), [cell 30, L380](notebook.py#L380), [cell 31, L387](notebook.py#L387))
- The DataFrame rp is sorted by val_dt and rcpt_id at L367 before the allocation loop begins, ensuring a deterministic order for the sequential deduction of balances in bal. ([cell 30, L367](notebook.py#L367))

## Risky areas

- The function alloc_by_aging is defined at L242 but is never called in this file; instead, the function aging_rpt at L263 is used for the aging report at L481. ([cell 23, L242](notebook.py#L242), [cell 23, L263](notebook.py#L263), [cell 39, L481](notebook.py#L481))
- The block of code at L149 through L164, which implements the v2 matching logic, is entirely commented out and never executed. ([cell 15, L149-L164](notebook.py#L149-L164))
- The block of code at L210 through L229, which performs fuzzy matching on payer names, is commented out and never executed. ([cell 20, L210-L229](notebook.py#L210-L229))

## How to check a change is safe

- After modifying the allocation logic, run the reconciliation check at L397 which compares the sum of allocated amounts (excluding WO) to the original receipt amounts and prints the maximum discrepancy. ([cell 32, L397-L400](notebook.py#L397-L400))
- The dry run mode is controlled by the dry widget at L21; if dry is "Y", the final writes to fin_cash.alloc_lines at L459 and fin_cash.open_items_after at L474 are skipped. ([cell 3, L21](notebook.py#L21), [cell 37, L458](notebook.py#L458), [cell 38, L473](notebook.py#L473))
- The check_bal function at L337 checks for negative balances in the bal dictionary and is called at the end of the allocation loop at L383 to verify that no open item has been over-allocated. ([cell 26, L337](notebook.py#L337), [cell 30, L383](notebook.py#L383))

---

1 claim(s) were left out because they failed the citation checks.
