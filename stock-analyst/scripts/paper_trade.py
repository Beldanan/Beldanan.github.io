#!/usr/bin/env python3
"""Paper-trading signals derived from each stock's scorecard.

PAPER ONLY. No broker connection, no real orders. Logs a signal to paper_trading/signals_log.csv.

Signal rules, applied to the MOST RECENT scorecard row (older rows are flagged, not used):
  1. EXIT / AVOID     if execution == Deteriorating  OR  management_credibility == Weak
  2. CANDIDATE BUY    if execution == Improving AND management_credibility == Strong AND momentum == Better
  3. HOLD             anything else

Prices: no paid data feeds in v1, so the price is entered by hand with --price and its source is
recorded with --price-source. Every log line carries the scorecard quote_ref it came from.

Usage:
  python3 scripts/paper_trade.py NVDA --price 123.45 --price-source "NASDAQ close 2026-12-24, typed in by hand"
  python3 scripts/paper_trade.py NVDA --dry-run          # show the signal, log nothing
"""
import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CONFIG = ROOT / "config" / "stocks.json"
STOCKS_DIR = ROOT / "stocks"
SIGNAL_LOG = ROOT / "paper_trading" / "signals_log.csv"

SCORECARD_FIELDS = [
    "period_end", "period_label", "source_doc", "source_section", "execution",
    "management_credibility", "momentum", "kpi_deltas", "quote_ref", "notes",
]
VALID = {
    "execution": {"Improving", "Stable", "Deteriorating"},
    "management_credibility": {"Strong", "Mixed", "Weak"},
    "momentum": {"Better", "Same", "Worse"},
}
LOG_FIELDS = [
    "logged_date_brisbane", "ticker", "period_end", "period_label", "signal", "rule",
    "execution", "management_credibility", "momentum", "price", "price_source",
    "quote_ref", "older_rows_ignored", "paper_only",
]
BRISBANE = dt.timezone(dt.timedelta(hours=10))  # AEST, no DST


def validate_row(row, lineno):
    missing = [k for k in ("period_end", "execution", "management_credibility", "momentum", "quote_ref")
               if not (row.get(k) or "").strip()]
    if missing:
        raise ValueError(f"scorecard line {lineno}: missing {', '.join(missing)}")
    for field, allowed in VALID.items():
        if row[field] not in allowed:
            raise ValueError(f"scorecard line {lineno}: {field}={row[field]!r} not in {sorted(allowed)}")
    try:
        dt.date.fromisoformat(row["period_end"])
    except ValueError:
        raise ValueError(f"scorecard line {lineno}: period_end must be YYYY-MM-DD")


def read_scorecard(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows, start=2):  # line 1 is the header
        validate_row(row, i)
    return rows


def signal_for(row):
    """Return (signal, rule) for one scorecard row. Exit is checked first."""
    if row["execution"] == "Deteriorating" or row["management_credibility"] == "Weak":
        return "EXIT_AVOID", "execution=Deteriorating or management_credibility=Weak"
    if (row["execution"] == "Improving" and row["management_credibility"] == "Strong"
            and row["momentum"] == "Better"):
        return "CANDIDATE_BUY", "execution=Improving and management_credibility=Strong and momentum=Better"
    return "HOLD", "no buy or exit rule matched"


def latest_and_older(rows):
    """Most recent period wins. Returns (latest_row, count_of_older_rows_ignored)."""
    ordered = sorted(rows, key=lambda r: r["period_end"], reverse=True)
    return ordered[0], len(ordered) - 1


def resolve_stock(ticker):
    with open(CONFIG, encoding="utf-8") as f:
        stocks = json.load(f)["stocks"]
    for s in stocks:
        if ticker in (s.get("ticker"), s["folder"]):
            return s
    sys.exit(f"Unknown ticker {ticker!r}. Check config/stocks.json.")


def append_log(entry):
    new_file = not SIGNAL_LOG.exists()
    SIGNAL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(SIGNAL_LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            w.writeheader()
        w.writerow(entry)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ticker")
    ap.add_argument("--price", type=float, help="price typed in by hand (required unless --dry-run)")
    ap.add_argument("--price-source", default="", help="where the price came from, with date")
    ap.add_argument("--dry-run", action="store_true", help="print the signal, log nothing")
    args = ap.parse_args()

    stock = resolve_stock(args.ticker)
    label = stock.get("ticker") or stock["folder"]
    rows = read_scorecard(STOCKS_DIR / stock["folder"] / "scorecard.csv")
    if not rows:
        sys.exit(f"[{label}] No scorecard rows yet. Run template 06 on an update first. Nothing logged.")

    latest, older = latest_and_older(rows)
    signal, rule = signal_for(latest)
    print(f"[{label}] period {latest['period_end']} ({latest['period_label']})")
    print(f"  execution={latest['execution']}  management={latest['management_credibility']}  "
          f"momentum={latest['momentum']}")
    print(f"  SIGNAL: {signal}  (rule: {rule})")
    print(f"  quote_ref: {latest['quote_ref']}")
    if older:
        print(f"  NOTE: {older} older scorecard row(s) ignored. Most recent period wins.")

    if args.dry_run:
        print("  dry run: nothing logged.")
        return 0
    if args.price is None:
        sys.exit("A --price is required to log a signal (typed in by hand; no paid feed in v1).")

    today = dt.datetime.now(BRISBANE).date().isoformat()
    append_log({
        "logged_date_brisbane": today, "ticker": label, "period_end": latest["period_end"],
        "period_label": latest["period_label"], "signal": signal, "rule": rule,
        "execution": latest["execution"], "management_credibility": latest["management_credibility"],
        "momentum": latest["momentum"], "price": f"{args.price:.4f}",
        "price_source": args.price_source or "not given", "quote_ref": latest["quote_ref"],
        "older_rows_ignored": older, "paper_only": "yes",
    })
    print(f"  logged to {SIGNAL_LOG.relative_to(ROOT)} (PAPER ONLY, {today} Brisbane, price {args.price:.4f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
