"""PRE-REGISTERED: 4 variants x 3 books = 12 tests. PRIMARY = drop1. Books: ruleB mom252 h90 N10; mom/vol h5 N10; mom/vol h21 N10.
Variants: drop1, drop3, drop5 (best k days removed from the 12-1 return, and from the std in mom/vol); cap33 (names whose largest up day in the 12-1 window is over 1/3 of its log return are excluded).
Measure: variant - base, same start day, bp per trade net; t on calendar blocks (1m h5, 2m h21, 6m h90). Selection entries whose exit is before 2022; validation entries 2022+."""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
Z = np.load(sys.argv[1]); D, O, C, DV = (Z[k] for k in ('dates', 'O', 'C', 'DV')); T = list(Z['tickers']); iS, iX = T.index('SPY'), T.index('XLK'); n = len(D)
O = np.where((O > 0) & (np.abs(np.log(O / C)) < .5), O, np.nan); mth = D.astype('M8[M]').astype(int); yr = D.astype('M8[Y]').astype(int) + 1970; N = 10; COST = .0012
BK = (('ruleB', 90, 6), ('mv', 5, 1), ('mv', 21, 2)); V = ('base', 'drop1', 'drop3', 'drop5', 'cap33'); P = {}; J = {}; m22 = np.searchsorted(D, np.datetime64('2022-01-01')); i0 = np.searchsorted(D, np.datetime64('2016-01-15')); B = {}
def rank(i, live=False):
    w = C[i - 252:i + 1]; dv = DV[i - 62:i + 1].mean(0); dv[[iS, iX]] = np.nan; bad = np.isnan(w).any(0) | np.isnan(dv)
    if not live: bad |= np.isnan(O[i + 1])
    dv = np.where(bad, -1, dv); U = np.argpartition(-dv, 600)[:600]; L = np.diff(np.log(w[:, U].astype(float)), axis=0); k = np.abs(L).max(0) < 1.4; U, L = U[k], L[:, k]
    F = L[:231]; tot = F.sum(0); so = np.sort(F, 0)[::-1]; s1, s2 = L.sum(0), (L ** 2).sum(0); out = {}
    for v in V:
        k = {'drop1': 1, 'drop3': 3, 'drop5': 5}.get(v, 0); x = so[:k]; m = np.expm1(tot - x.sum(0)); q = 252 - k; sd = np.sqrt((s2 - (x ** 2).sum(0)) / q - ((s1 - x.sum(0)) / q) ** 2); ok = (so[0] <= tot / 3) | (v != 'cap33')
        out['ruleB', v] = np.where(ok, m, -9); out['mv', v] = np.where(ok, m / sd, -9)
    return U, out, so[0]
for i in range(max(i0, 260), n - 2):
    U, out, mx = rank(i)
    for (r, v), s in out.items(): q = np.argpartition(-s, N)[:N]; P[r, v, i] = U[q]; J[r, v, i] = mx[q] > np.log(1.5)
    for h in (5, 21, 90):
        if i + 1 + h < n: B[h, i] = np.nanmean(O[i + 1 + h, U] / O[i + 1, U]) - 1
I = np.arange(max(i0, 260), n - 2)
def t_(x, m, b):
    k = ~np.isnan(x); x, g = x[k], m[k] // b; y = np.array([x[g == z].mean() for z in np.unique(g)]); return y.mean() / y.std(ddof=1) * len(y) ** .5
def cagr(r, v, h, a, z):   # median over start phases: 25% tax yearly with loss carry, 50% stop -> cash
    o, s, dd = [], 0, []
    for p in range(h):
        W = V0 = pk = 1.; hit = False; mdd = 0; ii = range(a + p, z - h - 1, h)
        for i in ii:
            k = P[r, v, i]; q = C[i + 1:i + 1 + h, k] / O[i + 1, k]; q = W * np.nanmean(np.where(np.isnan(q), 1, q), 1); c = np.maximum.accumulate(np.append(pk, q))[1:]; d = q / c - 1; mdd = min(mdd, d.min()); pk = c[-1]
            if (d <= -.5).any(): W = q[np.argmax(d <= -.5)]; hit = True; break
            f = O[i + 1 + h, k] / O[i + 1, k]; W *= np.nanmean(f) - COST
            if yr[i + 1 + h] != yr[i + 1]: W -= .25 * max(0, W - V0); V0 = max(W, V0)
        W -= .25 * max(0, W - V0); o.append(W ** (252 / (h * len(ii))) * 100 - 100); s += hit; dd.append(mdd * 100)
    return np.median(o), np.median(dd), s / h * 100
