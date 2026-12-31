# cash_application_engine.py: For a new developer

## Overview

- The notebook matches bank receipts to open invoices using reference numbers, customer names, and exact amounts. ([cell 26, L286-L328](notebook.py#L286-L328))
- Unmatched amounts are written off if they fall below a tolerance threshold or marked as unapplied. ([cell 26, L330-L335](notebook.py#L330-L335))
- If dry is "N", the run overwrites the Delta tables for allocation lines, open items, and appends to the aging snapshot table. ([cell 37, L458-L459](notebook.py#L458-L459), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486))

## Structure

- The notebook uses pandas DataFrames for the core allocation logic after converting Spark DataFrames. ([cell 24, L271-L272](notebook.py#L271-L272))
- Functions apply_ref, apply_exact, and apply_fifo perform the matching logic sequentially for each receipt. ([cell 26, L286-L328](notebook.py#L286-L328))
- The alloc_by_aging function is defined but never called in the notebook. ([cell 23, L242-L261](notebook.py#L242-L261))

## Inputs and outputs

- Inputs include CSV files for bank receipts, open items, customers, FX rates, and AR overrides. ([cell 6, L48-L53](notebook.py#L48-L53), [cell 8, L67-L76](notebook.py#L67-L76))
- The output table is fin_cash.alloc_lines, written in overwrite mode if dry run is disabled. ([cell 37, L458-L460](notebook.py#L458-L460))
- The fin_cash.open_items_after table records the remaining balance for each open item after allocation. ([cell 38, L471-L474](notebook.py#L471-L474))
- The fin_cash.ar_aging_snap table is appended with an aging report based on remaining open balances. ([cell 39, L481-L486](notebook.py#L481-L486))

## Data flow

- Receipts are joined with open items and customer aliases to determine the customer for each receipt. ([cell 14, L136-L142](notebook.py#L136-L142))
- FX rates are applied to convert receipt and open item amounts to USD for matching. ([cell 18, L185-L191](notebook.py#L185-L191))
- The allocation loop processes receipts in order of validation date, applying reference, exact, and FIFO matches. ([cell 30, L367-L382](notebook.py#L367-L382))
- Rounding adjustments are applied to the last non-write-off line for each receipt to ensure totals match. ([cell 32, L397-L405](notebook.py#L397-L405))
- General ledger codes are assigned based on the allocation type and company code. ([cell 33, L410-L415](notebook.py#L410-L415))

## Rules it applies

- Reference matching uses document numbers found in the remittance text. ([cell 26, L286-L300](notebook.py#L286-L300))
- Exact matching finds open items where the remaining balance is within EX_TOL of the receipt amount. ([cell 26, L302-L314](notebook.py#L302-L314))
- FIFO matching allocates to the largest open item first within the same customer pool. ([cell 26, L316-L328](notebook.py#L316-L328))
- Write-offs are applied to remaining balances that are above 0.005 but below TOL. ([cell 26, L330-L335](notebook.py#L330-L335))
- Disputed open items are excluded from exact and FIFO matching, but reference matching does not explicitly filter them. ([cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319), [cell 26, L289-L295](notebook.py#L289-L295))
- Receipts without a resolved customer are marked as SUSP instead of UNAPP if they have remaining amount. ([cell 30, L378-L382](notebook.py#L378-L382))

## Surprises

- The TOL constant is redefined from 0.5 to 5.0 before the write-off logic is applied. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361))
- MAX_WO is defined but never used in the notebook. ([cell 4, L34](notebook.py#L34))
- The alloc_by_aging function is defined but not called; aging_rpt is used instead. ([cell 23, L242-L261](notebook.py#L242-L261))
- The fin_cash.ar_aging_snap table is appended, not overwritten, which may accumulate duplicate snapshots. ([cell 39, L486](notebook.py#L486))
- The check_bal function only prints negative balances but does not halt the run. ([cell 26, L337-L341](notebook.py#L337-L341))
- The reconciliation check at L424 only prints mismatches and does not fail the notebook. ([cell 34, L424-L427](notebook.py#L424-L427))
