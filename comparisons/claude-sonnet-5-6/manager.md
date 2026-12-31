# cash_application_engine.py: For a manager

## What it does

- It takes incoming bank payments, works out which customer paid, and allocates the money against that customer's open invoices or invoices quoted on the payment. ([cell 14, L137](notebook.py#L137), [cell 30, L372-L376](notebook.py#L372-L376))
- It produces payment-to-invoice allocations, an updated open-invoice list, a snapshot of unpaid balances by age (including not-yet-due amounts) and a summary notification. ([cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474), [cell 23, L266](notebook.py#L266), [cell 39, L486](notebook.py#L486), [cell 43, L532](notebook.py#L532))

## How a run works

- The customer is taken from a manual override first, then a quoted invoice number, and finally the payer's name. ([cell 14, L137](notebook.py#L137))
- Payments that are zero or negative, undated, dated after the run date or from unlisted bank accounts are silently left out. ([cell 7, L57](notebook.py#L57), [cell 7, L60](notebook.py#L60))
- Runs are in test mode unless changed, and test mode does not save the three result tables. ([cell 3, L21](notebook.py#L21), [cell 37, L458-L459](notebook.py#L458-L459), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486))

## Rules that decide the result

- Leftover money above 5 US dollars from a known customer goes to the largest outstanding invoices first, not the oldest, despite being labelled first-in-first-out. ([cell 26, L320](notebook.py#L320), [cell 26, L327](notebook.py#L327), [cell 29, L361](notebook.py#L361), [cell 30, L375-L376](notebook.py#L375-L376))
- Small remaining invoice balances up to 5 US dollars are written off automatically, although the setting near the top says 0.5. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 26, L333-L334](notebook.py#L333-L334))
- When a name or quoted numbers point to several customers, one is picked without a business rule, so money may go to the wrong account. ([cell 13, L126](notebook.py#L126), [cell 13, L129](notebook.py#L129))
- Two specific customers' invoices are always excluded, so no money is allocated to them. ([cell 4, L37](notebook.py#L37), [cell 8, L72](notebook.py#L72))

## What could go wrong

- A live run replaces all saved allocations and open invoices, so running one company erases the other companies' saved results. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- A quoted invoice number gets paid even if the invoice is disputed or belongs to another customer or company, possibly misstating what customers owe. ([cell 26, L289-L299](notebook.py#L289-L299), [cell 30, L372](notebook.py#L372))
- Foreign currency is converted at the latest rate on file, not the payment-date rate, which can distort allocated amounts and leftover balances. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185-L187](notebook.py#L185-L187))
- The payment-by-payment balance check is unreliable: differences are forced onto the last line beforehand, and payments with no allocation lines are not flagged. ([cell 32, L401-L403](notebook.py#L401-L403), [cell 34, L422-L424](notebook.py#L422-L424))
- Even in test mode, a summary naming unidentified payers is handed to the receivables notification step, so people may act on trial results. ([cell 43, L530](notebook.py#L530), [cell 43, L532](notebook.py#L532))
