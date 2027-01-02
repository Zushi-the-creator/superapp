# The rule change chosen for 2027-02-01 (W050). Not installed yet.
1. `git apply --check research/pending/stop_and_cost_2027-02.patch` from the repository root; if it fails, fix the context line only.
2. Apply, run the five tests and `test_w041.py`. Without the new fields no result changes.
3. portfolio.json: `"park": {"from": "2027-02-01", "ticker": "SPY"}`.
4. rules.md, the 50% stop line: replace "והתיק נשאר במזומן" with: "הניסוי הסתיים: הציון, אחרי מס, מוקפא ביום המכירה האחרונה, ומושווה ל-SPY ול-XLK של אותו יום. מ-2027-02-01 הכסף חונה ב-SPY מהפתיחה שאחרי המכירה, בכל רמת VIX, בשורה נפרדת שאינה נספרת בשום תשואה, סבב, ציון או מדד." Add version row 1.3.
5. Show `parked` on the page. Backtest auditor reviews before the switch.
Rejected for February: Mix's idle $20,000 in XLK. It adds market exposure, not skill, and blurs what Mix tests.
