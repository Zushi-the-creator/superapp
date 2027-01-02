"""Market state + rule A / rule B rankings. Usage: scan.py DATADIR [HELD,TICKERS]   (signal = last common close)"""
import sys, json, datetime as dt, numpy as np
D = sys.argv[1]; HELD = [t for t in (sys.argv[2].split(',') if len(sys.argv) > 2 else []) if t]
B = json.load(open(D + '/bars.json')); N = json.load(open(D + '/names.json'))
SPY = B['SPY']; ASOF = SPY[-1][0]; cal = [r[0] for r in SPY]
HOL = {'2026-09-07','2026-11-26','2026-12-25','2027-01-01','2027-01-18','2027-02-15','2027-03-26','2027-05-31','2027-06-18','2027-07-05','2027-09-06','2027-11-25','2027-12-24',
       '2028-01-17','2028-02-21','2028-04-14','2028-05-29','2028-06-19','2028-07-04','2028-09-04','2028-11-23','2028-12-25'}   # extend before September 2028

def session_after(day, n):
    d = dt.date.fromisoformat(day)
    while n:
        d += dt.timedelta(1)
        if str(d) in cal or (str(d) > cal[-1] and d.weekday() < 5 and str(d) not in HOL): n -= 1
    return str(d)

def before_open():
    """True while the next session after ASOF has not opened yet: orders and picks written later would be look-ahead."""
    from zoneinfo import ZoneInfo
    now = dt.datetime.now(ZoneInfo('America/New_York')); return (str(now.date()), now.hour, now.minute) < (session_after(ASOF, 1), 9, 30)

def market():
    c = np.array([r[4] for r in SPY]); px, hi = c[-1], c[-252:].max(); s200 = c[-200:].mean(); vix = B['^VIX'][-1]
    dd, gap = round(px / hi - 1, 6), round(px / s200 - 1, 6)   # exactly -7% must count as -7%
    if vix[4] > 40: m = 'NO BUYS (VIX>40)'
    elif -.15 < dd <= -.07: m = 'DANGER -> rule B (momentum)'
    elif dd <= -.15: m = 'HALF SIZE (drawdown 15% or more), rule A'
    elif -.02 <= gap < 0: m = 'HALF SIZE (<=2% under SMA200), rule A'
    else: m = 'FULL SIZE, rule A'
    return dict(asof=ASOF, spy=round(px, 2), high252_close=round(hi, 2), high_date=cal[-252:][int(c[-252:].argmax())], dd_pct=round(dd * 100, 2), danger_exit_line=round(hi * .93, 2),
                sma200=round(s200, 2), vs_sma200_pct=round(gap * 100, 2), vix=vix[4], vix_date=vix[0], state=m)

def feats():
    F = {}
    for t, r in B.items():
        if t in ('SPY', 'XLK', 'QQQ', '^VIX', '^IRX') or r[-1][0] != ASOF or len(r) < 64: continue
        a = np.array([x[1:] for x in r], float); h, l, c, v = a[:, 1], a[:, 2], a[:, 3], a[:, 4]; adj = a[:, 5]   # adj = dividend-adjusted close: momentum only
        tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
        F[t] = dict(px=c[-1], dv=(c[-63:] * v[-63:]).mean() / 1e6, hi=c[-1] / c[-252:].max() if len(c) >= 252 else None, sma50=c[-1] / c[-50:].mean() - 1,
                    atr=tr[-14:].mean() / c[-1] * 100, mom=adj[-22] / adj[-253] - 1 if len(c) >= 253 else None, m1=c[-1] / c[-22] - 1,
                    jump=np.abs(c[-252:][1:] / c[-252:][:-1] - 1).max())
    return F

def rets(t, n=120):
    d = {r[0]: r[4] for r in B[t]}; return np.diff(np.log([d.get(x, np.nan) for x in cal[-n - 1:]]))
def corr(a, b):
    x, y = rets(a), rets(b); k = ~(np.isnan(x) | np.isnan(y)); return float(np.corrcoef(x[k], y[k])[0, 1])

if __name__ == '__main__':
    print(json.dumps(market(), indent=1)); F = feats()
    U = sorted(F, key=lambda t: -F[t]['dv'])[:600]
    day = sorted(F, key=lambda t: -B[t][-1][4] * B[t][-1][5]); 
    print(f'universe 600, 63d $vol cutoff ${F[U[-1]]["dv"]:.0f}M; worst last-day rank inside it {max(day.index(t) for t in U)+1} of {len(day)} fetched; <253 bars: {sum(F[t]["mom"] is None for t in U)}')
    def show(title, L):
        print('\n' + title)
        for i, t in enumerate(L, 1):
            f = F[t]; print(f'{i:2} {t:6} px {f["px"]:9.2f} ATR {f["atr"]:5.2f} mom {f["mom"] if f["mom"] is None else round(f["mom"]*100)}% 1m {f["m1"]*100:+.0f}% ofHigh {f["hi"] if f["hi"] is None else round(f["hi"]*100)}% $vol {f["dv"]:.0f}M maxjump {f["jump"]*100:.0f}% corrXLK {corr(t,"XLK"):.2f}' + ''.join(f' c[{h}]={corr(t,h):.2f}' for h in HELD) + f' | {N[t][:45]}')
    show('RULE B (px>=15, ATR<15, 12-1 momentum)', sorted([t for t in U if F[t]['mom'] is not None and F[t]['px'] >= 15 and F[t]['atr'] < 15], key=lambda t: -F[t]['mom'])[:16])
    print('ATR>=15 removed:', [(t, round(F[t]['atr'],1)) for t in U if F[t]['atr'] >= 15])
    show('RULE A preview (>=95% of high, >SMA50, px>=10, ATR<15)', sorted([t for t in U if F[t]['hi'] and F[t]['hi'] >= .95 and F[t]['sma50'] > 0 and F[t]['px'] >= 10 and F[t]['atr'] < 15], key=lambda t: -F[t]['atr'])[:12])
    for d in ('2026-09-16', '2026-12-18', session_after(ASOF, 1)): print('entry', d, '-> exit open', session_after(d, 90))
