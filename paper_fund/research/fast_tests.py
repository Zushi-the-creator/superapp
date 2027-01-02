"""Daily / weekly / monthly rules. Usage: fast_tests.py hist.npz
Top 600 by 63d dollar volume point-in-time; signal close i, buy open i+1, sell open i+1+h; 10 names; net of 0.05% per side + $2 per $10k round trip.
Every start day is used (all phases averaged), so results do not depend on the start date. t-stats: non-overlapping calendar-month blocks.
excess = basket - equal-weight universe (the expected random basket). SURVIVORS ONLY: excess over random is the honest number, levels are not."""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
def carry(q):
    """Prices relative to the purchase. A share that stops trading keeps its last price: before, it silently returned to its purchase price, so a failure cost nothing."""
    q = np.array(q, float); q[0] = np.where(np.isnan(q[0]), 1, q[0])
    for t in range(1, len(q)): q[t] = np.where(np.isnan(q[t]), q[t - 1], q[t])
    return q
Z = np.load(sys.argv[1]); D, O, C, DV = (Z[k] for k in ('dates', 'O', 'C', 'DV')); T = list(Z['tickers']); iS, iX = T.index('SPY'), T.index('XLK'); n = len(D)
O = np.where((O > 0) & (np.abs(np.log(O / C)) < .5), O, np.nan); mth = D.astype('M8[M]').astype(int); yr = D.astype('M8[Y]').astype(int) + 1970; spy = Z['SPYRAW']; COST = .001 + .0002; N = 10; HZ = (1, 5, 21)
PK = {}; res = {}; base = {h: [] for h in HZ}
for i in range(260, n - 2):
    w = C[i - 252:i + 1]; dv = DV[i - 62:i + 1].mean(0); dv[[iS, iX]] = np.nan; dv = np.where(np.isnan(w).any(0) | np.isnan(dv) | np.isnan(O[i]) | np.isnan(O[i + 1]), -1, dv); U = np.argpartition(-dv, 600)[:600]; w = w[:, U]
    L = np.diff(np.log(w), axis=0); k = np.abs(L).max(0) < 1.4; U, w, L = U[k], w[:, k], L[:, k]; c = w[-1]; v20 = L[-21:-1].std(0); r = lambda a, b=0: w[-1 - b] / w[-1 - a] - 1
    vr = DV[i, U] / DV[i - 20:i, U].mean(0); up = L[-1]; s200 = w[-200:].mean(0)
    s = dict(rev1=-r(1), rev5=-r(5), rev21=-r(21), rev5_in_uptrend=np.where(c > s200, -r(5), -9), rev5_volscaled=-r(5) / v20, mom5=r(5), mom21=r(21), mom126=r(126, 21), mom252=r(252, 21), high52=c / w[1:].max(0), lowvol=-v20, highvol=v20,
             gapup_day=O[i, U] / w[-2] - 1, volspike_up=np.where(up > .02, vr, -9), volspike_down=np.where(up < -.02, vr, -9), mom252_over_vol=r(252, 21) / L.std(0))
    for h in HZ:
        if i + 1 + h >= n: continue
        f = O[i + 1 + h, U] / O[i + 1, U] - 1; z = np.isnan(f) & ~np.isnan(O[i + 1, U])
        if z.any(): f[z] = carry(C[i + 1:i + 1 + h, U[z]] / O[i + 1, U[z]])[-1] - 1
        b = np.nanmean(f); base[h].append((i, O[i + 1 + h, iX] / O[i + 1, iX] - 1, O[i + 1 + h, iS] / O[i + 1, iS] - 1, b))
        for nm, x in s.items(): res.setdefault((nm, h), []).append((i, np.nanmean(f[q]) - COST if len(q := (p := np.argpartition(-x, N)[:N])[x[p] > -9]) else 0.)); PK[nm, h, i] = U[p[x[p] > -9]]
def t_(x, m, h):
    b = m // (1 if h < 21 else 2); u = np.unique(b); y = np.array([x[b == z].mean() for z in u]); return y.mean() / y.std(ddof=1) * np.sqrt(len(y))
