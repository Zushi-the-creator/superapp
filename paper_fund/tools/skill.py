"""Skill score: does a book choose better than random baskets? Every night after fund.py. Core functions used both on history (test_hist.py) and live.
Live (read-only): python3 tools/skill.py PAPER_FUND_DIR DATADIR   prints one line per finished 'beats' basket and one per book.
For each finished basket: excess over XLK, and percentile against 1,000 random baskets of the same size, same dates, same costs.
  pct_all  = against the whole eligible universe (the question asked)
  pct_like = against baskets with the same volatility (5 groups) and XLK-correlation (3 groups): removes the 'we just held volatile tech' answer.
Verdict per book uses pct_like only: z = sum(normal score of each percentile)/(sqrt(k)*WIDTH), at k >= NEED[book], one look."""
import sys, csv, json, math, zlib, numpy as np
from statistics import NormalDist
ND = NormalDist(); DRAWS = 1000
def draw(r, pools, rng, k=DRAWS):
    """k baskets; slot s is drawn from pools[s]; no name twice in one basket. Returns the equal-weight returns."""
    out = []; n = 0
    for _ in range(200):
        g = np.stack([p[rng.integers(0, len(p), k * 2)] for p in pools], 1); s = np.sort(g, 1); g = g[(np.diff(s, axis=1) > 0).all(1)] if g.shape[1] > 1 else g
        out.append(r[g].mean(1)); n += len(g)
        if n >= k: break
    return np.concatenate(out)[:k]
def pct(x, null): return (np.sum(null < x) + .5 * np.sum(null == x) + .5) / (len(null) + 1)
def score(r, picks, cell, rng):
    """r: return of every eligible name (nan = no price); picks: positions in r."""
    ok = np.flatnonzero(~np.isnan(r)); picks = [p for p in picks if p >= 0 and not np.isnan(r[p])]
    if len(picks) < 3: return None
    x = r[picks].mean(); pools = [ok[cell[ok] == cell[p]] for p in picks]
    return x, pct(x, draw(r, [ok] * len(picks), rng)), pct(x, draw(r, pools, rng))
def cells(L, lx):
    """L: log returns (days x names), lx: XLK log returns, the last 120 sessions up to the signal close."""
    rk = lambda q: q.argsort().argsort(); v = L[-63:].std(0); x = (L - L.mean(0)) / L.std(0); c = ((lx - lx.mean()) / lx.std()) @ x / len(lx); m = len(v); q = rk(v) * 5 // m; t = np.zeros(m, int)
    for a in range(5): s = q == a; t[s] = rk(c[s]) * 3 // s.sum()
    return q * 3 + t
WIDTH = 1.45   # sd of the normal score of a skill-free basket of 10 look-alike names (research/day_2027-01-02/test_hist2.py); 1.0 would call luck skill 12% of the time
def combine(p): return sum(ND.inv_cdf(min(max(q, .0005), .9995)) for q in p) / math.sqrt(len(p)) / WIDTH

def live(root, data):
    B = json.load(open(data + '/bars.json')); P = json.load(open(root + '/portfolio.json')); F = json.load(open(root + '/forecasts.json'))['forecasts']
    U = {r['signal_date']: r['tickers'].split() for r in csv.DictReader(open(root + '/shadow_picks.csv')) if r['rule'] == 'UNIVERSE'}
    X = {r[0]: r for r in B['XLK']}; cal = [r[0] for r in B['XLK']]; books = {}; c = (1 - .0005) / (1 + .0005); wait = void = 0
    for f in F:
        if f['kind'] != 'beats': continue
        if f.get('void'): void += 1; continue
        d = f['made']
        if d not in U: print(f"#{f['id']} {f['sleeve']}: no universe was recorded on {d}, cannot be scored"); continue
        tr = [t for t in P['trades'] if t['sleeve'] == f['sleeve'] and t['ticker'] in f['tickers']]; r = {}; bs = []; s0 = []; xs = []
        for t in f['tickers']:
            b = next((x for x in tr if x['side'] == 'BUY' and x['ticker'] == t and x.get('signal') == d), None); s = b and next((x for x in tr if x['side'] == 'SELL' and x['ticker'] == t and x['date'] > b['date']), None)
            if b and not s: r = {}; break
            if b: r[t] = s['qty'] * s['price'] / (b['qty'] * b['price']) - 1; bs.append(b['date']); s0.append(s['date']); xs.append(X[s['date']][1] / X[b['date']][1] - 1)
        if not r: wait += 1; continue
        b0 = max(sorted(set(bs)), key=bs.count)   # the planned entry: one name bought a day late does not move the whole basket
        s1 = max(set(s0), key=s0.count)                                     # the random baskets use the planned exit; an early exit of ours shows up as skill or its lack
        i = cal.index(d); win = cal[i - 120:i + 1]; N, L, R = [], [], []
        for t in sorted(set(U[d]) | set(r)):
            q = {x[0]: x for x in B.get(t, [])}
            if not all(w in q for w in win) or b0 not in q or q[d][4] < 10: continue
            h = [q[w] for w in win[-15:]]; atr = np.mean([max(y[2], x[4]) - min(y[3], x[4]) for x, y in zip(h, h[1:])]) / q[d][4]
            if atr >= .15: continue
            last = q[s1][1] if s1 in q else max(x for x in q.items() if x[0] < s1)[1][4]      # no exit bar: last close, never dropped
            N.append(t); L.append([q[w][6] for w in win]); R.append(r[t] if t in r else last / q[b0][1] * c - 1)
        L = np.diff(np.log(np.array(L, float)), axis=1).T; lx = np.diff(np.log([X[w][6] for w in win]))
        out = score(np.array(R), [N.index(t) for t in r if t in N], cells(L, lx), np.random.default_rng(zlib.crc32(f"{f['id']}{d}".encode())))
        if not out: wait += 1; continue
        x = float(np.mean(list(r.values()))); ex = x - float(np.mean(xs));   # XLK over each name's own dates, as in fund.py score()
        books.setdefault(f['sleeve'], []).append((d, ex, out[1], out[2]))
        print(f"#{f['id']} {f['sleeve']:12} {b0}->{s1} n={len(r)} ({sum(t in N for t in r)} ranked) of {len(N)} eligible | return {x*100:+.2f}% excess over XLK {ex*100:+.2f} points | percentile: all {out[1]*100:.0f}, like-for-like {out[2]*100:.0f}")
    for s, v in books.items():
        k = len(v); z = combine([q[3] for q in v]); e = np.array([q[1] for q in v]); need = NEED.get(s, 48)
        print(f"BOOK {s:12} baskets {k} of {need} needed | mean excess {e.mean()*100:+.2f} points | mean percentile like-for-like {np.mean([q[3] for q in v])*100:.0f} | " + (f'z={z:+.2f}, skill needs 1.64 (screen) or 3.2 (strong)' if k >= need else 'TOO EARLY, says nothing'))
    print('finished baskets', sum(map(len, books.values())), 'still open', wait, 'void', void)
NEED = dict(switch=59, main=86, breakout=127, daily=202, weekly_mom=711, weekly_panic=10277, monthly=192, revision=202)   # finished baskets for 80% power at z 1.64 (fund-coach, 2027-01-02): optimistic, past data holds survivors only. Before that a book is TOO EARLY
if __name__ == '__main__': live(sys.argv[1], sys.argv[2])
