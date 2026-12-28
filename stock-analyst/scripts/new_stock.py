#!/usr/bin/env python3
"""Scaffold a new stock's permanent home folder and register it in config/stocks.json.

Usage:
  python3 scripts/new_stock.py --ticker AAPL --name "Apple Inc." --cik 0000320193
  python3 scripts/new_stock.py --folder ANTHROPIC --name "Anthropic" --status pending_cik

Refuses to overwrite an existing folder.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "stocks.json"
STOCKS_DIR = ROOT / "stocks"
SCORECARD_HEADER = [
    "period_end", "period_label", "source_doc", "source_section", "execution",
    "management_credibility", "momentum", "kpi_deltas", "quote_ref", "notes",
]
PLACEHOLDER = ("# {title}\n\nNot written yet. Run the template in `templates/{tpl}` "
               "with this stock's `filings/` folder attached, then replace this line.\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", help="e.g. AAPL (omit if not yet listed)")
    ap.add_argument("--folder", help="folder name under stocks/ (default: ticker)")
    ap.add_argument("--name", required=True)
    ap.add_argument("--cik", help="10-digit SEC CIK, zero-padded")
    ap.add_argument("--status", default="active", choices=["active", "pending_cik", "paused"])
    ap.add_argument("--notes", default="")
    args = ap.parse_args()

    folder_name = args.folder or args.ticker
    if not folder_name:
        sys.exit("Give --ticker or --folder.")
    target = STOCKS_DIR / folder_name
    if target.exists():
        sys.exit(f"{target.relative_to(ROOT)} already exists. Not overwriting.")

    with open(CONFIG, encoding="utf-8") as f:
        config = json.load(f)
    config["stocks"].append({
        "ticker": args.ticker, "name": args.name, "folder": folder_name,
        "cik": args.cik.zfill(10) if args.cik else None, "status": args.status, "notes": args.notes,
    })
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
        f.write("\n")

    (target / "filings").mkdir(parents=True)
    (target / "updates").mkdir()
    (target / "filings" / ".gitkeep").touch()
    (target / "updates" / ".gitkeep").touch()
    with open(target / "scorecard.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(SCORECARD_HEADER)
    for fname, title, tpl in [
        ("industry.md", "Industry overview", "01_industry_overview.md"),
        ("company-history-index.md", "Company history index", "02_company_history_index.md"),
        ("bull-case.md", "Bull case (Lynch pitch)", "03_bull_case_lynch.md"),
        ("bear-case.md", "Bear case (Munger invert)", "04_bear_case_munger.md"),
    ]:
        (target / fname).write_text(PLACEHOLDER.format(title=title, tpl=tpl), encoding="utf-8")

    print(f"Created {target.relative_to(ROOT)} and registered it in config/stocks.json.")
    print("Next: python3 scripts/ingest_edgar.py --ticker " + (args.ticker or folder_name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
