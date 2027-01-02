"""Hurdle 1 (rules.md "two hurdles"): does a book beat SPY, plain and at the same risk, after costs and tax? Read-only, every night after skill.py.
SPLIT: bars.json restates old prices, the ledger does not; factor() puts back the price of the day, also for a split that came after we sold.
Usage: python3 tools/hurdle.py PAPER_FUND_DIR DATADIR     needs equity.csv, portfolio.json, bars.json (SPY, held names, ^IRX)
ROUND, from one open to another, value taken after the sells and before the buys:
  switch, random, revision: first buy of a stock basket -> all sold, or the next basket's first buy. Waiting in XLK is NOT a round (no stock was chosen): shown apart.
  daily, weekly_*, monthly: same definition, so 1, 5, 5, 21 sessions.   mix, breakout: slots refill one by one, so fixed back-to-back windows of 90 sessions from the first fill.
BETA: daily returns BEFORE tax (equity.csv drops by the tax on each sale day), minus the bill. 90-session rounds: the round's own days. Short rounds: all days of the book pooled. Under MIN days: no beta, no score.
BENCHMARK: beta in SPY with dividends and 1-beta in bills, reset daily; it pays what the book pays, and 25% on the difference in gain, put in whichever year of the round costs the benchmark less (doubt counts against the book). 'untaxed' = benchmark pays no tax."""
import sys, json, csv, math, datetime as dt, numpy as np
from collections import defaultdict
MIN = 60; NEED = 10; TAX = .25; FIX = ('mix', 'breakout'); WAIT = ('switch', 'random', 'revision'); SHORT = ('daily', 'weekly_mom', 'weekly_panic', 'monthly')
def T(Y):
    """total tax of a {year: [sale gain, dividend]} ledger: same-year loss offsets dividends, a carried loss offsets gains only"""
    c = tot = 0.
    for y in sorted(Y):
        g, d = Y[y]; u = max(0., d + min(g, 0)); h = g + d - u   # u = dividends left to tax
        n = h + c; tot += TAX * (max(n, 0) + u); c = min(n, 0)
    return tot
class Ledger:
    def __init__(s, cap): s.cash = float(cap); s.q = defaultdict(float); s.c = defaultdict(float); s.Y = defaultdict(lambda: [0., 0.]); s.paid = 0.
    def do(s, t):
        k = (t['sleeve'], t['ticker']); q, p, f, y = t['qty'], t['price'], t.get('fee', 0), t['date'][:4]; a = t['side']
        if a == 'BUY': s.cash -= q * p + f; s.q[k] += q; s.c[k] += q * p + f
        elif a == 'SELL': c = s.c[k] * q / s.q[k]; s.cash += q * p - f; s.Y[y][0] += q * p - f - c; s.q[k] -= q; s.c[k] -= c
        elif a == 'DIV': s.cash += q * p; s.Y[y][1] += q * p
        elif a == 'SPLIT': s.q[k] += q
        elif a == 'TAX': s.cash -= p; s.paid += p
    def worth(s, px, y):
        """gross wealth before any tax; yearly ledger as if everything left were sold now"""
        h = {k: q * px(k) for k, q in s.q.items() if q > 1e-9}; Y = {a: list(v) for a, v in s.Y.items()}; Y.setdefault(y, [0., 0.])[0] += sum(h.values()) - sum(s.c[k] for k in h); w = s.cash + s.paid + sum(h.values()); return w, Y, w - max(s.paid, T(s.Y)), {a: list(v) for a, v in s.Y.items()}, sum(h.values()) - sum(s.c[k] for k in h)   # last: the money really invested (tax not yet due on open gains still works)
def factor(TR, A):
    """price really traded / price in bars.json, for a holding k on day d: the split rows up to its next sale, times what the sale itself shows of later splits"""
    q = defaultdict(float); ev = defaultdict(list)
    for t in TR:
        k = t['sleeve'], t['ticker']; a = t['side']
        if a == 'BUY': q[k] += t['qty']
        elif a == 'SPLIT': ev[k].append((t['date'], 'x', (q[k] + t['qty']) / q[k])); q[k] += t['qty']
        elif a == 'SELL':
            q[k] -= t['qty']; r = A.get(k[1], {}).get(t['date']); f = t['price'] / r[1] if r else 1.; ev[k].append((t['date'], 'sell', f if abs(f - 1) > .02 else 1.))   # under 2% = slippage or a small correction
    def at(k, d):
        f = 1.
        for day, a, r in ev[k]:
            if day <= d: continue
            f *= r
            if a == 'sell': break
        return f
    return at
def crit(n):   # Student t with the same chance of a fluke as 3.2 has with very many rounds
    from statistics import NormalDist; p = 1 - NormalDist().cdf(3.2); v = n - 1; th = np.linspace(0, math.pi / 2, 200001); w = np.cos(th) ** (v - 1); q = np.cumsum(w[::-1])[::-1] / w.sum() / 2   # t = sqrt(v) tan(th)
    return math.sqrt(v) * math.tan(th[np.searchsorted(-q, -p)])
