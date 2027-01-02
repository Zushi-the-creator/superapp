"""Round 2: strategies on Kenneth French portfolios (CRSP, delisted companies INCLUDED). Usage: century.py DIR_WITH_CSVS
Select on 1963-07..1994-12, validate on 1995-01..latest. Value-weighted daily returns, close to close, signal acts two closes later.
Cost: 0.05% a side x assumed yearly turnover. Tax 25%: every year on the gain for strategies that turn over, once at the end for held portfolios.
Portfolios hold 50-500 names, so this tests the RULE, not our 10-name baskets. Grid fixed before the run."""
import sys, re, glob, numpy as np, warnings; warnings.filterwarnings('ignore'); Dr = sys.argv[1]
def load(name, block=0):
    f = [x for x in glob.glob(f"{Dr}/*") if x.split("/")[-1].lower() == name.lower() + ".csv"][0]; rows, hdr, out, prev = [], None, [], ''
    for l in open(f, encoding='latin1'):
        p = [x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{8}', p[0]) and len(p) > 1:
            if not rows: hdr = prev
            rows.append([int(p[0])] + [float(x) for x in p[1:] if x != ''])
        elif rows: out.append((hdr, rows)); rows = []
        if l.strip(): prev = [x for x in p if x]
    if rows: out.append((hdr, rows))
    h, r = out[block]; a = np.array(r); d = a[:, 0].astype(int); x = a[:, 1:] / 100; x[x < -.99] = np.nan; return d, h, x
fd, _, F = load('F-F_Research_Data_Factors_daily'); md, mh, M10 = load('10_Portfolios_Prior_12_2_Daily'); sd, sh, MM = load('25_Portfolios_ME_Prior_12_2_Daily'); od, oh, OP = load('25_Portfolios_ME_OP_5x5_daily'); i12d, i12h, I12 = load('12_Industry_Portfolios_Daily'); i49d, i49h, I49 = load('49_Industry_Portfolios_Daily')
days = [d for d in fd if d >= 19630701 and d in set(od)]; al = lambda d, x: x[np.searchsorted(d, days)]
mk = al(fd, F[:, 0] + F[:, 3]); rf = al(fd, F[:, 3]); M10, MM, OP, I12, I49 = al(md, M10), al(sd, MM), al(od, OP), al(i12d, I12), al(i49d, I49); D = np.array(days); n = len(D); yr = D // 10000
tech = I12[:, [h.startswith('BusEq') for h in i12h].index(True)]; bigmom, bigop = MM[:, 24], OP[:, 24]; mom = M10[:, 9]
W = np.cumprod(1 + mk); hi = np.array([W[max(0, i - 251):i + 1].max() for i in range(n)]); dd = W / hi - 1
def indmom(X, k, h, skip=21, look=252):
    w = np.cumprod(1 + np.nan_to_num(X), 0); r = np.full(n, np.nan); cur = None; to = 0
    for i in range(look, n - 2):
        if (i - look) % h == 0:
            s = w[i - skip] / w[i - look] - 1; s[np.isnan(X[i - look:i + 1]).any(0)] = -9; new = np.argsort(-s)[:k]; to += 1 - len(set(new) & set([] if cur is None else cur)) / k; cur = new; v = np.ones(k)
        g = 1 + X[i + 2, cur]; r[i + 2] = (v * g).sum() / v.sum() - 1; v = v * g
    return r, 2 * to / ((n - look) / 252)
def switch(base, alt, lo, hi_, h):
    r = base.copy(); i = 252; sw = 0
    while i < n - 2:
        if -hi_ < dd[i] <= -lo: e = min(i + 2 + h, n); r[i + 2:e] = alt[i + 2:e]; i = e - 2; sw += 1
        else: i += 1
    return r, 4 * sw / (n / 252)
def net(r, to, a, z, held=False):
    x = r[a:z] - to * .0005 / 252; y = yr[a:z]; v = 1.; b = 1.; cf = 0.
    for q in np.unique(y):
        v *= np.prod(1 + x[y == q]); g = v - b - cf
        if not held: t = .25 * max(g, 0); cf = max(-g, 0); v -= t; b = v
    if held: v -= .25 * max(v - 1, 0)
    ex = x - rf[a:z]; c = np.cumprod(1 + x); return v ** (252 / len(x)) * 100 - 100, (c / np.maximum.accumulate(c) - 1).min() * 100, ex.mean() / ex.std() * 252 ** .5
def blk(r, b, a, z, L=63): e = np.log1p(r[a:z]) - np.log1p(b[a:z]); k = len(e) // L; s = e[:k * L].reshape(k, L).sum(1); return s.mean() / s.std(ddof=1) * k ** .5
S = {'market (held)': (mk, 0, 1), 'tech industry (held, like XLK)': (tech, 0, 1), 'top momentum decile': (mom, 7, 0), 'large-cap momentum (ME5 x prior5)': (bigmom, 7, 0), 'large-cap profitability (ME5 x OP5)': (bigop, .8, 0), '50/50 large momentum + profitability': ((bigmom + bigop) / 2, 4, 0), '50/50 tech + large momentum': ((tech + bigmom) / 2, 3.5, 0), '50/50 market + momentum decile': ((mk + mom) / 2, 3.5, 0)}
for k in (1, 3): r, to = indmom(I12, k, 63); S[f'industry momentum top {k} of 12, 63d'] = (r, to, 0)
for k in (3, 5, 10):
    for h in (21, 63, 126): r, to = indmom(I49, k, h); S[f'industry momentum top {k} of 49, {h}d'] = (r, to, 0)
for bn, b in (('tech', tech), ('market', mk)):
    for lo in (.05, .07, .10):
        for h in (42, 63, 90, 126): r, to = switch(b, mom, lo, .15 if lo < .1 else .20, h); S[f'switch {bn}->momentum, fall {lo*100:.0f}%, {h}d'] = (r, to, 0)
a0, m = 260, np.searchsorted(D, 19950101)
if __name__ == "__main__":
    print(f'{D[a0]}..{D[-1]}, {len(S)} strategies. columns: after-tax return %/yr, worst fall, Sharpe, t vs market, t vs tech | select period || validation period')
    R = {}
    for k, (r, to, held) in S.items():
        o = []
        for a, z in ((a0, m), (m, n)): o.append((*net(r, to, a, z, held), blk(r, mk, a, z), blk(r, tech, a, z)))
        R[k] = o; print(f'{k:44}' + ' || '.join(f'{q[0]:5.1f} {q[1]:4.0f} {q[2]:5.2f} t {q[3]:+.1f} {q[4]:+.1f}' for q in o) + f' | turnover {to:.1f}', flush=True)
    for key, i in (('return', 0), ('Sharpe', 2)): b = max((k for k in R if 'held' not in k), key=lambda k: R[k][0][i]); print(f'best on selection by {key}: {b} -> validation', [round(x, 2) for x in R[b][1]])
    print('rank correlation of selection and validation return:', round(float(np.corrcoef(np.argsort(np.argsort([R[k][0][0] for k in R])), np.argsort(np.argsort([R[k][1][0] for k in R])))[0, 1]), 2))
    print('\neras, after-tax %/yr:'); E = [19640701, 19800101, 19950101, 20030101, 20100101, 20180101, 20270101]
    for k in ('market (held)', 'tech industry (held, like XLK)', 'top momentum decile', 'large-cap momentum (ME5 x prior5)', 'large-cap profitability (ME5 x OP5)', '50/50 large momentum + profitability', '50/50 tech + large momentum', 'switch tech->momentum, fall 7%, 90d', 'industry momentum top 5 of 49, 63d'):
        r, to, held = S[k]; print(f'{k:44}' + ' '.join(f'{net(r, to, max(a0, np.searchsorted(D, a)), np.searchsorted(D, z), held)[0]:6.1f}' for a, z in zip(E, E[1:])))
