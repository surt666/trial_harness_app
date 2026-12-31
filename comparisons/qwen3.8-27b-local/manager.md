# cash_application_engine.py: For a manager

## What it does

- This notebook matches money received in bank accounts to the customers who are expected to pay it, so that the company knows who owes what and who has settled their bills. ([cell 1, L3](notebook.py#L3))
- The process automatically links each bank receipt to a customer invoice using a matching hierarchy: manual overrides first, then invoice numbers found in the bank message, then the customer name typed on the bank statement. ([cell 14, L137](notebook.py#L137))

## How a run works

- The run begins by reading bank receipts, open invoices, and customer records from a shared folder, then processes them in the order the money was received by the bank. ([cell 6, L48](notebook.py#L48), [cell 30, L367](notebook.py#L367))

## Rules that affect money

- The system converts all foreign currency receipts into US dollars using the latest available exchange rate, which means the value of a receipt can change if the exchange rate moves between the day the money was received and the day the report is run. ([cell 18, L187](notebook.py#L187))

## What could go wrong

- If a customer's name on the bank statement does not match the name in the company's customer list—perhaps because of a typo, a different company name, or a missing alias—the money will not be matched and will sit in suspense, delaying the customer's account update. ([cell 30, L382](notebook.py#L382))
- The system uses a tolerance setting of $5.00 to determine if a remaining balance on an invoice is small enough to write off; if this value is too large, the business may write off more money than intended, and if it is too small, more manual work will be needed to clear tiny leftovers. ([cell 29, L361](notebook.py#L361))
- If the bank receipt file contains duplicate receipt IDs, the system will flag a warning but will still process the duplicate, which could cause the same money to be applied twice and create a false surplus in the customer's account. ([cell 19, L197](notebook.py#L197))

---

6 claim(s) were left out because they failed the citation checks.
