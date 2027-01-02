"""Chance of profit for every stock we hold or are about to buy, and a check of whether the chances come true.
  odds.py DATADIR            show the chances and how earlier ones turned out
  odds.py DATADIR --write    also store the chances of the waiting orders in odds.csv, before their open (run after plan.py --write, then stocks.py)
Model: research/odds_model.json, built and tested by research/odds_fit.py. Score = chance of profit in %. It describes history of the same rule, hold and volatility; it is no promise.
Held stocks: the chance moves with the price since the purchase and the sessions left. odds.csv only grows."""
import sys, os, json, csv, math, numpy as np
from statistics import NormalDist
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); M = json.load(open(R + '/research/odds_model.json')); ND = NormalDist(); FN = R + '/odds.csv'
KIND = {'rule B': 'mom', 'rule A': 'brk', 'random draw': 'random', 'rev5': 'rev5', 'mom252_over_vol': 'momvol', 'volspike_down': 'volspike', 'core': 'XLK', 'XLK while no signal': 'XLK'}
HEAD = ['signal', 'book', 'ticker', 'rule', 'hold', 'vol60', 'win', 'beat']
lim = lambda p: min(.95, max(.05, p))
def kind(reason): return next((k for r, k in KIND.items() if (reason or '').startswith(r)), 'other')
def base(k, h, v, danger=False):
    """(chance of profit, chance of beating XLK) for a fresh purchase held h sessions; holds between the tested ones are interpolated on sqrt(h)."""
    H = [1, 5, 21, 90]; h = min(max(h, 1), 90); hi = next(x for x in H if x >= h); lo = max([x for x in H if x <= h]); w = 0 if hi == lo else (h ** .5 - lo ** .5) / (hi ** .5 - lo ** .5)
    def at(x):
        if k == 'XLK': return M['xlk'][str(x)], None
        m = M['holds'][str(x)]; l = math.log(max(v, .004) / .025); out = []
        for y in ('win', 'beat'): b = m[y]; z = b['b'][0] + b['b'][1] * l + b['b'][2] * l * l + b['rule'].get(k, 0) + (b['danger'].get(k, 0) if danger else 0); out.append(1 / (1 + math.exp(-z)))
        return out
    a, b = at(lo), at(hi); return tuple(None if p is None else p + (q - p) * w for p, q in zip(a, b))
def chance(k, v, left, moved=0., rel=0., danger=False):
    """left = sessions to the exit, moved = log(price / paid), rel = the same minus XLK's move since the purchase. Returns win, beat and the range of the final return that held 6 of 10 such cases."""
    left = max(1, left); w, b = base(k, left, v, danger); z = M['holds'][str(min((1, 5, 21, 90), key=lambda x: abs(x ** .5 - left ** .5)))]['z']; s = v * left ** .5
    c = ND.inv_cdf(w) + moved / (z['sd'] * s); win = lim(ND.cdf(c)); beat = None if b is None else lim(ND.cdf(ND.inv_cdf(b) + rel / (z['sdrel'] * s)))
    return win, beat, [math.exp((c * z['sd'] + q) * s) - 1 for q in (z['lo'], z['hi'])]
def danger(B, day):
    """Was SPY 7-15% below its 252-session high at the close of that day?"""
    c = [r[4] for r in B['SPY'] if r[0] <= day][-252:]; return bool(c) and -.15 < round(c[-1] / max(c) - 1, 6) <= -.07
def basket(b, dg):
    """One whole round of a strategy: (chance of profit, chance to beat XLK over the same days)."""
    m = M['baskets'].get(b)
    if not m: return None
    f = lambda p, s: 1 / (1 + math.exp(-(math.log(p / (1 - p)) + (s if dg else 0)))); return f(m['win'], m['danger'][0]), f(m['beat'], m['danger'][1])
def vol(bars): a = np.array([r[6] for r in bars[-61:]], float); return float(np.diff(np.log(a)).std())
def grade(p): return 'Good' if p >= .63 else 'Even' if p >= .42 else 'Low'   # a score is right to about 7 points (I005, 2019-26), so a word is used only outside that margin
def log(): return list(csv.DictReader(open(FN))) if os.path.exists(FN) else []
def outcomes(P, B):
    """Every stored chance whose trade is finished: did it make money after costs, did it beat XLK over the same opens?"""
    X = {r[0]: r[1] for r in B['XLK']}; adj = {r[0]: r[6] / r[4] for r in B['XLK']}; T = P['trades']; out = []
    import scan
    for r in {(r['signal'], r['book'], r['ticker']): r for r in log()}.values():   # the last chance written before the open counts
        d = scan.session_after(r['signal'], 1); S = P['books'][r['book']]; b = [t for t in T if t['side'] == 'BUY' and t['sleeve'] in S and t['ticker'] == r['ticker'] and t['date'] == d]
        if not b: continue
        s = [t for t in T if t['side'] == 'SELL' and t['sleeve'] == b[0]['sleeve'] and t['ticker'] == r['ticker'] and t['date'] > d]
        if not s: continue
        e = s[0]['date']; other = [t for t in T if t['sleeve'] == b[0]['sleeve'] and t['ticker'] == r['ticker'] and d < t['date'] <= e and t['side'] in ('DIV', 'SPLIT')]
        got = s[0]['qty'] * s[0]['price'] - s[0].get('fee', 0) + sum(t['qty'] * t['price'] for t in other if t['side'] == 'DIV'); paid = b[0]['qty'] * b[0]['price'] + b[0].get('fee', 0); x = X[e] * adj[e] / (X[d] * adj[d]) * .999 if d in X and e in X else None
        out.append(dict(r, won=got > paid, beatx=None if x is None else got / paid > x))
    return out
def score(P, B):
    o = outcomes(P, B); n = len(o); return dict(finished=n, won=sum(x['won'] for x in o), said=round(sum(float(x['win']) for x in o), 1)) if n else dict(finished=0)
if __name__ == '__main__':
    sys.path.insert(0, R + '/tools'); import scan
    D = sys.argv[1]; P = json.load(open(R + '/portfolio.json')); B = json.load(open(D + '/bars.json')); own = {s: b for b, S in P['books'].items() for s in S}; have = {(r['signal'], r['book'], r['ticker']): (float(r['win']), float(r['beat'])) for r in log()}; new = []
    for o in P['orders']:
        k = kind(o.get('reason'))
        if o['side'] != 'BUY' or k == 'XLK' or o['signal'] != scan.ASOF: continue   # an older order has already passed its open
        v = vol(B[o['ticker']]); w, b, _ = chance(k, v, o['hold'] or 90, danger=danger(B, o['signal'])); new.append([o['signal'], own[o['sleeve']], o['ticker'], k, o['hold'], f'{v:.4f}', f'{w:.3f}', f'{b:.3f}'])
    add = [r for r in new if abs(have.get(tuple(r[:3]), (9, 9))[0] - float(r[6])) > .0015 or abs(have[tuple(r[:3])][1] - float(r[7])) > .0015]; print(len(new), 'waiting orders, expected winners', round(sum(float(r[6]) for r in new), 1), 'expected to beat XLK', round(sum(float(r[7]) for r in new), 1), '|', len(add), 'not stored yet |', score(P, B))
    if '--write' in sys.argv and add:
        if not scan.before_open(): sys.exit('STOP: the session already opened, a chance written now would know the result')
        first = not os.path.exists(FN)
        with open(FN, 'a', newline='') as f: w = csv.writer(f, lineterminator='\n'); first and w.writerow(HEAD); w.writerows(add)
        print('stored', len(add))
