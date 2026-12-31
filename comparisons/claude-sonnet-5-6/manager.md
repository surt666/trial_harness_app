# cash_application_engine.py: For a manager

## What it does

- The notebook matches incoming bank payments to unpaid customer invoices. It uses files of bank receipts, open invoices, customers, manual customer assignments and exchange rates. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80), [cell 13, L131](notebook.py#L131), [cell 16, L169](notebook.py#L169))
- Each result line records money applied to an invoice, a small balance written off, money left unapplied for a known customer, or money held in suspense because no customer was found. ([cell 26, L299](notebook.py#L299), [cell 26, L334](notebook.py#L334), [cell 30, L380](notebook.py#L380), [cell 30, L382](notebook.py#L382))
- It starts in trial mode by default. Only when trial mode is switched off does it save the payment allocations, the remaining invoice balances and a snapshot of overdue debt. ([cell 3, L21](notebook.py#L21), [cell 37, L458-L459](notebook.py#L458-L459), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486))
- It builds a summary showing suspense, unapplied money and write-offs, including payer names for suspense items, and hands it to a notification routine defined outside this notebook. ([cell 43, L527](notebook.py#L527), [cell 43, L529](notebook.py#L529), [cell 43, L530](notebook.py#L530), [cell 43, L532](notebook.py#L532))

## How a run works

- Only positive receipts dated on or before the run date, and paid into one of four listed bank accounts, are processed. All others, including those with no readable date or amount, are left out; the run date defaults to today. ([cell 7, L57](notebook.py#L57), [cell 7, L60](notebook.py#L60))
- Only invoices with a positive open amount are considered, so credit balances are ignored. Two specific customers' invoices are also removed completely. ([cell 8, L71](notebook.py#L71), [cell 8, L72](notebook.py#L72), [cell 4, L37](notebook.py#L37))
- The payer is identified first from a manual assignment, then from an invoice number quoted in the payment text, and finally from the payer's name or a known alternative name. ([cell 14, L137](notebook.py#L137))
- Receipts are handled oldest first. Each one first pays the invoices quoted in its payment text, in the order they appear. ([cell 30, L367](notebook.py#L367), [cell 30, L372](notebook.py#L372), [cell 26, L289](notebook.py#L289))
- If no quoted invoice could be paid and the customer is known, it looks for an undisputed invoice in the same parent group matching the amount to within 0.01 US dollars. If several match, the one with the earliest document date is paid. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 26, L305](notebook.py#L305), [cell 26, L308](notebook.py#L308))
- If more than 5 US dollars remains and the customer is known, the money is spread over the parent group's undisputed invoices, largest balance first rather than oldest first. ([cell 30, L375-L376](notebook.py#L375-L376), [cell 26, L319](notebook.py#L319), [cell 26, L320](notebook.py#L320))

## Rules that affect money

- After each receipt, any invoice it paid that has 5 US dollars or less left is automatically written off. No approval step appears in this process. ([cell 30, L377](notebook.py#L377), [cell 26, L333-L335](notebook.py#L333-L335))
- The write-off limit is first set at 0.50 but is raised to 5.00 before matching starts, so the higher figure applies. A separate 250 maximum write-off setting is never used, so finance should confirm which limits are intended. ([cell 4, L33](notebook.py#L33), [cell 29, L361](notebook.py#L361), [cell 4, L34](notebook.py#L34))
- All receipts and invoices are converted to US dollars at the most recent rate in the rate file for each currency, even if that rate is dated after the payment or run date. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L187](notebook.py#L187), [cell 18, L191](notebook.py#L191))
- A rate as of the payment date is calculated, but the step that would use it is switched off. Exchange differences on applied amounts and write-offs may therefore differ from what accounting policy expects. ([cell 17, L178](notebook.py#L178), [cell 18, L186](notebook.py#L186))
- Invoices quoted in the payment text are paid even if disputed, and without checking that they belong to the identified customer or the receiving company. A customer's money could settle a contested bill or someone else's invoice. ([cell 26, L292-L296](notebook.py#L292-L296), [cell 30, L372](notebook.py#L372))
- Any gap between a receipt and its allocation lines (excluding write-offs), in the payment currency, is forced onto the last of those lines, with no size limit. This can hide a real allocation error as if it were rounding. ([cell 32, L398-L399](notebook.py#L398-L399), [cell 32, L402-L403](notebook.py#L402-L403))

## What could go wrong

- Saving replaces the whole allocation table and the whole remaining-balance table. A run limited to one company would erase the other companies' saved results, and earlier runs' results are not kept in these tables. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- The overdue-debt snapshot is added to rather than replaced, so running twice for the same date would double-count debt in reports that total it. ([cell 39, L486](notebook.py#L486))
- Trial mode does not stop the summary being handed to the notification routine or the run being passed to the logging routine. Recipients could act on figures that were never saved. ([cell 43, L532](notebook.py#L532), [cell 44, L536](notebook.py#L536))
- A missing exchange rate only produces a printed count and the run continues. A quoted invoice with no rate can absorb the whole receipt, and a receipt with no rate can leave unusable amounts or no allocation line at all. ([cell 18, L192](notebook.py#L192), [cell 26, L294-L298](notebook.py#L294-L298), [cell 30, L378](notebook.py#L378))
- The company-by-company comparison of bank totals with allocated totals comes after the step that saves the results when trial mode is off, and a difference only prints a message. Money that is missing or over-allocated could already be in the finance records without anyone being stopped. ([cell 37, L458-L459](notebook.py#L458-L459), [cell 41, L507-L508](notebook.py#L507-L508))
- The two excluded customers are missing from the saved balances and overdue-debt snapshot, which are built from the filtered invoice list. Anyone relying on these could understate what is owed. ([cell 8, L72](notebook.py#L72), [cell 24, L272](notebook.py#L272), [cell 39, L478](notebook.py#L478))
- If an identified customer is missing from the customer file, their money can be matched against invoices of any other customers also missing from it, because these all share a blank group. This could clear unrelated customers' debts. ([cell 14, L142](notebook.py#L142), [cell 25, L281](notebook.py#L281), [cell 30, L375-L376](notebook.py#L375-L376))

---

1 claim(s) were left out because they failed the citation checks.
