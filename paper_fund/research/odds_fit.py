"""Builds and tests the chance model of tools/odds.py. Usage: odds_fit.py SAMPLE.npz [--write] [--rates]   (--rates reads SPY and XLK again; SAMPLE from odds_sample.py; ~30 s)
win: net return above 0. beat: net return above XLK's over the same opens. Volatility enters only for 21 and 90 sessions: for 1 and 5 it did not order results out of sample.
A rule's own record is weighted by its independent periods n: n / (n + 30). Market correction: 2016-2026 was unusually good, so the win chance moves half way to the market's long-run rate (SPY since 1993; in the test, only years already known).
DANGER (SPY 7-15% below its high on the signal day): an extra step per rule, weighted the same way by the few independent DANGER periods.
Test: every year 2022-2026 is predicted with a model that saw only earlier years. SURVIVORS ONLY: delisted companies are missing, so the chances are still slightly high."""
import sys, os, json, numpy as np, warnings; warnings.filterwarnings('ignore')
from statistics import NormalDist
Z = np.load(sys.argv[1]); A, D = Z['A'], Z['D']; i = A[:, 0].astype(int); Y = D[i].astype('M8[Y]').astype(int) + 1970; RU = ['mom', 'brk', 'random', 'rev5', 'momvol', 'volspike']; HZ = (1, 5, 21, 90); v = np.maximum(A[:, 2], .004)
PR = os.path.dirname(os.path.abspath(__file__)) + '/odds_rates.json'
if '--rates' in sys.argv:   # SPY and XLK since their first day, Yahoo adjusted opens: start year, and whether the next h sessions earned more than 0.1%
    import requests, datetime as dt; o = {}
    for t in ('SPY', 'XLK'):
        r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=0, period2=int(dt.datetime(2027, 1, 1).timestamp()), interval='1d'), headers={'User-Agent': 'Mozilla/5.0'}, timeout=60).json()['chart']['result'][0]; q = r['indicators']; O = np.array([a * b / c if a and c else np.nan for a, b, c in zip(q['quote'][0]['open'], q['adjclose'][0]['adjclose'], q['quote'][0]['close'])], float); ok = ~np.isnan(O); O = O[ok]; E = np.array(r['timestamp'])[ok]
        o[t] = {str(h): [[int(y), int((O[h:][m] / O[:-h][m] > 1.001).sum()), int(m.sum())] for e in [np.array([dt.datetime.utcfromtimestamp(int(x)).year for x in E[h:]])] for y in np.unique(e) for m in [e == y]] for h in HZ}   # grouped by the year in which the result became known
    json.dump(o, open(PR, 'w'))
RT = json.load(open(PR)); rate = lambda t, h, y=9999: (lambda L: sum(r[1] for r in L) / sum(r[2] for r in L))([r for r in RT[t][str(h)] if r[0] < y])   # only years before y
LIVE = {1: ['rev5'], 5: ['momvol', 'volspike'], 21: ['momvol'], 90: ['mom', 'brk', 'random']}; N0 = 30; sig = lambda z: 1 / (1 + np.exp(-z)); lo = lambda p: np.log(p / (1 - p)); ND = NormalDist()
def logit(X, y, l2=5.):
    b = np.zeros(X.shape[1])
    for _ in range(12): p = sig(X @ b); b += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + np.diag(np.r_[1e-6, np.full(len(b) - 1, l2)]), X.T @ (y - p) - l2 * np.r_[0, b[1:]])
    return b
