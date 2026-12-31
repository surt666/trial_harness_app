# cash_application_engine.py: For a manager

## What it does

- The notebook takes customer payments received in the bank and matches them to unpaid customer invoices. It works from files of bank receipts, open invoices and customers. ([cell 6, L48](notebook.py#L48), [cell 8, L67](notebook.py#L67), [cell 9, L80](notebook.py#L80))
- It decides who paid in a fixed order: a manual correction first, then an invoice number quoted in the payment text, then the payer's name. ([cell 14, L137](notebook.py#L137))
- Money left over from a known customer is recorded as unapplied. Money left over from a payer it cannot identify is recorded as suspense, meaning someone still has to find out whose it is. ([cell 30, L378-L382](notebook.py#L378-L382))
- It works out what is still owed on each invoice after the payments and labels the invoice cleared, partly paid or open. Small balances that were written off also count as cleared, so "cleared" does not always mean paid in full. ([cell 38, L466-L469](notebook.py#L466-L469), [cell 26, L334-L335](notebook.py#L334-L335))
- It prepares a summary for the receivables team with totals for suspense, unapplied cash and write-offs. The summary also lists key customers with more than 10,000 US dollars unapplied. ([cell 43, L527-L532](notebook.py#L527-L532), [cell 40, L490-L492](notebook.py#L490-L492))

## How a run works

- The person starting a run can choose one company or all of them, and a run date. If no date is entered, today's date is used. ([cell 3, L20](notebook.py#L20), [cell 3, L25-L26](notebook.py#L25-L26))
- Runs are in practice mode unless someone switches it off. In practice mode the payment matches, updated invoice balances and overdue-debt report are calculated but not saved. ([cell 3, L21](notebook.py#L21), [cell 37, L458-L462](notebook.py#L458-L462), [cell 38, L473-L474](notebook.py#L473-L474), [cell 39, L485-L486](notebook.py#L485-L486))
- Payments are handled one at a time, earliest bank date first. This order matters because each payment reduces what is left to pay on an invoice for the payments that follow. ([cell 30, L367-L368](notebook.py#L367-L368), [cell 26, L297](notebook.py#L297))
- A live run replaces the previously saved payment matches and invoice balances rather than adding to them. These two saved results therefore show only the latest live run. ([cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- The overdue-debt report is added to earlier ones on every live run. Repeating a live run for the same date stores that day's figures again, so a report that adds them up could overstate what customers owe. ([cell 39, L485-L486](notebook.py#L485-L486))
- The receivables summary is passed on for notification even in practice mode, and its heading does not say it was a practice run. Staff could act on figures that were never saved. ([cell 43, L525](notebook.py#L525), [cell 43, L532](notebook.py#L532))

## Rules that affect money

- If the payment text quotes invoice numbers, those invoices are paid first, up to the amount available. ([cell 26, L289-L299](notebook.py#L289-L299), [cell 30, L372](notebook.py#L372))
- If no quoted invoice could be paid and the customer is known, it looks for an undisputed invoice within one US cent of the payment. If several fit, it takes the one with the earliest invoice date. ([cell 30, L373-L374](notebook.py#L373-L374), [cell 26, L305-L309](notebook.py#L305-L309), [cell 4, L35](notebook.py#L35))
- If more than 5 US dollars is still left from a known customer, it is spread over undisputed invoices, largest balance first and not oldest first. Old debts can stay open while newer, larger ones are paid, which can make overdue debt look worse and lead to unnecessary chasing. ([cell 30, L375-L376](notebook.py#L375-L376), [cell 29, L361](notebook.py#L361), [cell 26, L319-L320](notebook.py#L319-L320))
- Customers under the same parent are treated as one group when matching by amount or spreading leftover money. One customer's payment can therefore settle a sister company's invoice. ([cell 9, L81](notebook.py#L81), [cell 26, L305](notebook.py#L305), [cell 26, L319](notebook.py#L319))
- After a payment is applied, any balance of 5 US dollars or less left on an invoice it touched is written off automatically. The company gives up that money without anyone approving it in this notebook. ([cell 26, L331-L335](notebook.py#L331-L335), [cell 29, L361](notebook.py#L361))
- Invoices for two named customers are always left out, but the step that filters receipts has no matching exclusion. Their payments can end up unapplied or be used on other invoices in the same customer group. ([cell 4, L37](notebook.py#L37), [cell 8, L72](notebook.py#L72), [cell 7, L57-L60](notebook.py#L57-L60), [cell 26, L319](notebook.py#L319))
- Receipts are left out if the amount is zero or negative, the date is unreadable or after the run date, or the bank account is not one of four listed. The run shows the number of receipts before and after this step but does not list the ones removed or why, so real cash could be missing from the results unless someone compares the two counts. ([cell 7, L57-L60](notebook.py#L57-L60), [cell 4, L36](notebook.py#L36), [cell 6, L52](notebook.py#L52), [cell 7, L63](notebook.py#L63))

## What could go wrong

- A live run for one company replaces the saved payment matches and invoice balances for all companies. The other companies' results would disappear from those records, leaving finance with incomplete figures until a full run is done. ([cell 7, L61-L62](notebook.py#L61-L62), [cell 8, L73-L74](notebook.py#L73-L74), [cell 37, L459](notebook.py#L459), [cell 38, L474](notebook.py#L474))
- The write-off limit is first set at 0.50 US dollars but raised to 5 before any payment is processed, and a separate 250 limit is set but not checked when writing off. The business could give up more money than intended, with no overall cap across many invoices. ([cell 4, L33-L34](notebook.py#L33-L34), [cell 29, L361](notebook.py#L361), [cell 26, L333-L334](notebook.py#L333-L334))
- When a payment quotes an invoice number, the notebook does not check whether the invoice is disputed or belongs to the identified payer. A mistyped number could clear another customer's debt, and a disputed invoice could be closed before the dispute is settled. ([cell 26, L289-L299](notebook.py#L289-L299))
- Payments and invoices are converted to US dollars at the newest rate in the file, not the rate on the payment date; the step that would use the payment-date rate is switched off. Reported dollar values, and how much of an invoice in another currency is cleared, could be wrong when rates move. ([cell 16, L172-L173](notebook.py#L172-L173), [cell 18, L185-L187](notebook.py#L185-L187), [cell 18, L190-L191](notebook.py#L190-L191))
- If a receipt's currency has no exchange rate and it quotes no open invoice, it gets no result line, not even as unapplied or suspense. The cash would be in the bank but missing from the results, and the customer could be chased for money already paid. ([cell 18, L185-L187](notebook.py#L185-L187), [cell 30, L375-L382](notebook.py#L375-L382))
- Duplicate receipts only trigger a warning, and each copy is then handled as a separate payment. The same money could be counted against invoices twice, understating what customers owe, or the run could fail at a later check that expects each receipt once. ([cell 19, L204-L205](notebook.py#L204-L205), [cell 30, L368-L370](notebook.py#L368-L370), [cell 34, L422](notebook.py#L422))
- If two customers share the same name or alias, a payment identified by name is given to one of them with no rule for choosing. The wrong customer could get the credit while the one who paid is still shown as owing. ([cell 13, L128-L129](notebook.py#L128-L129))

---

1 claim(s) were left out because they failed the citation checks.
