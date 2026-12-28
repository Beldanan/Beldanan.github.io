# Step 2: Company history index → `stocks/<FOLDER>/company-history-index.md`

**Attach:** the stock's `filings/` folder, including `filings/MANIFEST.csv`.
**Paste this prompt after the project instructions (00).**

---

Build a dated index of the company's history from the attached filings for **<COMPANY NAME> (<TICKER>)**.

Step A: list every attached filing from `MANIFEST.csv`, newest first, as a table:
| Filing date | Form | Period covered | File name |

Step B: under the table, list the key events in date order, oldest first. For each event:

**<YYYY-MM-DD> · <event in plain English>**
> "exact quote"
> Source: `<file name>`, <Item / section>

Cover: business changes, acquisitions and disposals, leadership changes, capital changes (debt, share issues, buybacks, dividends), major contracts, legal matters, and any restatement. Skip routine items.

Step C: note the gaps. List any form type or period you expected but did not find in the folder. Write `Not found in uploaded documents.` if nothing is missing.

Rules for this step: the Quote-first format from 00 applies. Mark any older-period detail `OLDER DATA`.
