"""Chance of profit and chance of beating XLK for one stock and for one basket, by hold. Usage: odds_sample.py hist.npz OUT.npz  (builds the sample, ~1 minute)
Every 5th session 2017-2026, the 600 most traded US stocks of that day: buy next open, sell h sessions later. Net of 0.12%. SURVIVORS ONLY.
Features are known at the signal close: vol = sd of 60 daily log returns, mom = 12-1 return, hi = close / 52-week high, r5 = 5-day return, danger = SPY 7-15% below its 252-day high."""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
Z = np.load(sys.argv[1]); D, O, C, DV = (Z[k] for k in ('dates', 'O', 'C', 'DV')); T = list(Z['tickers']); iS, iX = T.index('SPY'), T.index('XLK'); iQ = [T.index(t) for t in ('QQQ', 'VOO', 'IWM') if t in T]; n = len(D); spy = Z['SPYRAW']
O = np.where((O > 0) & (np.abs(np.log(O / C)) < .5), O, np.nan); HZ = (1, 5, 21, 90); K = []; rng = np.random.default_rng(7)
for i in range(260, n - 2, 5):
    w = C[i - 252:i + 1]; dv = DV[i - 62:i + 1].mean(0); dv[[iS, iX] + iQ] = np.nan; dv = np.where(np.isnan(w).any(0) | np.isnan(dv) | np.isnan(O[i + 1]), -1, dv); U = np.argpartition(-dv, 600)[:600]; w = w[:, U]; L = np.diff(np.log(w), axis=0); k = np.abs(L).max(0) < 1.4; U, w, L = U[k], w[:, k], L[:, k]; c = w[-1]
    v60 = L[-60:].std(0); v20 = L[-20:].std(0); mom = w[-22] / w[0] - 1; hi = c / w[1:].max(0); r5 = c / w[-6] - 1; s50 = c / w[-50:].mean(0) - 1; up = L[-1]; vr = DV[i, U] / DV[i - 20:i, U].mean(0); dd = spy[i] / spy[i - 251:i + 1].max() - 1; ok = v20 < .11
    def top(x, m=10): x = np.where(ok & ~np.isnan(x), x, -99.); q = np.argsort(-x)[:m]; r = np.zeros(len(U), 'i2'); q = q[x[q] > -9]; r[q] = np.arange(1, len(q) + 1); return r
    R = np.stack([top(mom), top(np.where((hi >= .95) & (s50 > 0), v20, -99)), top(rng.random(len(U))), top(-r5), top(mom / L.std(0)), top(np.where(up < -.02, vr, -99))], 1)
    F = []
    for h in HZ:
        if i + 1 + h < n: f = O[i + 1 + h, U] / O[i + 1, U] - 1; last = np.array([np.nan]); F += [f, np.full(len(U), O[i + 1 + h, iX] / O[i + 1, iX] - 1), np.full(len(U), O[i + 1 + h, iS] / O[i + 1, iS] - 1)]
        else: F += [np.full(len(U), np.nan)] * 3
    K.append(np.column_stack([np.full(len(U), i), U, v60, mom, hi, r5, np.full(len(U), dd), R, *F]))
A = np.concatenate(K).astype('f4'); np.savez(sys.argv[2], A=A, D=D, T=np.array(T)); print(A.shape, D[260], D[-1])
