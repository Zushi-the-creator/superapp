"""Portfolio backtest of the candidate $100k books, 9 start offsets each. Usage: books_bt.py hist.npz
Signal close i, trade open i+1, 0.05% per side, full-book roll every h sessions. 25% tax on the net realized gain at each year end, and on the final gain.
SURVIVORS ONLY: levels are inflated, so the honest yardstick is the same book with RANDOM picks from the same universe (40 seeds)."""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
Z = np.load(sys.argv[1]); D, O, C, DV = (Z[k] for k in ('dates', 'O', 'C', 'DV')); T = list(Z['tickers']); iS, iX = T.index('SPY'), T.index('XLK'); n = len(D); yr = D.astype('M8[Y]').astype(int) + 1970
O = np.where((O > 0) & (np.abs(np.log(O / C)) < .5), O, np.nan); spy, xlk = C[:, iS].astype(float), C[:, iX].astype(float)
sr = Z['SPYRAW']; dd = np.array([sr[i] / sr[max(0, i - 251):i + 1].max() - 1 for i in range(n)]); DANGER = (dd <= -.07) & (dd > -.15); cache = {}   # the live state uses closes WITHOUT dividends
def uni(i):
    if i not in cache:
        w = C[i - 252:i + 1]; dv = DV[i - 62:i + 1].mean(0); dv[[iS, iX]] = np.nan
        dv = np.where(np.isnan(w).any(0) | np.isnan(dv) | np.isnan(O[i + 1]), -1, dv); U = np.argsort(-dv)[:600]; w = w[:, U]; L = np.diff(np.log(w), axis=0); k = np.abs(L).max(0) < 1.4; U, w, L = U[k], w[:, k], L[:, k]
        cache[i] = dict(U=U, mom=w[-22] / w[0] - 1, hi=w[-1] / w[1:].max(0), s50=w[-1] / w[-50:].mean(0), vol=np.abs(L[-14:]).mean(0))
    return cache[i]
def picks(kind, i, N, rng):
    u = uni(i)
    if kind == 'mom': return u['U'][np.argsort(-u['mom'])[:N]]
    if kind == 'brk': e = np.where((u['hi'] >= .95) & (u['s50'] > 1))[0]; return u['U'][e[np.argsort(-u['vol'][e])[:N]]]
    return rng.choice(u['U'], N, False)
def carry(q):
    """Prices relative to the purchase. A share that stops trading keeps its last price: before, it silently returned to its purchase price, so a failure cost nothing."""
    q = np.array(q, float); q[0] = np.where(np.isnan(q[0]), 1, q[0])
    for t in range(1, len(q)): q[t] = np.where(np.isnan(q[t]), q[t - 1], q[t])
    return q
def sim(kind, N, h, off, when='always', frac=1., seed=0, lag=0, ban=()):
    """when=danger: hold XLK; at a DANGER close (+lag sessions) move `frac` of the book into picks for h sessions, then back to XLK.
    Dollar book marked at every close. XLK is taxed when sold (average cost), like everything else."""
    rng = np.random.default_rng(seed); i0 = i = 260 + off; eq = np.full(n, np.nan); c = .0005; gy = 0.; log = []
    X = (1 - c) / O[i + 1, iX]; Xc = 1.; cash = 0.                     # X = XLK units, Xc = their cost
    while i < n - 2:
        on = when == 'always' or (DANGER[i - lag] if lag else DANGER[i])
        if not on: eq[i + 1] = X * C[i + 1, iX] + cash; i += 1; continue
        e = min(i + h, n - 2); P = [p for p in picks(kind, i, N + len(ban), rng) if p not in ban][:N]; o = O[i + 1, iX]; f = frac * len(P) / N
        V = X * o + cash; buy = f * V; s_ = min(1, max(0, buy - cash) / (X * o)) if X else 0
        gy += s_ * (X * o * (1 - c) - Xc); cash += s_ * X * o * (1 - c) - buy; X *= 1 - s_; Xc *= 1 - s_
        if len(P):
            q = C[i + 1:e + 1, P] / O[i + 1, P]; q = carry(q); eq[i + 1:e + 1] = X * C[i + 1:e + 1, iX] + cash + buy * (1 - c) * q.mean(1)
            x = O[e + 1, P] / O[i + 1, P]; x = np.where(np.isnan(x), q[-1], x); got = buy * (1 - c) ** 2 * x.mean(); gy += got - buy; cash += got
            log.append((D[i + 1], D[e + 1], x.mean() - 1, O[e + 1, iX] / O[i + 1, iX] - 1, e - i >= h))
        else: eq[i + 1:e + 1] = X * C[i + 1:e + 1, iX] + cash
        t = .25 * max(gy, 0) if yr[e + 1] != yr[i + 1] or e == n - 2 else 0.   # settle when the year turns
        cash -= t; gy = 0. if t else gy
        if when == 'danger' or f < 1: X += cash * (1 - c) / O[e + 1, iX]; Xc += cash; cash = 0.
        i = e
    k = ~np.isnan(eq); x = eq[k]; V = X * O[n - 1, iX] + cash; d = n - 1 - i0
    return (V ** (252 / d) - 1) * 100, (x / np.maximum.accumulate(x) - 1).min() * 100, V, eq, log