for r, h, b in BK:
    print(f'\n{r} h{h}'); fw = {v: np.array([np.nanmean(O[i + 1 + h, P[r, v, i]] / O[i + 1, P[r, v, i]]) - 1 - COST if i + 1 + h < n else np.nan for i in I]) for v in V}; sel, val = (I + 1 + h < m22), I >= m22; R = []
    for v in V:
        d = fw[v] - fw['base']; g = [d[s] for s in (sel, val)]; e = fw[v] - np.array([B.get((h, i), np.nan) for i in I]) + COST; xl = np.array([O[i + 1 + h, iX] / O[i + 1, iX] - 1 if i + 1 + h < n else np.nan for i in I]); R.append([np.nanmean(fw[v][s]) for s in (sel, val)])
        c1, c2 = cagr(r, v, h, I[0], m22), cagr(r, v, h, m22, n - 1); same = np.mean([len(set(P[r, v, i]) & set(P[r, 'base', i])) for i in I])
        print(f'{v:6} vs base bp/trade sel {np.nanmean(g[0])*1e4:+6.0f} t {t_(g[0], mth[I][sel], b):+.1f} | val {np.nanmean(g[1])*1e4:+6.0f} t {t_(g[1], mth[I][val], b):+.1f} | all {np.nanmean(d)*1e4:+6.0f} t {t_(d, mth[I], b):+.1f} || vs XLK sel {np.nanmean((fw[v]-xl)[sel])*1e4:+.0f} val {np.nanmean((fw[v]-xl)[val])*1e4:+.0f} || CAGR/MDD/stopped sel {c1[0]:.1f}/{c1[1]:.0f}/{c1[2]:.0f}% val {c2[0]:.1f}/{c2[1]:.0f}/{c2[2]:.0f}% | names shared {same:.1f}', flush=True)
    R = np.array(R); rk = lambda x: np.argsort(np.argsort(x)); print('rank corr sel/val over 5 settings', round(np.corrcoef(rk(R[:, 0]), rk(R[:, 1]))[0, 1], 2))
    for lab, s in (('all', sel | val), ('sel', sel), ('val', val)):
        cnt = [J[r, 'base', i].sum() for i in I[s]]; nm = {T[p] for i in I[s] for p in P[r, 'base', i][J[r, 'base', i]]}; d = []; dm = []; a = []; z = []
        for i in I[s]:
            j = J[r, 'base', i]
            if i + 1 + h >= n or not j.any() or j.all(): continue
            f = O[i + 1 + h, P[r, 'base', i]] / O[i + 1, P[r, 'base', i]] - 1; d.append(np.nanmean(f[j]) - np.nanmean(f[~j])); dm.append(mth[i]); a += list(f[j]); z += list(f[~j])
        print(f'  JUMP>50% {lab}: {np.mean(cnt)*10:.1f}% of picks, >=1 on {np.mean(np.array(cnt)>0)*100:.0f}% of days, {len(nm)} names | jump picks mean {np.nanmean(a)*1e4:+.0f}bp median {np.nanmedian(a)*1e4:+.0f}, others {np.nanmean(z)*1e4:+.0f} median {np.nanmedian(z)*1e4:+.0f}; same-day diff {np.nanmean(d)*1e4:+.0f}bp t {t_(np.array(d), np.array(dm), b):+.1f}, months {len(set(dm))}')
U, out, mx = rank(n - 1, True); q = [T[u] for u in U]; print('\nlast close', D[-1])
for (r, v), s in out.items(): o = np.argsort(-s); print(r, v, [q[k] for k in o[:10]], 'MRNA rank', 1 + [q[k] for k in o].index('MRNA') if 'MRNA' in q and s[q.index('MRNA')] > -9 else 'MRNA out')
print('=====DANGER'); raw = Z['SPYRAW']; dd = np.array([raw[i] / raw[i - 251:i + 1].max() - 1 for i in I]); g = (dd <= -.07) & (dd > -.15); h = 90
f = lambda v, l=0: np.array([np.nanmean(O[i + 1 + l + h, P['ruleB', v, i]] / O[i + 1 + l, P['ruleB', v, i]]) - 1 - COST if i + 1 + l + h < n else np.nan for i in I])
for v in V[1:]:
    d = f(v) - f('base'); print(v, [(f'{np.nanmean(d[g & s])*1e4:+.0f}bp t {t_(d[g & s], mth[I][g & s], 6):+.1f} blocks {len(set(mth[I][g & s & ~np.isnan(d)]//6))}') for s in (I + 91 < m22, I >= m22, I > 0)])
m = {}
for i in I:
    for p in P['ruleB', 'base', i][J['ruleB', 'base', i]]: m[T[p]] = m.get(T[p], 0) + 1
print(sorted(m.items(), key=lambda x: -x[1])[:25])
k = T.index('MRNA'); L = np.diff(np.log(C[-253:, k])); j = L.argmax(); print(D[-252:][j], np.expm1(L[j]), 'mom', C[-22, k] / C[-253, k] - 1)