DH = (5, 21)   # the DANGER step stays only where it lowered the error on unseen years: 5 and 21 sessions, not 1 and 90 (8 unseen periods)
DG = (A[:, 6] <= -.07) & (A[:, 6] > -.15)   # DANGER on the signal day
def fit(tr, hi, h, y0=9999):
    f = A[:, 13 + 3 * hi] - .0012; x = A[:, 14 + 3 * hi] - .001; sp = A[:, 15 + 3 * hi]; l = np.log(v / .025); X = np.column_stack([np.ones(len(f)), l, l * l]); sub = tr & (np.arange(len(f)) % 7 == 0); u = np.unique(i[tr], return_index=True)[1]; shift = CORR * .5 * (lo(rate('SPY', h, y0)) - lo((sp[tr][u] > .001).mean())); m = {}
    for nm, y in (('win', f > 0), ('beat', f > x)):
        y = y.astype(float); b = logit(X[sub], y[sub]) if h > 5 else np.array([lo(y[tr].mean()), 0, 0]); p = sig(X @ b); rule = {}; dang = {}
        for r, k in enumerate(RU): a = tr & (A[:, 7 + r] > 0); n = len(np.unique(i[a] // h)); rule[k] = float((lo(y[a].mean()) - lo(p[a].mean())) * n / (n + N0))
        for r, k in enumerate(RU): a = tr & (A[:, 7 + r] > 0); g = a & DG; n = len(np.unique(i[g] // h)); dang[k] = float(np.clip(lo(np.clip(y[g].mean(), .02, .98)) - lo(p[g].mean()) - lo(y[a].mean()) + lo(p[a].mean()), -2, 2) * n / (n + N0)) if n and h in DH else 0.
        b = b.copy(); b[0] += shift if nm == 'win' else 0; m[nm] = dict(b=[round(float(q), 5) for q in b], rule={k: round(q, 4) for k, q in rule.items()}, danger={k: round(q, 4) for k, q in dang.items()})
    s = v[tr] * h ** .5; z = np.log1p(np.maximum(f[tr], -.99)) / s; zr = z - np.log1p(x[tr]) / s; q = np.nanquantile(z, [.16, .2, .5, .8, .84]); qr = np.nanquantile(zr, [.16, .84]); m['z'] = dict(sd=round(float(q[4] - q[0]) / 2, 4), sdrel=round(float(qr[1] - qr[0]) / 2, 4), lo=round(float(q[1] - q[2]), 4), hi=round(float(q[3] - q[2]), 4)); return m
CORR = 1
def build(cut=None, y0=9999): return dict(xlk={str(h): round(float(sig(.5 * (lo(rate('XLK', h, y0)) + lo(np.mean(A[np.unique(i[~np.isnan(A[:, 14 + 3 * a])], return_index=True)[1], 14 + 3 * a] > .001))))), 4) for a, h in enumerate(HZ)}, holds={str(h): fit(~np.isnan(A[:, 13 + 3 * a]) & ((i + h + 2 < cut) if cut else True), a, h, y0) for a, h in enumerate(HZ)})
def baskets():
    """Chance that one whole round of a strategy ends with a profit: the basket of every past day, with the same market correction."""
    out = {}
    for bk, k, h in (('mix', 'mom', 90), ('switch', 'mom', 90), ('breakout', 'brk', 90), ('random', 'random', 90), ('daily', 'rev5', 1), ('weekly_mom', 'momvol', 5), ('weekly_panic', 'volspike', 5), ('monthly', 'momvol', 21)):
        a = HZ.index(h); f = A[:, 13 + 3 * a] - .0012; x = A[:, 14 + 3 * a] - .001; sp = A[:, 15 + 3 * a]; r = A[:, 7 + RU.index(k)]; m = (r > 0) & ~np.isnan(f) & ((r <= 5) if bk == 'mix' else True); d, ix = np.unique(i[m], return_inverse=True); n = np.bincount(ix); g = np.bincount(ix, f[m]) / n; X = np.bincount(ix, x[m]) / n; s = np.bincount(ix, sp[m]) / n
        if bk == 'mix': g = .4 * g + .4 * X
        isd = np.isin(d, np.unique(i[DG])); nd = len(np.unique(d[isd] // h)); w = nd / (nd + N0) if h in DH else 0; sh = lambda q: float(w * (lo(np.clip(q[isd].mean(), .02, .98)) - lo(q.mean())))
        out[bk] = dict(danger=[round(sh(g > 0), 4), round(sh(g > X), 4)], dperiods=nd, win=round(float(sig(lo((g > 0).mean()) + .5 * (lo(rate('SPY', h)) - lo((s > .001).mean())))), 3), raw=round(float((g > 0).mean()), 3), beat=round(float((g > X).mean()), 3), periods=int(len(np.unique(d // h))))
    return out
def spread():
    """How far the share of winners among ALL purchases of one day (the nine books together) strays from its average: stocks move together, so much more than coin flips."""
    o = [[], []]
    for d in np.unique(i):
        a = A[i == d]; w = b = t = 0
        for k, hi, m in (('mom', 3, 5), ('mom', 3, 10), ('brk', 3, 10), ('random', 3, 10), ('rev5', 0, 10), ('momvol', 1, 10), ('volspike', 1, 10), ('momvol', 2, 10)):
            r = a[:, 7 + RU.index(k)]; q = a[(r > 0) & (r <= m)]; f = q[:, 13 + 3 * hi] - .0012; x = q[:, 14 + 3 * hi] - .001; g = ~np.isnan(f); w += (f[g] > 0).sum(); b += (f[g] > x[g]).sum(); t += g.sum()
        if t >= 70: o[0].append(w / t); o[1].append(b / t)
    return dict(win=[round(float(v), 3) for v in np.quantile(o[0], [.1, .9]) - np.mean(o[0])], beat=[round(float(v), 3) for v in np.quantile(o[1], [.1, .9]) - np.mean(o[1])], days=len(o[0]))
FULL = build(); FULL['baskets'] = baskets(); FULL['spread'] = spread(); P = os.path.dirname(os.path.abspath(__file__)) + '/odds_model.json'; json.dump(FULL, open(P if '--write' in sys.argv else '/dev/null', 'w'), indent=1)
if not os.path.exists(P): sys.exit('no model yet: run with --write')
sys.path.insert(0, os.path.dirname(P) + '/../tools'); import odds
def test():
 T = {h: [] for h in HZ}; C = []; rng = np.random.default_rng(3)
 for y in range(2019, 2027):   # from 2019: a start in 2022 hid the worst years
     odds.M = build(i[Y == y].min(), y)
     for a, h in enumerate(HZ):
         f = A[:, 13 + 3 * a] - .0012; x = A[:, 14 + 3 * a] - .001
         for k in LIVE[h]:
             for j in np.flatnonzero((Y == y) & (A[:, 7 + RU.index(k)] > 0) & ~np.isnan(f)):
                 w, b, (p, q) = odds.chance(k, v[j], h, danger=DG[j]); T[h].append((i[j], w, b, f[j] > 0, f[j] > x[j], p <= f[j] <= q, RU.index(k), DG[j]))
                 if h == 90:
                     for g, c in ((5, 1), (21, 2)):   # the same trade g sessions later, with its price move known
                         m = np.log1p(A[j, 13 + 3 * c]); mx = np.log1p(A[j, 14 + 3 * c])
                         if m == m: w, b, _ = odds.chance(k, v[j], h - g, m - .0012, m - mx, DG[j]); C.append((g, w, b, f[j] > 0, f[j] > x[j], i[j]))
 return T, C
def line(R, c, o, n=5):
    e = np.quantile(R[:, c], np.linspace(0, 1, n + 1)); return ' '.join(f'{100 * R[m, c].mean():.0f}->{100 * R[m, o].mean():.0f}' for s, t in zip(e, e[1:]) for m in [(R[:, c] >= s) & (R[:, c] <= t)])
print('OUT OF SAMPLE 2022-2026, live rules only. said -> happened, in %, groups from the lowest to the highest chance')
for CORR in (0, 1):
  T, C = test(); print('with the long-run market correction' if CORR else 'without the long-run market correction')
  for h in HZ: R = np.array(T[h], float); G = R[R[:, 7] > 0]; print(f'hold {h:2}: {len(R)} stocks, {len(np.unique(R[:, 0] // h))} separate periods | profit said {100*R[:,1].mean():.1f} happened {100*R[:,3].mean():.1f} [{line(R,1,3) if h > 5 else "one chance per rule"}] | beats XLK said {100*R[:,2].mean():.1f} happened {100*R[:,4].mean():.1f} | inside the 6-of-10 range {100*R[:,5].mean():.0f}% | DANGER days: {len(G)} stocks, {len(np.unique(G[:, 0] // h))} periods, profit {100*G[:,1].mean():.0f}->{100*G[:,3].mean():.0f}, beats XLK {100*G[:,2].mean():.0f}->{100*G[:,4].mean():.0f}')
C = np.array(C, float)
for g in (5, 21): R = C[C[:, 0] == g]; print(f'90-session trade seen after {g} sessions: profit {line(R,1,3)} | beats XLK {line(R,2,4)}')