def analyse(P, E, B):
    S = B['SPY']; cal = [r[0] for r in S]; I = {d: i for i, d in enumerate(cal)}; A = {t: {r[0]: r for r in v} for t, v in B.items()}; irx = sorted((r[0], r[4]) for r in B['^IRX']); out = {}
    fac = np.array([r[6] / r[4] for r in S]); so = np.array([r[1] for r in S]) * fac; sc = np.array([r[4] for r in S]) * fac; rf = np.zeros(len(cal)); j = 0; v = None
    for i in range(1, len(cal)):
        while j < len(irx) and irx[j][0] <= cal[i - 1]: v = irx[j][1]; j += 1
        rf[i] = np.nan if v is None else v / 100 * (dt.date.fromisoformat(cal[i]) - dt.date.fromisoformat(cal[i - 1])).days / 360
    spy = np.r_[0, sc[1:] / sc[:-1] - 1]
    def bench(b, a, z):   # open of session a -> open of session z
        f = 1 + b * (sc[a] / so[a] - 1)
        for i in range(a + 1, z): f *= 1 + rf[i] + b * (spy[i] - rf[i])
        return f * (1 + rf[z] + b * (so[z] / sc[z - 1] - 1 - rf[z])) - 1
    for g, L in P['books'].items():
        TR = [t for t in P['trades'] if t['sleeve'] in L]; cap = sum(P['start_capital'][s] for s in L)
        if not TR: out[g] = dict(rounds=[], note='no trade yet', pool=(None, None, 0)); continue
        first = min(t['date'] for t in TR if t['side'] == 'BUY'); led = Ledger(cap); by = defaultdict(list); [by[t['date']].append(t) for t in TR]; st = []; cur = None; M = {}; G = {}; fac_ = factor(TR, A); W = []; w = None; inx = []
        eq = {r['date']: float(r[g]) for r in E}; n = 0
        for d in cal[I[first]:]:
            x = by.get(d, []); sells = [t for t in x if t['side'] != 'BUY']; [led.do(t) for t in sells]; stk = [t for t in x if t['side'] == 'BUY' and t.get('exit_due')]
            px = lambda k: (A[k[1]][d][1] if d in A.get(k[1], {}) else next(r[4] for r in reversed(B[k[1]]) if r[0] < d)) * fac_(k, d)
            mark = lambda: led.worth(px, d[:4])
            if g in FIX:
                if (I[d] - I[first]) % 90 == 0: st.append((d, d, mark()))
            else:
                flat = not any(q > 1e-9 for k, q in led.q.items() if k in G)
                new = stk and stk[0]['signal'] != cur
                if cur and (flat or new): st.append(('end', d, mark())); cur = None
                if new: st.append(('start', d, mark())); cur = stk[0]['signal']; G = {}
                for t in stk: G[t['sleeve'], t['ticker']] = 1
                if cur and w: W.append((w, (d, mark()))); w = None
                elif not cur and not w: w = d, mark()
            [led.do(t) for t in x if t['side'] == 'BUY']
            if w and any(q > 1e-9 and k[1] == 'XLK' for k, q in led.q.items()): inx.append(d)
            if d in eq: M[I[d]] = eq[d] + max(led.paid, T(led.Y))   # equity.csv + all tax taken so far = value before tax
        pair = list(zip(st, st[1:])) if g in FIX else [(a, z) for a, z in zip(st, st[1:]) if a[0] == 'start']
        day = {i: (M[i] - M[i - 1]) / eq[cal[i - 1]] - rf[i] for i in M if i - 1 in M}; inr = lambda i: any(I[a[1]] < i < I[z[1]] for a, z in pair) or g in SHORT
        def beta(ix):
            ix = [i for i in ix if i in day and not math.isnan(day[i])]
            if len(ix) < MIN: return None, None, len(ix)
            x = np.array([spy[i] - rf[i] for i in ix]); y = np.array([day[i] for i in ix]); b = np.cov(x, y)[0, 1] / x.var(ddof=1); e = y - y.mean() - b * (x - x.mean()); return b, math.sqrt(e @ e / (len(x) - 2) / ((x - x.mean()) @ (x - x.mean()))), len(ix)
        pool = beta([i for i in day if inr(i)]); R = []
        for a, z in pair:
            i, k = I[a[1]], I[z[1]]; b, se, n = pool if g in SHORT else beta(range(i + 1, k)); (w0, Y0, V0, *_), (w1, Y1, *_) = a[2], z[2]; y = z[1][:4]
            def tx(gain):   # the book's own ledger at the end, with the benchmark's gain in place of the book's
                alt = []
                for yy in {a[1][:4], y}: Y = {q: list(v) for q, v in Y1.items()}; Y.setdefault(yy, [0., 0.])[0] += gain - (w1 - w0); alt.append(T(Y))
                return min(alt) - T(Y0)
            pre = (w1 - w0) / V0; net = (w1 - T(Y1) - w0 + T(Y0)) / V0; o = dict(a=a[1], z=z[1], net=net, beta=b, se=se, n=n)
            for nm, bb in (('spy', 1.), ('risk', b)):
                if bb is None: continue
                h = bench(bb, i, k); o[nm] = net - (h - tx(h * V0) / V0); o[nm + '_untaxed'] = net - h; o[nm + '_pretax'] = pre - h
            R.append(o)
        wait = None
        if g in WAIT:
            n = 0; f = h = x = 1.
            if w and M and max(M) >= I[w[0]]: W.append((w, None))
            for a, z in W:
                i = I[a[0]]; k = I[z[0]] if z else max(M); n += k - i + (z is None); w0, _, V0, *_ = a[1]; f *= 1 + ((z[1][0] if z else M[k]) - w0) / V0
                h *= (1 + bench(1., i, k)) if z else sc[k] / so[i]; XL = A.get('XLK', {}); x *= (XL[cal[k]][1] * XL[cal[k]][6] / XL[cal[k]][4] if z else XL[cal[k]][6]) / (XL[cal[i]][1] * XL[cal[i]][6] / XL[cal[i]][4]) if cal[i] in XL and cal[k] in XL else float('nan')
            wait = dict(sessions=n, xlk=len(inx), of=max(M, default=I[first]) - I[first] + 1, book=f - 1, spy=h - 1, xlk_ret=x - 1)
        out[g] = dict(wait=wait, rounds=R, pool=pool, open=(st[-1][1] if st and (g in FIX or st[-1][0] == 'start') else None), all=(M[max(M)] / cap - 1) if M else None)
    return out