def stat(r): return f'CAGR med {np.median([a[0] for a in r]):5.1f}% [{min(a[0] for a in r):.1f}..{max(a[0] for a in r):.1f}] MDD med {np.median([a[1] for a in r]):.0f}% worst {min(a[1] for a in r):.0f}%'
offs = range(0, 90, 10)
b = lambda p: (p[-1] / p[261]) ** (252 / (n - 261)) * 100 - 100; md = lambda p: ((p[260:] / np.maximum.accumulate(p[260:])) - 1).min() * 100
print(f'{D[261]}..{D[-1]}  XLK {b(xlk):.1f}% MDD {md(xlk):.0f}% | SPY {b(spy):.1f}% MDD {md(spy):.0f}% (held, untaxed)'); tx = lambda p: ((1 + .75 * (p[-1] / p[261] - 1)) ** (252 / (n - 261)) - 1) * 100; print(f'sold and taxed once at the end: XLK {tx(xlk):.1f}% SPY {tx(spy):.1f}%  <- same basis as the books')
m = np.searchsorted(D, np.datetime64('2022-01-01')); z = n - 3
def line(nm, kind, N, h, when='always', fr=1., rnd=True, **k):
    r = [sim(kind, N, h, o, when, fr, **k) for o in offs]; half = lambda a, z: np.median([(x[3][z] / x[3][a]) ** (252 / (z - a)) * 100 - 100 for x in r]); o = f'{nm:34} {stat(r)} | 16-21 {half(355, m):.0f}% 22-26 {half(m, z):.0f}%'
    if rnd:
        rd = [sim('rnd', N, h, offs[s % 9], when, fr, s) for s in range(40)]; o += f' | random: {stat(rd)}, beaten {np.mean([np.median([a[0] for a in r]) > x[0] for x in rd])*100:.0f}%'
    print(o, flush=True); return r
g = lambda p, a, z: (p[z] / p[a]) ** (252 / (z - a)) * 100 - 100
print(f'XLK 16-21 {g(xlk,355,m):.0f}% 22-26 {g(xlk,m,z):.0f}%\n'); J = 'danger'
line('MOM10 h126 always', 'mom', 10, 126); line('MOM5 h90 always', 'mom', 5, 90); line('BRK10 h90 always', 'brk', 10, 90)
r = line('SWITCH100 MOM10 h90 (the live rule)', 'mom', 10, 90, J, 1.)
print('\nSWITCH100 cohorts (offset 0): start, end, basket, XLK'); [print('  ', a, b, f'{x*100:+.0f}% {y*100:+.0f}% {"" if full else "(open, cut at last bar)"}') for a, b, x, y, full in r[0][4]]
print('\nsensitivity of SWITCH100')
for h in (42, 63, 75, 105, 126, 168): line(f'  h{h}', 'mom', 10, h, J, 1., False)
for N in (5, 20, 30): line(f'  N{N}', 'mom', N, 90, J, 1., False)
for l in (1, 5, 10, 21): line(f'  enter {l} sessions later', 'mom', 10, 90, J, 1., False, lag=l)
cnt = {}
for a, b, *_ in r[0][4]:
    i = np.searchsorted(D, a) - 1; P = picks('mom', i, 10, None); e = min(i + 91, n - 1)
    for p in P: cnt[p] = cnt.get(p, 0) + ((O[e, p] if O[e, p] == O[e, p] else carry(C[i + 1:e + 1, p:p + 1])[-1, 0]) / O[i + 1, p] - 1)
top = sorted(cnt, key=lambda p: -cnt[p])[:10]; line('  ban its 10 best names', 'mom', 10, 90, J, 1., False, ban=tuple(top)); print('   banned', [T[p] for p in top])
line('  BRK10 instead of MOM', 'brk', 10, 90, J, 1., False)

full = [(x, y) for *_, x, y, f in r[0][4] if f]; e = np.array([np.log1p(x) - np.log1p(y) for x, y in full]); print(f'live rule, closed cohorts: {len(full)}, beat XLK in {(e > 0).sum()}, t of log excess {e.mean() / e.std(ddof=1) * len(e) ** .5:.2f}, without the best one {np.delete(e, e.argmax()).mean() / np.delete(e, e.argmax()).std(ddof=1) * (len(e) - 1) ** .5:.2f}')
