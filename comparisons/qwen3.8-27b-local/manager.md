# cash_application_engine.py: For a manager

## What it does

- Matches bank receipts to open invoices and writes the results to a financial table. ([cell 4, L38](notebook.py#L38))
- Sends an HTML summary of unapplied cash and key account issues to the accounts receivable team. ([cell 43, L532](notebook.py#L532))

## How a run works

- The final table is completely replaced each time a live run finishes. ([cell 37, L458-L459](notebook.py#L458-L459))
- The aging report table is appended to, so reruns add duplicate data instead of updating it. ([cell 39, L485-L486](notebook.py#L485-L486))

## Rules that decide the result

- Invoices marked as disputed are never applied to any receipt. ([cell 26, L305](notebook.py#L305))

## What could go wrong

- The tolerance for clearing small invoice balances is changed to a much larger amount late in the process. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361))
- A mismatch check only prints a warning but does not stop the run or fix the error. ([cell 41, L507-L508](notebook.py#L507-L508))
- A data quality check for duplicate receipts only prints a warning but does not stop the run. ([cell 19, L204-L205](notebook.py#L204-L205))
- If a customer has no exchange rate, the receipt's value becomes null and is excluded from totals. ([cell 18, L187](notebook.py#L187))

---

1 claim(s) were left out because they failed the citation checks.
