"""The Stocks screen of the village: every stock of every strategy. Usage: stocks.py DATADIR   (after fund.py and after every plan.py --write)
Writes village/stocks.json (public page reads it from GitHub) and village/stocks.js (same data, shipped with the page inside Claude). Prices are the last close in DATADIR."""
import sys, json, os, csv, re, math, datetime as dt
from zoneinfo import ZoneInfo
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/tools'); D = sys.argv[1]
import scan, odds
P = json.load(open(R + '/portfolio.json')); B = json.load(open(D + '/bars.json')); N = json.load(open(D + '/names.json')); N.update(XLK='Technology Select Sector SPDR (ETF)', SPY='SPDR S&P 500 (ETF)')
INFO = dict(mix=('Mix', '40% stays in XLK for good, 40% in 5 momentum or breakout stocks, 20% is for the lab.', '90 sessions'), switch=('Switch', 'Holds XLK. When the S&P 500 is 7-15% below its high, it moves to the 10 strongest momentum stocks.', '90 sessions'), breakout=('Breakout', '10 stocks within 5% of their 12-month high, without names that move together.', '90 sessions'), revision=('Analyst revisions', 'Waits in XLK until analyst targets have a month of history, then buys the 10 largest raises.', '90 sessions'), random=('Random control', '10 stocks drawn by lot. One lucky or unlucky draw, to compare the others with.', '90 sessions'), daily=('Daily', 'The 10 stocks that fell most in 5 days, sold the next day.', '1 session'), weekly_mom=('Weekly momentum', 'The 10 strongest stocks of the last 12 months for their risk.', '5 sessions'), weekly_panic=('Weekly panic', '10 stocks that fell more than 2% in a day on unusual volume.', '5 sessions'), monthly=('Monthly', 'Same pick as Weekly momentum, held for a month.', '21 sessions'))
WHY = {'core': 'Permanent core', 'rule A': 'Near its 12-month high', 'rule B': 'Strong momentum', 'random draw': 'Drawn by lot', 'XLK while no signal': 'Waits here for a signal', 'rev5': 'Large 5-day fall', 'mom252_over_vol': '12-month momentum for its risk', 'volspike_down': 'Sharp fall on high volume'}
def why(r): m = re.match(r'(.*?)(?: rank (\d+))?$', r or ''); return WHY.get(m[1], 'Chosen by the lab') + (f', rank {m[2]}' if m[2] else '')
name = lambda t: re.sub(r'\s*(- |, |\()?(American Depositary.*|Common Stock.*|Common Shares.*|Ordinary Shares.*|Class [A-C] .*|Depositary .*)$', '', N.get(t) or '').strip(' -,') or t
def px(t): b = B.get(t) or []; return dict(last=round(b[-1][4], 2), day=round((b[-1][4] / b[-2][4] - 1) * 100, 2), m3=round((b[-1][4] / b[-64][4] - 1) * 100, 1) if len(b) > 64 else None, line=[float(f'{r[4]:.4g}') for r in b[-64::3]], asof=b[-1][0]) if len(b) > 1 else {}
def chance(t, reason, left, moved=0., rel=0., day=None):
    k = odds.kind(reason)
    if t in ('XLK', 'SPY'): return dict(win=round(odds.M['xlk']['90'], 3), ref=1)
    if k == 'other' or len(B.get(t, [])) < 62: return {}
    w, b, (lo, hi) = odds.chance(k, odds.vol(B[t]), left, moved, rel, odds.danger(B, day or scan.ASOF)); x = odds.base('XLK', left, .02)[0]; return dict(win=round(w, 3), beat=round(b, 3), xlk=round(x, 3), lo=round(lo * 100), hi=round(hi * 100), left=left)
X_ = {r[0]: r for r in B['XLK']}
def held(t, p):
    """Chance of a stock we already own: price move since the purchase (dividends included through the adjusted close), the same minus XLK, and the sessions left."""
    if not p['due'] or p['due'] <= scan.ASOF: return {}
    a = {r[0]: r for r in B[t]}; n = len([d for d in scan.cal if d > p['d'] and d <= scan.ASOF]); left = 1
    while scan.session_after(scan.ASOF, left) < p['due']: left += 1
    z = B[t][-1]; div = (z[6] / z[4]) / (a[p['d']][6] / a[p['d']][4]) if p['d'] in a else 1; m = math.log(z[4] * div * (1 - .0005) / (p['cost'] / p['q'])); x = math.log(X_[scan.ASOF][6] / (X_[p['d']][6] / X_[p['d']][4] * X_[p['d']][1])) if p['d'] in X_ else 0
    return chance(t, p['why'], left, m, m - x, max((c for c in scan.cal if c < p['d']), default=None))
