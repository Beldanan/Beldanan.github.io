#!/usr/bin/env python3
"""Pull official SEC EDGAR filings into each stock's filings/ folder.

Official sources only:
  - data.sec.gov/submissions/CIK##########.json  (filing index)
  - www.sec.gov/Archives/edgar/data/...          (primary filing documents)

Forms: 10-K, 10-Q, 8-K, DEF 14A (proxy), S-1, S-1/A, 424B4 (Anthropic IPO prospectus).
Window: last 5 years by default (--years).
Stdlib only. Idempotent: filings already in MANIFEST.csv with status "ok" are skipped.

Each filing is saved twice:
  filings/<date>_<form>_<accession>.htm   raw primary document (the official file)
  filings/text/<same stem>.txt             plain-text copy, so quotes are easy to check

Usage:
  python3 scripts/ingest_edgar.py                 # all active stocks in config/stocks.json
  python3 scripts/ingest_edgar.py --ticker NVDA   # one stock
  python3 scripts/ingest_edgar.py --dry-run       # list what would be fetched

Set SEC_USER_AGENT to "Your Name your@email.example" as SEC fair-access policy asks.
The default is a generic label; no personal details are stored in the repo.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html.parser
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "stocks.json"
STOCKS_DIR = ROOT / "stocks"

FORMS = {"10-K", "10-Q", "8-K", "DEF 14A", "S-1", "S-1/A", "424B4"}
USER_AGENT = os.environ.get("SEC_USER_AGENT", "stock-analyst-paper-test (set SEC_USER_AGENT)")
SLEEP_BETWEEN_REQUESTS = 0.2  # SEC fair-access limit is 10 requests/second
MANIFEST_FIELDS = [
    "accession", "form", "filing_date", "report_date", "primary_document",
    "source_url", "local_file", "text_file", "sha256", "downloaded_utc", "status",
]


class _HTMLText(html.parser.HTMLParser):
    """Very small HTML-to-text converter (stdlib only)."""
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6",
             "table", "section", "hr"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

    def text(self):
        t = "".join(self.parts).replace("\xa0", " ")
        t = re.sub(r"[ \t]+", " ", t)
        t = re.sub(r"\n\s*\n+", "\n\n", t)
        return t.strip() + "\n"


def html_to_text(raw_bytes):
    parser = _HTMLText()
    parser.feed(raw_bytes.decode("utf-8", errors="replace"))
    return parser.text()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    time.sleep(SLEEP_BETWEEN_REQUESTS)
    return data


def load_config():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)["stocks"]


def list_filings(cik, cutoff):
    """Return filings (dicts) for a CIK, newest first, within the form set and date window."""
    cik10 = str(cik).zfill(10)
    index = json.loads(fetch(f"https://data.sec.gov/submissions/CIK{cik10}.json"))
    blocks = [index["filings"]["recent"]]
    for extra in index["filings"].get("files", []):  # older filings are paged separately
        blocks.append(json.loads(fetch(f"https://data.sec.gov/submissions/{extra['name']}")))

    out = []
    for block in blocks:
        for form, fdate, rdate, acc, primary in zip(
                block["form"], block["filingDate"], block.get("reportDate", [""] * len(block["form"])),
                block["accessionNumber"], block["primaryDocument"]):
            if form not in FORMS or not primary:
                continue
            if dt.date.fromisoformat(fdate) < cutoff:
                continue
            out.append({"form": form, "filing_date": fdate, "report_date": rdate,
                        "accession": acc, "primary_document": primary, "cik": int(cik10)})
    out.sort(key=lambda r: r["filing_date"], reverse=True)
    return out


def read_manifest(path):
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {row["accession"]: row for row in csv.DictReader(f)}


def write_manifest(path, rows):
    rows = sorted(rows.values(), key=lambda r: r["filing_date"], reverse=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def ingest_stock(stock, years, dry_run):
    folder = STOCKS_DIR / stock["folder"]
    filings_dir = folder / "filings"
    text_dir = filings_dir / "text"
    manifest_path = filings_dir / "MANIFEST.csv"
    label = stock.get("ticker") or stock["folder"]

    if not stock.get("cik"):
        print(f"[{label}] SKIP: no CIK set in config/stocks.json (status: {stock.get('status')})")
        return 0, 0

    cutoff = dt.date.today().replace(year=dt.date.today().year - years)
    filings = list_filings(stock["cik"], cutoff)
    print(f"[{label}] {len(filings)} filings in window (forms {sorted(FORMS)}, since {cutoff})")
    if dry_run:
        for f in filings:
            print(f"  {f['filing_date']}  {f['form']:<8} {f['accession']}  {f['primary_document']}")
        return len(filings), 0

    filings_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(manifest_path)
    ok = failed = 0

    for f in filings:
        prev = manifest.get(f["accession"])
        if prev and prev.get("status") == "ok" and (ROOT / prev["local_file"]).exists():
            continue  # already have it

        ext = Path(f["primary_document"]).suffix.lower() or ".htm"
        stem = f"{f['filing_date']}_{f['form'].replace(' ', '').replace('/', '-')}_{f['accession']}"
        local = filings_dir / f"{stem}{ext}"
        text_file = text_dir / f"{stem}.txt"
        url = (f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/"
               f"{f['accession'].replace('-', '')}/{f['primary_document']}")
        row = {**f, "source_url": url, "local_file": str(local.relative_to(ROOT)),
               "text_file": "", "sha256": "", "downloaded_utc": "", "status": ""}
        try:
            raw = fetch(url)
            local.write_bytes(raw)
            row["sha256"] = hashlib.sha256(raw).hexdigest()
            if ext in (".htm", ".html"):
                text_file.write_text(html_to_text(raw), encoding="utf-8")
                row["text_file"] = str(text_file.relative_to(ROOT))
            row["downloaded_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            row["status"] = "ok"
            ok += 1
            print(f"  ok   {f['filing_date']} {f['form']:<8} {f['accession']}")
        except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
            row["status"] = f"error: {e}"
            failed += 1
            print(f"  FAIL {f['filing_date']} {f['form']:<8} {f['accession']}  {e}")
        manifest[f["accession"]] = row
        write_manifest(manifest_path, manifest)  # save progress after every filing

    write_manifest(manifest_path, manifest)
    return ok, failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ticker", help="only this ticker or folder name")
    ap.add_argument("--years", type=int, default=5, help="how many years back (default 5)")
    ap.add_argument("--dry-run", action="store_true", help="list filings, fetch nothing")
    args = ap.parse_args()

    stocks = load_config()
    if args.ticker:
        stocks = [s for s in stocks if args.ticker in (s.get("ticker"), s["folder"])]
        if not stocks:
            sys.exit(f"No stock matches {args.ticker!r} in config/stocks.json")

    total_ok = total_fail = 0
    for stock in stocks:
        if stock.get("status") != "active" and not args.ticker:
            print(f"[{stock.get('ticker') or stock['folder']}] skipped (status: {stock.get('status')})")
            continue
        ok, fail = ingest_stock(stock, args.years, args.dry_run)
        total_ok += ok
        total_fail += fail

    print(f"\nDone. downloaded={total_ok} failed={total_fail}")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
