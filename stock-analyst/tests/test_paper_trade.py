#!/usr/bin/env python3
"""Tests for the paper-trading signal rules and scorecard validation.

Run: python3 -m unittest discover -s stock-analyst/tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import paper_trade as pt  # noqa: E402


def row(**kw):
    base = {"period_end": "2026-09-30", "period_label": "2026-Q3", "execution": "Stable",
            "management_credibility": "Mixed", "momentum": "Same", "quote_ref": "updates/2026-Q3.md#x"}
    base.update(kw)
    return base


class SignalRules(unittest.TestCase):
    def test_candidate_buy(self):
        s, _ = pt.signal_for(row(execution="Improving", management_credibility="Strong", momentum="Better"))
        self.assertEqual(s, "CANDIDATE_BUY")

    def test_deteriorating_is_exit(self):
        s, _ = pt.signal_for(row(execution="Deteriorating", management_credibility="Strong", momentum="Better"))
        self.assertEqual(s, "EXIT_AVOID")

    def test_weak_management_is_exit_even_when_improving(self):
        s, _ = pt.signal_for(row(execution="Improving", management_credibility="Weak", momentum="Better"))
        self.assertEqual(s, "EXIT_AVOID")

    def test_partial_buy_conditions_hold(self):
        s, _ = pt.signal_for(row(execution="Improving", management_credibility="Strong", momentum="Same"))
        self.assertEqual(s, "HOLD")

    def test_anything_else_holds(self):
        s, _ = pt.signal_for(row())
        self.assertEqual(s, "HOLD")


class Validation(unittest.TestCase):
    def test_bad_enum_rejected(self):
        with self.assertRaises(ValueError):
            pt.validate_row(row(execution="Great"), 2)

    def test_missing_quote_ref_rejected(self):
        with self.assertRaises(ValueError):
            pt.validate_row(row(quote_ref=""), 2)

    def test_bad_date_rejected(self):
        with self.assertRaises(ValueError):
            pt.validate_row(row(period_end="30/09/2026"), 2)

    def test_most_recent_period_wins(self):
        rows = [row(period_end="2026-06-30"), row(period_end="2026-09-30"), row(period_end="2025-12-31")]
        latest, older = pt.latest_and_older(rows)
        self.assertEqual(latest["period_end"], "2026-09-30")
        self.assertEqual(older, 2)


if __name__ == "__main__":
    unittest.main()
