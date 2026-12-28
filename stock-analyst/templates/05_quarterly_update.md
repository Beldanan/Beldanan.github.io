# Step 5: Quarterly update → `stocks/<FOLDER>/updates/<YYYY>-Q<N>.md`

**Attach:** the stock's `filings/` folder (the new 10-Q or 10-K and any 8-Ks for the period), plus the previous update file and `bull-case.md` / `bear-case.md`.
**Paste this prompt after the project instructions (00).**

---

Write the quarterly update for **<COMPANY NAME> (<TICKER>)**, period ending **<YYYY-MM-DD>** (<YYYY>-Q<N>).

The most recent filing for this period wins. Use the previous update only to compare, and label anything from it `OLDER DATA`.

Use these sections:

## Headline (3 sentences)
What changed this period, in plain English. Each figure is quoted in the sections below.

## What changed since the last update
Each change, with its quote. Say whether it is good, bad, or neutral for the bull and bear cases.

## KPI table
| KPI | This period (quote) | Previous period (quote) | Change |
|---|---|---|---|
Use only the KPIs the company reports. Put `Not found in uploaded documents.` in any cell with no quote.

## Management statements
Quote each statement about outlook, guidance, or results. Say whether it repeats, raises, or cuts earlier guidance, quoting both.

## Changes to the bull case
Which point in `bull-case.md` this update strengthens or weakens, with the quote.

## Changes to the bear case
Which point in `bear-case.md` this update strengthens or weakens, with the quote.

## Data quality flags
Restatements, changed definitions, missing periods, or anything you could not verify. Write `None found` only if you checked.

## Scorecard inputs
Hand these to template 06. Do not score here.

Rules for this step: the Quote-first format from 00 applies to every line. Mark each KPI change as a fact (quoted) or an inference (labelled).