print(D[261], D[-1], '| tests:', len(res), '-> Bonferroni |t| about 3.2'); hi = np.array([spy[i] / spy[max(0, i - 251):i + 1].max() - 1 for i in range(n)]); dang = (hi <= -.07) & (hi > -.15)
for h in HZ:
    B = np.array(base[h]); ix = B[:, 0].astype(int); A = 252 / h; print(f'\nhold {h}: XLK {B[:,1].mean()*1e4:.0f}bp SPY {B[:,2].mean()*1e4:.0f}bp universe {B[:,3].mean()*1e4:.0f}bp per trade. bp per trade, net')
    rows = []
    for (nm, hh), v in res.items():
        if hh != h: continue
        x = np.array(v)[:, 1]; e = x - (B[:, 3] - COST); q = x - B[:, 1]; a = yr[ix] < 2022; d = dang[ix]
        rows.append((t_(e, mth[ix], h), f'{nm:17} net {x.mean()*1e4:+6.0f} win {(x>0).mean()*100:.0f}% | vs random {e.mean()*1e4:+6.0f} t={t_(e,mth[ix],h):+.1f} (16-21 {e[a].mean()*1e4:+.0f}, 22-26 {e[~a].mean()*1e4:+.0f}) | vs XLK {q.mean()*1e4:+6.0f} t={t_(q,mth[ix],h):+.1f} (16-21 {q[a].mean()*1e4:+.0f}, 22-26 {q[~a].mean()*1e4:+.0f}) | DANGER vs XLK {q[d].mean()*1e4:+.0f}'))
    print('\n'.join(z for _, z in sorted(rows, reverse=True)))
ov = O[261:, [iS, iX]] / C[260:-1, [iS, iX]] - 1; iday = C[261:, [iS, iX]] / O[261:, [iS, iX]] - 1
print('\novernight (close->open) bp/day SPY, XLK', (ov.mean(0) * 1e4).round(1), 'intraday', (iday.mean(0) * 1e4).round(1), '| round-trip cost 10bp')
print('\nchosen books: each start phase compounded, tax 25% of each winning year; years of live data needed for t=2 if the historical edge is real')
for nm, h in (('rev5', 1), ('rev5', 5), ('volspike_down', 5), ('mom252_over_vol', 5), ('mom252_over_vol', 21), ('mom252', 21)):
    v = np.array(res[(nm, h)]); B = np.array(base[h]); ST, SN = [], []; out = []; rd = []; xl = []
    for p in range(h):
        x, y, j = v[p::h, 1], B[p::h], yr[v[p::h, 0].astype(int)]; eq = []; V = 1.; V0 = 1.
        for k, i in enumerate(v[p::h, 0].astype(int)):
            if k and j[k] != j[k - 1]: V -= .25 * max(0, V - V0); V0 = max(V, V0); eq.append([V])   # a losing year is carried forward
            q = C[i + 1:i + 1 + h, PK[nm, h, i]] / O[i + 1, PK[nm, h, i]]; eq.append(V * (carry(q).mean(1) if q.shape[1] else np.ones(h))); V *= 1 + x[k]; eq.append([V])   # marked at every close
        V -= .25 * max(0, V - V0); eq = np.concatenate(eq); hit = np.flatnonzero(eq / np.maximum.accumulate(eq) <= .5); ST.append((eq[hit[0]] if len(hit) else V) ** (252 / h / len(x)) * 100 - 100); SN.append(len(hit) > 0); out.append((V ** (252 / h / len(x)) * 100 - 100, (eq / np.maximum.accumulate(eq) - 1).min() * 100)); rd.append(x - (y[:, 3] - COST)); xl.append(x - y[:, 1])
    ir = lambda q: np.median([a.mean() / a.std() for a in q]) * np.sqrt(252 / h); a = np.median(out, 0); lo, hi_ = min(o[0] for o in out), max(o[0] for o in out)
    print(f'{nm:16} h{h:<2} after-tax CAGR {a[0]:+.1f}% [start day {lo:.1f}..{hi_:.1f}] MDD {a[1]:.0f}% | with the live 50% stop, then cash: {np.median(ST):+.1f}%, stopped in {np.mean(SN)*100:.0f}% of start days | vs random: info ratio {ir(rd):.2f}, {4/max(ir(rd),.01)**2:.0f} years | vs XLK {ir(xl):+.2f} | sd per trade-basket vs random {np.std(np.concatenate(rd))*1e4:.0f}bp | chance of looking better than random after 60 sessions {100*np.mean([q[i:i+60//h].mean()>0 for q in rd for i in range(0,len(q)-60//h,max(1,20//h))]):.0f}%')
