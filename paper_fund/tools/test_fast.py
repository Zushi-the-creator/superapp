"""Walks the real engine + planner through past sessions. Usage: test_fast.py DATADIR [days]   (no files written)"""
import sys, copy, numpy as np, fund, scan, signals, plan
N = int(sys.argv[2]) if len(sys.argv) > 2 else 24; full, cal = scan.B, list(scan.cal); names = list(plan.FAST)
P = dict(start_capital={s: 100000 for s in names}, books={s: [s] for s in names}, benchmark_start=None, trades=[], orders=[], last_mark=dict(asof=cal[-N - 1], sleeves={s: 1e5 for s in names})); ev = lambda t: ([], []); FC = []
liq = sorted((t for t in full if t not in ('^VIX',)), key=lambda t: -np.mean([r[4] * r[5] for r in full[t][-63:]]))[:700] + ['SPY', 'XLK', '^VIX']; picks = {}
for d in cal[-N - 1:]:
    B = {t: [r for r in full[t][-420:] if r[0] <= d] for t in liq}; B = {t: r for t, r in B.items() if r}; fund.B = scan.B = B; scan.SPY = B['SPY']; fund.cal = scan.cal = [r[0] for r in B['SPY']]; fund.ASOF = scan.ASOF = d
    P, log, err, bk = fund.run(P, ev); assert not err, err
    F = scan.feats(); P['orders'] = [o for o in plan.plan(P | dict(start_capital=P['start_capital'] | dict(core=0, main=0, breakout=0, switch=0, random=0, revision=0), last_mark=dict(sleeves=P['last_mark']['sleeves'] | dict.fromkeys(('main', 'breakout', 'switch', 'random', 'revision'), 0))), F, dict(state='x'), {})[0] if o['sleeve'] in names]
    FC += plan.forecasts(P, P['orders'], len(FC)); sc = signals.scores(F); picks[d] = {s: len(signals.top(sc, plan.FAST[s][0])) for s in names}   # how many names qualified: a thin day gives a small basket
T = P['trades']; ix = {d: i for i, d in enumerate(cal)}; print({s: (sum(t['side'] == 'BUY' and t['sleeve'] == s for t in T), P['last_mark']['books'][s]['value']) for s in names}); print(fund.score(dict(forecasts=FC), P))
for s in names:
    h = plan.FAST[s][1]; b = [t for t in T if t['sleeve'] == s and t['side'] == 'BUY']; e = [t for t in T if t['sleeve'] == s and t['side'] == 'SELL']; cohorts = sorted({t['date'] for t in b})
    assert all(ix[y] - ix[x] == h for x, y in zip(cohorts, cohorts[1:])), s                       # rolls exactly every h sessions, no idle day
    assert all(sum(t['date'] == c for t in b) >= min(10, picks[cal[ix[c] - 1]][s]) - 1 for c in cohorts) and len(e) == sum(1 for t in b if ix[t['date']] + h < len(cal))
d1 = [t for t in T if t['sleeve'] == 'daily' and t['side'] == 'BUY']; assert all(t['signal'] < t['date'] and t['ticker'] for t in d1)
hp = np.prod([1 + np.mean([fund.bar(t, cal[ix[d] + 2])[1] / fund.bar(t, cal[ix[d] + 1])[1] * .9995 / 1.0005 - 1 for t in {x['ticker'] for x in d1 if x['signal'] == d}]) for d in sorted({t['signal'] for t in d1}) if ix[d] + 2 < len(cal)])
print('daily book by hand, before fees and whole-share rounding', round(hp * 1e5), 'engine', P['last_mark']['books']['daily']['value']); assert abs(hp - P['last_mark']['books']['daily']['value'] / 1e5) < .04
print('ALL TESTS PASSED')
