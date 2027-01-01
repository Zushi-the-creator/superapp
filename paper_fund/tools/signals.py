"""The 16 price/volume rules of research/fast_tests.py, computed on live bars. Higher score = bought first."""
import numpy as np, scan
NAMES = 'rev1 rev5 rev21 rev5_in_uptrend rev5_volscaled mom5 mom21 mom126 mom252 high52 lowvol highvol gapup_day volspike_up volspike_down mom252_over_vol'.split()

def scores(F):
    """{signal: {ticker: score}} over the top 600 by 63d dollar volume with 253 sessions of history."""
    U = [t for t in sorted(F, key=lambda t: -F[t]['dv'])[:600] if len(scan.B[t]) >= 253]; out = {n: {} for n in NAMES}
    for t in U:
        a = np.array([r[1:] for r in scan.B[t][-253:]], float); raw, v = a[:, 3], a[:, 4]; c = a[:, 5]; o = a[:, 0] * c / raw; L = np.diff(np.log(c)); dv = raw * v   # dividend-adjusted, as in the backtest
        if np.abs(L).max() >= 1.4: continue
        r = lambda x, y=0: c[-1 - y] / c[-1 - x] - 1; v20 = L[-21:-1].std(); vr = dv[-1] / dv[-21:-1].mean()
        s = dict(rev1=-r(1), rev5=-r(5), rev21=-r(21), rev5_in_uptrend=-r(5) if c[-1] > c[-200:].mean() else -9, rev5_volscaled=-r(5) / v20, mom5=r(5), mom21=r(21), mom126=r(126, 21), mom252=r(252, 21), high52=c[-1] / c[1:].max(),
                 lowvol=-v20, highvol=v20, gapup_day=o[-1] / c[-2] - 1, volspike_up=vr if L[-1] > .02 else -9, volspike_down=vr if L[-1] < -.02 else -9, mom252_over_vol=r(252, 21) / L.std())
        for n in NAMES: out[n][t] = s[n]
    return out

def top(sc, name, n=10, ok=lambda t: True):
    return [t for t in sorted(sc[name], key=lambda t: (-sc[name][t], t)) if sc[name][t] > -9 and ok(t)][:n]
