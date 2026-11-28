"""Build the one-page overview (docs/overview.pdf, docs/overview.png) from the frozen AAPL
fixture and the demo output in outputs/. Every number is read from those files.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from _page import BLUE, INK2, M, ORANGE, W, Page

ROOT = Path(__file__).resolve().parents[1]
REPO_URL = "github.com/narasimhamungi/pit-fundamentals-store"


def main() -> None:
    fx = json.loads(next((ROOT / "fixtures" / "aapl").glob("*.json")).read_text())
    facts = sorted((f for f in fx["facts"] if f["concept"] == "net_income"), key=lambda f: f["filed_at"])
    demo = (ROOT / "outputs" / "aapl_pit_demo.txt").read_text()
    pe_b, pe_a = (float(x) for x in re.search(r"before=([\d.]+)x after=([\d.]+)x", demo).groups())
    orig, rest = facts[0], facts[-1]
    t0, t1 = pd.Timestamp(orig["filed_at"][:10]), pd.Timestamp(rest["filed_at"][:10])

    p = Page("Point-in-time SEC fundamentals store",
             "A bitemporal store of SEC EDGAR XBRL fundamentals that answers one question: what did we know about a "
             "company's fundamentals as of a given date? Each fact keeps its valid time (when it applies) and its knowledge "
             "time (when a filing made it public), so later restatements cannot leak into historical research or backtests.")
    y = p.flow(["SEC EDGAR filings\n(XBRL)", "Parse with Arelle", "Map raw tags to\ncanonical concepts",
                "Bitemporal table:\nvalid time and\nknowledge time", "fundamentals_asof\n(company, date)",
                "Airflow DAG;\nCI property test"], p.y0)
    fy = fx["period_end"][:4]
    y = p.tiles([(f"${orig['value'] / 1e9:.3f}bn", f"Apple FY{fy} net income in the\n{orig['form']} filed {t0:%d %b %Y}"),
                 (f"${rest['value'] / 1e9:.3f}bn", f"the same year after the\n{rest['form']} filed {t1:%d %b %Y}"),
                 (f"{pe_b:.2f}x vs {pe_a:.2f}x", "illustrative P/E, same price:\nwhat a backtest would see"),
                 ("filed <= as of", "property test: no fact is returned\nbefore it was public")], y + 5)

    a1 = p.chart(M + 8, y + 13, W - 2 * M - 8, 52, f"What a query for Apple's FY{fy} net income returns, by query date ($bn)")
    start, end = t0 - pd.Timedelta(days=60), t1 + pd.Timedelta(days=150)
    xs = [start, t0, t0, t1, t1, end]
    ys = [None, None, orig["value"] / 1e9, orig["value"] / 1e9, rest["value"] / 1e9, rest["value"] / 1e9]
    a1.plot(xs[2:], ys[2:], color=BLUE, lw=2.4, label="fundamentals_asof(date): what was known then")
    a1.plot([start, end], [rest["value"] / 1e9] * 2, color=ORANGE, lw=1.4, ls="--",
            label="fundamentals_latest: today's restated figure (look-ahead if backtested)")
    for t, f in ((t0, orig), (t1, rest)):
        a1.axvline(t, color=INK2, lw=0.6, ls=":")
        a1.text(t, 1.0, f" {f['form']} filed\n {t:%d %b %Y}", fontsize=6.2, color=INK2, va="bottom")
    a1.text(start + pd.Timedelta(days=5), 1.0, " nothing\n filed yet", fontsize=6.2, color=INK2, va="bottom")
    a1.set_ylim(0, rest["value"] / 1e9 * 1.35)
    a1.set_xlim(start, end)
    a1.legend(fontsize=6.3, frameon=False, loc="upper left")
    y2 = y + 13 + 52 + 12

    p.heading("Why it matters", M, y2, size=9.5)
    end_y = p.bullets([
        f"Apple's original FY{fy} 10-K reported net income of ${orig['value'] / 1e9:.3f}bn. The {rest['form']} filed on "
        f"{t1:%d %B %Y} restated it to ${rest['value'] / 1e9:.3f}bn after retrospective adoption of revised revenue "
        "recognition. The store keeps both, each with its filing accession.",
        f"A backtest that reads today's figure for a date before the restatement sees earnings that did not exist yet: on "
        f"the same illustrative price, P/E {pe_a:.2f}x instead of the {pe_b:.2f}x an investor saw.",
        "Point-in-time queries go through fundamentals_asof(...). The fundamentals_latest view returns the restated "
        "state on purpose and is named so it cannot be mistaken for a point-in-time answer.",
        "A Hypothesis property test checks that every fact returned has filed_at <= as_of; integration tests check there is "
        "no gap or overlap in knowledge time at the restatement boundary.",
    ], y2 + 6.5, width=130, size=7.2)
    p.footer("Data: SEC EDGAR, frozen AAPL fixture in fixtures/aapl/ with source links. The P/E inputs are demonstration "
             f"values, not SEC fundamentals. Built by scripts/build_overview.py. {REPO_URL}", end_y)
    p.save(ROOT / "docs")


if __name__ == "__main__":
    main()
