"""The 50% stop on the long books (switch, breakout, momentum). Usage: stop_long.py hist.npz   (~1 minute)
Live rule: a book that closes 50% below its peak is stopped and replaced; here it stays in cash at 0% afterwards. Same engine, costs and tax as books_bt.py, more start days. Survivors only, so levels are inflated."""
import sys, io, contextlib, numpy as np
src = open(__file__.replace('stop_long', 'books_bt')).read().split('def stat(r)')[0]; exec(src)
def stopped(r):
    eq = r[3]; k = np.where(~np.isnan(eq))[0]; x = eq[k]; d = x / np.maximum.accumulate(x) - 1; h = np.where(d <= -.5)[0]; yrs = (n - 1 - k[0]) / 252
    if not len(h): return r[0], r[1], None, 0
    V = x[h[0]]; return ((V * (1 - c0)) ** (1 / yrs) - 1) * 100, d[:h[0] + 1].min() * 100, D[k[h[0]]], 1
c0 = .0005
for nm, kind, N, h, when in (('switch', 'mom', 10, 90, 'danger'), ('breakout', 'brk', 10, 90, 'always'), ('momentum 5 (part of mix)', 'mom', 5, 90, 'always')):
    R = [sim(kind, N, h, o, when) for o in range(0, 90, 5)]; S = [stopped(r) for r in R]; w = [str(s[2])[:7] for s in S if s[3]]
    print(f"{nm:25} starts {len(R)} | no stop: {np.median([r[0] for r in R]):.1f}% a year, worst fall {min(r[1] for r in R):.0f}% | with stop: {np.median([s[0] for s in S]):.1f}% [{min(s[0] for s in S):.1f}..{max(s[0] for s in S):.1f}], stopped in {sum(s[3] for s in S)} of {len(S)} {sorted(set(w))}", flush=True)
