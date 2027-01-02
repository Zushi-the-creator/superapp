"""Round 2: how to build the switch book. Usage: switch_build.py hist.npz. Grid registered in PROTOCOL.md. Uses the book engine of books_bt.py; the drawdown and Sharpe are on daily marks."""
import sys, os; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'books_bt.py')).read(); exec(src[:src.index('offs = range')])
from multiprocessing import Pool
m = int(np.searchsorted(D, np.datetime64('2022-01-01'))); z = n - 3; a = 290
def one(j):
    f, N, k = j; E = []
    for t in range(k): e = sim('mom', N, 90, 0, 'danger', f, lag=5 * t)[3]; E.append(e / e[a])
    return j, np.mean(E, 0)
def S(e, lo, hi):
    x = np.diff(np.log(e[lo:hi])); w = e[lo:hi]; return (w[-1] / w[0]) ** (252 / (hi - lo)) * 100 - 100, (w / np.maximum.accumulate(w) - 1).min() * 100, x.mean() / x.std() * 252 ** .5, x.std() * 252 ** .5 * 100
if __name__ == '__main__':
    J = [(f, N, k) for f in (.25, .5, 1.) for N in (10, 20, 30) for k in (1, 4)]
    with Pool(4) as p: R = dict(p.map(one, J, chunksize=1))
    R['XLK'] = xlk; print('share, names, tranches: %/yr, worst fall, Sharpe (no cash rate), volatility | 2016-21 || 2022-26 || all; yearly taxes inside except XLK')
    Q = {k: [S(e, *w) for w in ((a, m), (m, z), (a, z))] for k, e in R.items()}
    for k, q in Q.items(): print(f'{str(k):16}', ' || '.join(f'{r:5.1f} {d:4.0f} {s:5.2f} {v:3.0f}%' for r, d, s, v in q))
    b = max(J, key=lambda k: Q[k][0][2]); print('chosen on 2016-21 by Sharpe:', b); A = np.array([[Q[k][0][2], Q[k][1][2]] for k in J]); r = A.argsort(0).argsort(0); print('rank correlation between periods', round(np.corrcoef(r.T)[0, 1], 2))
    for k in (b, (1., 10, 1)):
        x, y = np.diff(np.log(R[k][a:z])), np.diff(np.log(xlk[a:z])); L = x.std() / y.std(); lev = np.cumprod(1 + L * np.expm1(y) - (L - 1) * .035 / 252); print(k, f'against XLK at the same volatility ({L:.2f}x, 3.5% financing, untaxed): {lev[-1] ** (252 / len(y)) * 100 - 100:.1f}% a year, worst fall {(lev / np.maximum.accumulate(lev) - 1).min() * 100:.0f}%')
