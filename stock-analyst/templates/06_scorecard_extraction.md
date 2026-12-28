# Step 6: Scorecard row → one line in `stocks/<FOLDER>/scorecard.csv`

**Attach:** the quarterly update file (`updates/<YYYY>-Q<N>.md`) and the period's filing.
**Paste this prompt after the project instructions (00).**

---

Turn the quarterly update for **<COMPANY NAME> (<TICKER>)**, period ending **<YYYY-MM-DD>**, into ONE CSV row.

Output only the CSV row, with this header order:

```
period_end,period_label,source_doc,source_section,execution,management_credibility,momentum,kpi_deltas,quote_ref,notes
```

## Rating rules (use only quoted evidence)

**execution**: exactly one of `Improving`, `Stable`, `Deteriorating`.
- `Improving`: the quoted results show growth, margin, or cash-flow gains versus the prior period.
- `Deteriorating`: the quoted results show declines in those same measures.
- `Stable`: mixed or flat results, or no comparison available.

**management_credibility**: exactly one of `Strong`, `Mixed`, `Weak`.
- `Strong`: the quoted prior guidance was met, or the company quotes a clear reason for any miss.
- `Weak`: the quoted prior guidance was missed with no reason given, or a restatement is quoted.
- `Mixed`: anything else. If no prior guidance is quoted, use `Mixed` and write `Not found in uploaded documents.` in notes.

**momentum**: exactly one of `Better`, `Same`, `Worse`.
- `Better`: the most recent quoted growth rate is higher than the prior period's.
- `Worse`: lower.
- `Same`: equal, or no comparison available (note it).

## Other fields

- `period_label`: e.g. `2026-Q3`.
- `source_doc`: the file name, exactly as in `filings/`.
- `source_section`: the Item or section the rating rests on.
- `kpi_deltas`: semicolon-separated, e.g. `revenue +12% QoQ (quoted); gross margin -1.0 pt (quoted)`. Keep quotes in `quote_ref`, not here.
- `quote_ref`: the path to the update file plus the heading that holds the supporting quotes, e.g. `updates/2026-Q3.md#kpi-table`. Never leave this blank: every row must trace to a quote.
- `notes`: any `OLDER DATA` flag, inference (`inferred from ...`), or `Not found in uploaded documents.`

Do not include a value that is not in the enum lists above. Fields with commas must be wrapped in double quotes.
