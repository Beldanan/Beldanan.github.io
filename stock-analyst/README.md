# Paper-testing stock analyst

A paper-only stock research system based on the "Build Your Own Stock Analyst with Claude" method, with these rules baked into every template:

- **Quote first.** Every factual claim is preceded by an exact quote from a document in that stock's `filings/` folder, with the document name and section.
- **Not in the documents?** The answer is `Not found in uploaded documents.`
- **Most recent period wins.** Older data is flagged `OLDER DATA`.
- **Inferences** are marked `(inferred from [source])`.
- **PAPER ONLY.** No broker connection, no real orders.

Pilot stocks: NVDA, BRK-B, ANTHROPIC (CIK and ticker pending).

## Layout

```
config/stocks.json          the stock register (ticker, folder, CIK, status)
stocks/<FOLDER>/            the permanent home for one stock
  filings/                  official SEC documents only, plus MANIFEST.csv and text/
  updates/<YYYY>-Q<N>.md    one file per reporting period (template 05)
  industry.md               template 01
  company-history-index.md  template 02
  bull-case.md              template 03 (Lynch pitch)
  bear-case.md              template 04 (Munger invert)
  scorecard.csv             one row per period (template 06)
templates/                  prompt templates, 00 to 06
scripts/ingest_edgar.py     pulls filings from SEC EDGAR (stdlib only)
scripts/paper_trade.py      signal from the latest scorecard row, logged to paper_trading/
scripts/new_stock.py        scaffolds a new stock folder
paper_trading/signals_log.csv
tests/                      unit tests for signal rules and validation
```

## Run the tests

```
python3 -m unittest discover -s stock-analyst/tests -v
```

## How to add a stock

1. Confirm the ticker and the SEC CIK on EDGAR. For a recently listed company, take the CIK from its S-1 or 424B prospectus.
2. Scaffold the folder:
   ```
   python3 stock-analyst/scripts/new_stock.py --ticker TICKER --name "Company Name" --cik 0000000000
   ```
   For a company without a ticker yet: `--folder NAME --status pending_cik`.
3. Pull its filings:
   ```
   SEC_USER_AGENT="Your Name your@email.example" python3 stock-analyst/scripts/ingest_edgar.py --ticker TICKER
   ```
4. Run templates 01 to 04 in a Claude project (00 first), with the filings attached. Save each answer to its file.

## How to run a quarterly update

1. Ingest the new filings (step 3 above). Check that `filings/MANIFEST.csv` has a new row with `status = ok`.
2. Write `updates/<YYYY>-Q<N>.md` with template 05. Attach the new 10-Q or 10-K, plus the last update and the bull and bear memos.
3. Turn that update into one scorecard row with template 06. Append it to `scorecard.csv` and confirm `quote_ref` is filled in.
4. Log the paper signal. Type the closing price in by hand, because v1 has no paid feed:
   ```
   python3 stock-analyst/scripts/paper_trade.py TICKER --price 123.45 --price-source "Exchange close 2026-12-24, typed by hand"
   ```
   Use `--dry-run` to see the signal without logging it.
5. Revise `bull-case.md` and `bear-case.md` if the update changes the picture.

## Cron (small Linux box)

Weekly ingestion, Monday 07:00 Brisbane time (21:00 UTC Sunday):

```
CRON_TZ=Australia/Brisbane
0 7 * * 1  cd /path/to/Beldanan.github.io/stock-analyst && SEC_USER_AGENT="Your Name your@email.example" python3 scripts/ingest_edgar.py >> logs/ingest.log 2>&1
```

Template runs and paper logging are manual in v1. They need a Claude project with the filings attached, and a typed-in price.

## Rules for the data

- Filings come from SEC EDGAR only: `data.sec.gov` for the index, `www.sec.gov/Archives` for the documents.
- Forms: 10-K, 10-Q, 8-K, DEF 14A (proxy), and S-1, S-1/A, 424B4 (Anthropic IPO documents). Last 5 years by default.
- Exhibits are not downloaded in v1, only the primary document of each filing.
- Each filing is kept as the original and as a text copy, so quotes can be checked.
- SEC asks for a real contact in the User-Agent. Set `SEC_USER_AGENT`. The repo holds no personal details.

## Status (end of this build)

- Done: scaffolding, all 7 templates, ingestion script, paper-trading script, tests (9 passing), stock folders for the three pilots.
- Blocked: NVDA filings are not downloaded yet. The filing index (data.sec.gov) works, but the document host `www.sec.gov` returns HTTP 403 from the session proxy. The allowlist shows the host, so this needs a check on the proxy or environment side. Re-run `ingest_edgar.py --ticker NVDA` once it works.
- Not started: NVDA update, scorecard rows, and the NVDA memos. They need the filings first.
- Open: Anthropic's ticker and CIK. Set them in `config/stocks.json` once confirmed.
