# cash_application_engine.py: For a manager

## What it does

- It matches incoming bank payments to customers' unpaid invoices in US dollars, and labels any remainder as unapplied or, when the customer is unknown, as held in suspense. ([cell 30, L372](notebook.py#L372), [cell 30, L379-L382](notebook.py#L379-L382))
- It also works out what each invoice still owes and how overdue the remaining customer debt is. ([cell 38, L466-L469](notebook.py#L466-L469), [cell 39, L481](notebook.py#L481))

## How a run works

- Runs default to test mode, which saves no results but still triggers the summary notification, so staff could mistake test figures for final ones. ([cell 3, L21](notebook.py#L21), [cell 37, L461-L462](notebook.py#L461-L462), [cell 43, L532](notebook.py#L532))
- Each live run adds another overdue-debt snapshot without removing earlier ones, so repeating a day could double that day's reported debt. ([cell 39, L485-L486](notebook.py#L485-L486))
- Every run leaves out the unpaid invoices of two specific customers, so total customer debt is understated if they owe money. ([cell 4, L37](notebook.py#L37), [cell 8, L72](notebook.py#L72))

## Rules that decide the result

- Without a usable invoice number or exact amount match, money goes to the largest invoice first, not the oldest, so old debts can stay open and look overdue. ([cell 26, L320](notebook.py#L320), [cell 30, L373-L376](notebook.py#L373-L376))
- Invoice numbers quoted in the payment text are paid first, even if the invoice is disputed, so contested bills may be closed before the dispute is settled. ([cell 26, L289-L299](notebook.py#L289-L299), [cell 30, L372](notebook.py#L372))
- Small balances left on part-paid invoices are written off automatically up to 5 dollars, not the 0.50 first set, so losses may exceed what finance expects. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 26, L333-L335](notebook.py#L333-L335))
- Currency conversion uses the newest rate on file, not the payment-date rate, so dollar totals and invoice matches can be wrong, especially for past dates. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185-L187](notebook.py#L185-L187))

## What could go wrong

- A live run for one company replaces the saved payment results of all companies, so the others disappear and group reports could be incomplete. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 37, L458-L459](notebook.py#L458-L459))
- Differences are pushed into a payment's last line before totals are checked, and completed runs always report "ok", so a clean check does not prove accuracy. ([cell 32, L401-L403](notebook.py#L401-L403), [cell 34, L424-L425](notebook.py#L424-L425), [cell 47, L551](notebook.py#L551))
- If the same payment appears twice, the run first only warns, then fails at a later check before saving results, leaving the business without updated figures. ([cell 19, L204-L205](notebook.py#L204-L205), [cell 34, L422](notebook.py#L422), [cell 37, L459](notebook.py#L459))
- Payments with an unreadable date or amount, or an unrecognised bank account, are dropped without being listed, so cash received could be missing from the results. ([cell 7, L57-L60](notebook.py#L57-L60))
- When a payer name fits several customers, one is picked arbitrarily if nothing else identifies the payer, so money could be credited to the wrong customer. ([cell 13, L128-L129](notebook.py#L128-L129), [cell 14, L137](notebook.py#L137))