LOOKS = {'daily': '2027-04-01', 'weekly_mom': '2027-04-01', 'weekly_panic': '2027-04-01', 'monthly': '2027-04-01', 'switch': '2027-09-30', 'breakout': '2027-09-30', 'random': '2027-09-30', 'revision': '2027-10-29', 'mix': '2028-06-15'}   # ROUTINE.md
def look(g, n, asof):   # reading every night would give luck many chances: one look on the review date, one when the count in skill.py is reached
    import skill; return asof == LOOKS.get(g) or n == skill.NEED.get(g, 48)
def tstat(v): v = np.array(v); return v.mean() / v.std(ddof=1) * math.sqrt(len(v)) if len(v) > 1 and v.std(ddof=1) > 0 else float('nan')
if __name__ == '__main__':
    root, data = sys.argv[1:3]; P = json.load(open(root + '/portfolio.json'))
    try: E = list(csv.DictReader(open(root + '/equity.csv')))
    except FileNotFoundError: E = []
    B = json.load(open(data + '/bars.json'))
    if not B.get('^IRX'): sys.exit('NOT CHECKED: no ^IRX in bars.json, run again with the next fetch')
    for g, o in analyse(P, E, B).items():
        if o.get('wait'): u = o['wait']; print(f"{g:12} waiting without stocks, not in any score: {u['sessions']} of {u['of']} sessions ({u['xlk']} in XLK) | before tax: book {u['book'] * 100:+.2f}%, XLK {u['xlk_ret'] * 100:+.2f}%, SPY {u['spy'] * 100:+.2f}%")
        R = o['rounds']; ok = [r for r in R if 'risk' in r]
        if not ok: print(f'{g:12} finished rounds {len(R)} | ' + o.get('note', f"no beta before {MIN} daily returns (now {o['pool'][2]})") + ' | TOO EARLY'); continue
        m = lambda k: f'{np.mean([r[k] for r in ok]) * 100:+.3f} (t {tstat([r[k] for r in ok]):+.2f})'; n = len(ok); yr = 252 / np.mean([np.busday_count(r['a'], r['z']) * 252 / 261 for r in ok])
        if '-v' in sys.argv: [print('  ', r['a'], r['z'], {k: round(v, 4) for k, v in r.items() if isinstance(v, float)}) for r in ok]
        win = n >= NEED and all(np.mean([r[k] for r in ok]) > 0 and tstat([r[k] for r in ok]) > crit(n) for k in ('spy', 'risk'))
        print(f"{g:12} rounds {n} | beta {np.mean([r['beta'] for r in ok]):.2f} +-{np.mean([r['se'] for r in ok]):.2f} | points a round: over SPY {m('spy')}, SAME RISK {m('risk')} = {np.mean([r['risk'] for r in ok]) * yr * 100:+.1f} a year, before tax {np.mean([r['risk_pretax'] for r in ok]) * yr * 100:+.1f}, benchmark untaxed {np.mean([r['risk_untaxed'] for r in ok]) * yr * 100:+.1f} | " + ((('PASSES' if win else 'not passed') if look(g, n, B['SPY'][-1][0]) else 'NOT READ TODAY, only on a review date or at the planned count') + f', t needed {crit(n):.1f}' if n >= NEED else f'TOO EARLY ({n} of {NEED} rounds)'))
