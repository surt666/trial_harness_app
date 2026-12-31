# cash_application_engine.py: For a new developer

## Overview

- The notebook implements a 'cash app v3' allocation engine that processes bank receipts and open items to generate allocation lines. ([cell 1, L3](notebook.py#L3))
- The header states that the new logic starts from Q2 and explicitly instructs not to use the v2 notebook anymore. ([cell 1, L4](notebook.py#L4))

## Structure

- The notebook imports Spark SQL functions, window functions, and various Python libraries including pandas and numpy to process data. ([cell 2, L8-L14](notebook.py#L8-L14))
- Configuration variables such as TOL, MAX_WO, EX_TOL, and a mapping of bank account identifiers to company codes are defined in the initial Python cell. ([cell 4, L33-L36](notebook.py#L33-L36))

## Inputs and outputs

- The notebook reads multiple CSV files including bank_receipts.csv, open_items.csv, customers.csv, ar_overrides.csv, and fx_rates.csv from the source directory. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))
- The primary output is written to the table fin_cash.alloc_lines in Delta format when the dry run flag is set to N. ([cell 37, L459](notebook.py#L459))

## Data flow

- Bank receipts are filtered to include only positive amounts and dates on or before the run date, then mapped to company codes using a bank account map. ([cell 7, L57-L59](notebook.py#L57-L59))
- Customer identification is determined by a priority logic that checks for overrides, references from remit text, and name matches, storing the source in the id_src column. ([cell 14, L137-L141](notebook.py#L137-L141))

## Rules it applies

- The allocation engine applies references first, then exact matches, and finally FIFO logic to remaining amounts, with write-offs applied to specific documents. ([cell 30, L372-L377](notebook.py#L372-L377))
- The apply_exact function matches open items where the difference between the open amount and remaining receipt amount is within EX_TOL (0.01). ([cell 26, L305](notebook.py#L305))
- The apply_fifo function sorts candidate documents by descending balance and allocates until the remaining amount is less than 0.005. ([cell 26, L319-L323](notebook.py#L319-L323))

## Surprises

- The TOL variable is initially set to 0.5 but is reassigned to 5.0 near the end of the notebook, effectively changing the threshold for FIFO allocation during the final loop. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361))
- The MAX_WO variable is defined with a value of 250.0 but is never used in the subsequent logic or functions. ([cell 4, L34](notebook.py#L34))
- The function alloc_by_aging is defined with logic to allocate by aging buckets but is never called or used in the rest of the notebook. ([cell 23, L242](notebook.py#L242))
