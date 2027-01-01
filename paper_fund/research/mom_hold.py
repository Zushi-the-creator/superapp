"""E001: rule-B ranking held 21/63/90/126 sessions, vs random picks, vs random HIGH-VOLATILITY picks, vs XLK/SPY. Usage: mom_hold.py hist.npz
Point-in-time top 600 by 63d dollar volume; signal close i, buy open i+1, sell open i+1+h, 0.05% per side. SURVIVORS ONLY: absolute numbers are inflated.
No price / ATR / news / earnings filter."""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
Z = np.load(sys.argv[1]); D, T, O, C, DV = (Z[k] for k in ('dates', 'tickers', 'O', 'C', 'DV')); T = list(T); iS, iX = T.index('SPY'), T.index('XLK')
n = len(D); rng = np.random.default_rng(7); cost = .001
O = np.where((O > 0) & (np.abs(np.log(O / C)) < .5), O, np.nan)
spy = C[:, iS]; raw = Z['SPYRAW']; H = [21, 63, 90, 126]; rows = []
for i in range(260, n - 23, 5):
    w = C[i - 252:i + 1]; dv = DV[i - 62:i + 1].mean(0); dv[[iS, iX]] = np.nan
    bad = np.isnan(w).any(0) | np.isnan(dv); dv = np.where(bad, -1, dv); U = np.argsort(-dv)[:600]
    lr = np.diff(np.log(w[-64:, U]), axis=0); vol = lr.std(0); mom = C[i - 21, U] / C[i - 252, U] - 1
    jump = np.abs(np.diff(np.log(w[:, U]), axis=0)).max(0) < 1.4   # drop obvious data errors only (x4 in a day)
    U, mom, vol = U[jump], mom[jump], vol[jump]
    top = U[np.argsort(-mom)[:5]]; hv = U[np.argsort(-vol)[:120]]; dd = raw[i] / np.nanmax(raw[i - 251:i + 1]) - 1
    for h in H:
        if i + 1 + h >= n: continue
        f = O[i + 1 + h] / O[i + 1] - 1 - cost; b = lambda x: np.nanmean(f[x])
        rows.append((i, h, dd, b(top), np.nanmean(f[U]), b(hv), f[iX] + cost, f[iS] + cost, np.mean([b(rng.choice(U, 5, False)) < b(top) for _ in range(60)]), np.nanmean(f[top] > f[iS] + cost), np.nanmean(f[top] > 0)))
R = np.array(rows); yr = D.astype('M8[Y]').astype(int) + 1970
def ci(x, q):   # quarter-block bootstrap
    k = [x[q == z] for z in np.unique(q)]; s = np.array([a.sum() for a in k]); c = np.array([len(a) for a in k]); J = rng.integers(0, len(k), (3000, len(k)))
    m = s[J].sum(1) / c[J].sum(1); return np.percentile(m, [5, 95]) * 100
print('data', D[0], D[-1], 'stocks', len(T)); print('per-21-session excess (pp): basket excess * 21/h, 90% CI by quarter blocks; pct = share of random baskets beaten')
for lab, sel in (('ALL', lambda i, d: True), ('DANGER', lambda i, d: -.15 < d <= -.07), ('DANGER ex-2020', lambda i, d: -.15 < d <= -.07 and yr[i] != 2020), ('NOT DANGER', lambda i, d: d > -.07), ('ALL 2016-21', lambda i, d: yr[i] < 2022), ('ALL 2022+', lambda i, d: yr[i] >= 2022)):
    print('\n' + lab)
    for h in H:
        g = R[(R[:, 1] == h) & np.array([sel(int(a), b) for a, b in R[:, [0, 2]]])]; q = (D[g[:, 0].astype(int)].astype('M8[M]').astype(int)) // 3
        o = f'h{h:<3} n{len(g):4} q{len(np.unique(q)):3} top5 mean {g[:,3].mean()*100:+6.1f}% med {np.median(g[:,3])*100:+5.1f}% p10 {np.percentile(g[:,3],10)*100:+.0f}%'
        for nm, c in (('rand', 4), ('hiVol', 5), ('XLK', 6), ('SPY', 7)):
            x = (g[:, 3] - g[:, c]) * 21 / h; l, u = ci(x, q); o += f' | -{nm} {x.mean()*100:+.1f} [{l:+.1f},{u:+.1f}]'
        print(o + f' | pct {g[:,8].mean()*100:.0f} stock>SPY {g[:,9].mean()*100:.0f}% up {g[:,10].mean()*100:.0f}%')
g = R[(R[:, 1] == 90) & (R[:, 2] <= -.07) & (R[:, 2] > -.15)]; print('\nDANGER h90 basket beats XLK', (g[:,3] > g[:,6]).mean().round(2), 'SPY', (g[:,3] > g[:,7]).mean().round(2), 'ex-2020', [(x[:,3] > x[:,c]).mean().round(2) for x in [g[yr[g[:,0].astype(int)] != 2020]] for c in (6,7)])