pos, closed = {}, []
for t in P['trades']:
    k = t['sleeve'], t['ticker']; q, x, fee = t['qty'], t['price'], t.get('fee', 0); p = pos.setdefault(k, dict(q=0, cost=0, d=None, due=None, why=''))
    if t['side'] == 'BUY':
        if not p['q']: p.update(d=t['date'])
        p['q'] += q; p['cost'] += q * x + fee; p.update(due=t.get('exit_due'), why=t.get('reason', ''))
    elif t['side'] == 'SPLIT': p['q'] += q
    elif t['side'] == 'SELL': c = p['cost'] * q / p['q']; closed.append(dict(s=t['sleeve'], t=t['ticker'], n=name(t['ticker']), bought=p['d'], sold=t['date'], pl=round(q * x - fee - c, 2), plp=round(((q * x - fee) / c - 1) * 100, 2))); p['cost'] -= c; p['q'] -= q
buys = [o for o in P['orders'] if o['side'] == 'BUY']; sells = {(o['sleeve'], o['ticker']) for o in P['orders'] if o['side'] == 'SELL'}
V = [r for r in csv.DictReader(open(R + '/vetoes.csv')) if r['type'] == 'veto']; out = []; mb = P['last_mark'].get('books', {})
for b, S in P['books'].items():
    rows = []
    for (s, t), p in pos.items():
        if s in S and p['q'] > 1e-9: z = px(t); v = p['q'] * z.get('last', p['cost'] / p['q']); rows.append(dict(t=t, n=name(t), s='sell' if (s, t) in sells else 'held', q=round(p['q'], 4), entry=round(p['cost'] / p['q'], 2), since=p['d'], exit=p['due'], usd=round(v, 2), pl=round(v - p['cost'], 2), plp=round((v / p['cost'] - 1) * 100, 2), why=why(p['why']), **held(t, p), **z))
    for o in buys:
        if o['sleeve'] in S: e = scan.session_after(o['signal'], 1); rows.append(dict(t=o['ticker'], n=name(o['ticker']), s='buy', usd=o['budget'], since=e, exit=scan.session_after(e, o['hold']) if o.get('hold') else None, why=why(o['reason']), **chance(o['ticker'], o['reason'], o.get('hold') or 90), **px(o['ticker'])))
    cap = sum(P['start_capital'][s] for s in S); val = mb.get(b, {}).get('value', cap); n, r, h = INFO[b]
    out.append(dict(key=b, name=n, rule=r, hold=h, value=round(val, 2), pl=round(val - cap, 2), plp=round((val / cap - 1) * 100, 2), chance=(lambda c: dict(win=round(c[0], 3), beat=round(c[1], 3)) if c else dict(win=round(odds.M['xlk']['90'], 3)))(odds.basket(b, odds.danger(B, scan.ASOF))), cash=round(val - sum(x['usd'] for x in rows if x['s'] != 'buy'), 2), rows=sorted(rows, key=lambda x: (x['s'] == 'buy', -x['usd'])), closed=[c for c in reversed(closed) if c['s'] in S][:20],
        changes=[dict(t=v['ticker'], n=name(v['ticker']), at=v['signal_date'], new=v['replacement'].split(), why=v['reason']) for v in V if v['book'] in S and v['signal_date'] == scan.ASOF]))
nxt = min((scan.session_after(o['signal'], 1) for o in buys), default=None); op = dt.datetime.fromisoformat(nxt + 'T09:30').replace(tzinfo=ZoneInfo('America/New_York')).astimezone(dt.timezone.utc).isoformat() if nxt else None
J = dict(updated=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), asof=scan.ASOF, opens=op, record=odds.score(P, B), spread=odds.M['spread'], books=out); x = json.dumps(J, ensure_ascii=False, separators=(',', ':')); assert not re.search('[\u0590-\u05ff]', x), 'the village is in English'
open(R + '/village/stocks.json', 'w').write(x); open(R + '/village/stocks.js', 'w').write('export default ' + x); print(len(x), 'bytes;', {b['name']: len(b['rows']) for b in out}, 'no price:', [r['t'] for b in out for r in b['rows'] if 'last' not in r])
