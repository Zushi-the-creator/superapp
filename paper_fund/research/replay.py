"""What if the fund had started N sessions ago? Usage: replay.py DATADIR [MAXBACK]
Runs the real planner and engine day by day, each day on bars cut at that day. Entry N = the open of the Nth session from the end; marked at the last close.
Not applied (no history): analyst ratings in breakout, news and earnings vetoes. Yahoo bars are already split-adjusted, so splits are not replayed."""
import sys, os, json, numpy as np
from multiprocessing import get_context
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import fund, scan, signals, plan
M = int(sys.argv[2]) if len(sys.argv) > 2 else 43; full, cal = scan.B, list(scan.cal); P0 = json.load(open(f'{fund.ROOT}/portfolio.json')); caps = P0['start_capital']; books = P0['books']
ix = {d: i for i, d in enumerate(cal)}; days = cal[-M - 1:]; cut, F, SC, MK = {}, {}, {}, {}
def use(d): fund.B = scan.B = cut[d]; scan.SPY = cut[d]['SPY']; fund.cal = scan.cal = cal[:ix[d] + 1]; fund.ASOF = scan.ASOF = d
for d in days:
    cut[d] = {}
    for t, r in full.items():
        k = len(r)
        while k and r[k - 1][0] > d: k -= 1
        if k: cut[d][t] = r[max(0, k - 420):k]
    use(d); F[d] = scan.feats(); SC[d] = signals.scores(F[d]); MK[d] = scan.market()
signals.scores = lambda f: SC[scan.ASOF]
EV = {}; ev = lambda t: (EV.get(t, []), [])
def div(t):
    for k in range(4):
        try: return t, fund.events(t)[0]
        except Exception as e: last = e
    raise last
def go(n):
    s = cal[-n - 1]; P = dict(start_capital=caps, books=books, benchmark_start=None, trades=[], orders=[], last_mark=dict(asof=s, sleeves={k: float(v) for k, v in caps.items()})); errs = []; path = {b: [100000.] for b in books}; path['XLK'] = [1.]; inv = {b: [] for b in books}
    for d in cal[-n - 1:]:
        use(d)
        if d != s:
            P, _, e, bk = fund.run(P, ev); errs += e
            for b, L in books.items(): path[b].append(P['last_mark']['books'][b]['value']); inv[b].append(1 - sum(bk[k]['cash'] for k in L) / path[b][-1])
            path['XLK'].append(1 + P['last_mark']['bench_pct']['XLK'] / 100)
        P['orders'] += [o for o in plan.plan(P, F[d], MK[d], {})[0] if o['sleeve'] not in {x['sleeve'] for x in P['orders']}] if d != cal[-1] else []
    m = P['last_mark']; d0 = cal[-n]; u = SC[s]['rev1']; px = lambda t, d, j: next((r[j] for r in full[t] if r[0] == d), np.nan)
    dd = {b: round(float((np.array(v) / np.maximum.accumulate(v) - 1).min()) * 100, 1) for b, v in path.items()}
    return dict(n=n, entry=d0, state=MK[s]['state'][:9], **{b: v['pct_after_tax'] for b, v in m['books'].items()}, XLK=m['bench_pct']['XLK'], SPY=m['bench_pct']['SPY'], universe=round(float(np.nanmean([px(t, cal[-1], 4) / px(t, d0, 1) - 1 for t in u])) * 100, 2), dd=dd, invested={b: round(float(np.mean(v)), 2) for b, v in inv.items()}), errs, P
if __name__ == '__main__':
    R, E, L = [], [], {}
    N = range(1, M + 1)
    with get_context('fork').Pool(4) as p: first = p.map(go, N, 4)
    with ThreadPoolExecutor(8) as x: EV.update(x.map(div, sorted({t['ticker'] for _, _, P in first for t in P['trades']} | {'SPY', 'XLK'})))      # dividends of everything ever held
    with get_context('fork').Pool(4) as p: out = p.map(go, N, 4)
    for n, (r, e, P) in zip(N, out): R.append(r); E += e + P['last_mark'].get('warnings', []); L[n] = P
    K = [k for k in R[0] if k not in ('dd', 'invested')]; print(' '.join(f'{k[:9]:>10}' for k in K)); [print(' '.join(f'{r[k]:>10}' for k in K)) for r in R]; print('\nengine errors:', sorted(set(E)))
    print('\nall', M, 'start days: median excess vs XLK, share of starts ahead of XLK / of universe')
    for b in books: x = np.array([r[b] - r['XLK'] for r in R]); y = np.array([r[b] - r['universe'] for r in R]); print(f'{b:13} {np.median(x):+6.1f} [{x.min():+.1f}..{x.max():+.1f}]  {100*(x>0).mean():.0f}% / {100*(y>0).mean():.0f}%')
    print('\nbook: average share invested | median result minus the same share of XLK | ahead on that basis, when XLK fell / rose'); dn = np.array([r['XLK'] < 0 for r in R]); print('XLK fell in', dn.sum(), 'of', M)
    for b in books: iv = np.array([r['invested'][b] for r in R]); x = np.array([r[b] - r['invested'][b] * r['XLK'] for r in R]); print(f'{b:13} {iv.mean():.2f} | {np.median(x):+.1f} | {(x > 0).mean() * 100:.0f}% | {(x[dn] > 0).mean() * 100:.0f}% / {(x[~dn] > 0).mean() * 100:.0f}%')
    print('\nworst fall inside the period'); [print(r['n'], r['entry'], r['dd']) for r in R if r['n'] in (1, 3, 6, 12, 22, 28, 42)]
    for n in ():
        for s in ('main', 'switch', 'breakout'): print(n, s, [(t['ticker'], round((full[t['ticker']][-1][4] / t['price'] - 1) * 100)) for t in L[n]['trades'] if t['side'] == 'BUY' and t['sleeve'] == s and t['date'] == cal[-n]])
    json.dump(R, open(os.path.join(sys.argv[1], 'replay.json'), 'w'))
