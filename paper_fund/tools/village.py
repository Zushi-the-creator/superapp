"""Prepare the robot village's data, in English. Usage: village.py who=work:"task" ... | who=rest:"finding" ... [--log who[>to]:"text" ...] [--next "text"] [--research mark:"name|verdict|text" ...]
Updates village/live.json (money figures come from portfolio.json, equity.csv and world.json) and prints it on one line. Then: db_write (op set, path village/live, ifVersion from db_get), and commit + push live.json for the public page.
Call it at every real step, not only at the end: the page is live and never replays. who=work with a new text = the current step; --log = a result, and the robot carries it over at once.
Only write what really happened: no state 'work' without a running task. Nothing private: live.json is public."""
import sys, json, os, csv, re, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); f = f'{R}/village/live.json'; L = json.load(open(f)) if os.path.exists(f) else dict(agents={}, log=[], research=[]); P = json.load(open(f'{R}/portfolio.json')); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'); mode = ''
KEYS = ('manager', 'researcher', 'backtest', 'news', 'data', 'lab', 'redteam', 'execution', 'coach', 'qa')
LABEL = dict(mix='Mix', switch='Switch', breakout='Breakout', revision='Analyst revisions', random='Random control', daily='Daily', weekly_mom='Weekly momentum', weekly_panic='Weekly panic', monthly='Monthly')
for a in sys.argv[1:]:
    assert not re.search('[\u0590-\u05ff]', a), 'the village is in English'
    if a in ('--log', '--next', '--research'): mode = a; continue
    if mode == '--next': L['next'] = a; mode = ''; continue
    k, t = a.split(':', 1)
    if mode == '--research':
        assert k in ('ok', 'no', 'mid'), k; n, v, x = t.split('|'); L['research'] = ([dict(name=n, verdict=v, text=x, mark=k)] + [r for r in L['research'] if r['name'] != n])[:12]
    elif mode == '--log':
        w, _, to = k.partition('>'); assert w in KEYS and to in KEYS + ('',), k; L['log'] = ([dict(who=w, to=to or 'manager', at=now, text=t, task=L['agents'].get(w, {}).get('task', ''))] + L['log'])[:14]
    else:
        w, s = k.split('='); assert w in KEYS and s in ('work', 'rest', 'alert'), k; o = L['agents'].setdefault(w, {}); o['since'] = o.get('since', now) if s == 'work' == o.get('state') else now; o.update(state=s, at=now); o['task' if s == 'work' else 'found'] = t
        if s != 'work': o['done'] = now   # last real delivery; qa.py reads it
# backtest, % a year after costs and tax, 2016-2026, survivors only (experiments.md). Fast books include the 50% stop; switch and breakout do not. Update only from a documented test.
TEST = dict(switch=28.3, breakout=16.1, daily=-3.7, weekly_mom=7.0, weekly_panic=-.8, monthly=7.6, XLK=19.8)
# ledger arithmetic, independent of fund.py so that it needs no price folder
M = P['last_mark']; mb = M.get('books', {}); bench = M.get('bench_pct_after_tax', {}); start = sum(P['start_capital'].values()); T = P['trades']; cash = start; scash = dict(P['start_capital']); fees = tax = 0; pos = {}; cost = {}; wins = closed = 0
for t in T:
    c0 = cash; k = (t['sleeve'], t['ticker']); q, x, fee = t['qty'], t['price'], t.get('fee', 0)
    if t['side'] == 'BUY': cash -= q * x + fee; fees += fee; pos[k] = pos.get(k, 0) + q; cost[k] = cost.get(k, 0) + q * x + fee
    elif t['side'] == 'SELL': c = cost[k] * q / pos[k]; g = q * x - fee - c; cash += q * x - fee; fees += fee; cost[k] -= c; pos[k] -= q; closed += 1; wins += g > 0
    elif t['side'] == 'DIV': cash += q * x
    elif t['side'] == 'SPLIT': pos[k] += q
    elif t['side'] == 'TAX': cash -= x; tax += x
    scash[t['sleeve']] += cash - c0
due = sum(max(0, b.get('tax_due', 0)) for b in mb.values()); value = M['total'] - due
E = list(csv.DictReader(open(f'{R}/equity.csv'))) if os.path.exists(f'{R}/equity.csv') else []; eq = [sum(float(r[b]) for b in P['books']) for r in E]; path = [start] + eq; day = eq[-1] - path[-2] if eq else None
pk = dd = 0
for v in path: pk = max(pk, v); dd = min(dd, v / pk - 1)
W = json.load(open(f'{R}/world.json')) if os.path.exists(f'{R}/world.json') else {}; ret = (value / start - 1) * 100; top = max(mb, key=lambda b: mb[b]['pct_after_tax']) if T and mb else None
n = re.search(r'TESTS=(\d+)', open(f'{R}/experiments.md', encoding='utf8').read()); d0 = min((o['signal'] for o in P['orders']), default=None)
# The benchmarks are shown as if sold and taxed today, so the books must be too: 25% of each book's net unrealized gain comes off as well.
liq = {}
for b, S in P['books'].items():
    cap = sum(P['start_capital'][s] for s in S); mkt = cst = 0
    if b in mb: cst = sum(c for (s, _), c in cost.items() if s in S); mkt = sum(M['sleeves'][s] - scash[s] for s in S); liq[b] = mb[b]['value'] - max(0, mb[b].get('tax_due', 0)) - .25 * max(0, mkt - cst)
    else: liq[b] = cap
lret = (sum(liq.values()) / start - 1) * 100
L['money'] = dict(started=bool(T), asof=M['asof'], books=len(P['books']), value=round(value, 2), invested=round(M['total'] - cash, 2), cash=round(cash, 2), planned=sum(o.get('budget') or 0 for o in P['orders'] if o['side'] == 'BUY'), positions=sum(q > 0 for q in pos.values()), orders=len(P['orders']), profit=round(value - start, 2), ret=round(ret, 3), day=None if day is None else round(day, 2), day_from=(E[-2]['date'] if len(E) > 1 else None), day_pct=None if day is None else round(day / path[-2] * 100, 3), drawdown=round(dd * 100, 2), closed=closed, wins=wins, costs=round(fees + tax + due, 2),
    vs_xlk=round(lret - bench['XLK'], 2) if 'XLK' in bench else None, vs_spy=round(lret - bench['SPY'], 2) if 'SPY' in bench else None, best_name=LABEL.get(top or 'switch'), best_note=f"{mb[top]['pct_after_tax']:+.2f}% since the start" if top else f"{TEST['switch']}% a year against {TEST['XLK']}% for XLK. Not proven", market=(E[-1].get('state') if E else L.get('money', {}).get('market')) or 'DANGER', start_label=L.get('money', {}).get('start_label', '4 Jan, 16:30 Israel') if not T else None, stocks=W.get('companies'), countries=W.get('countries'), tests=n and int(n[1]), proven=0)
L['updated'] = now; L.pop('money_title', None)
L['books'] = [dict(name=LABEL.get(k, k), pct=round((liq[k] / sum(P['start_capital'][s] for s in P['books'][k]) - 1) * 100, 2), test=TEST.get(k), value=round(mb.get(k, {}).get('value', sum(P['start_capital'][s] for s in P['books'][k])) - max(0, mb.get(k, {}).get('tax_due', 0)))) for k in P['books']] + [dict(name=k, pct=bench.get(k, 0), test=TEST.get(k), ref=1) for k in (['XLK', 'SPY'] if bench else ['XLK'])]
L['money_note'] = f"Virtual money only. $100,000 per portfolio, as if sold and taxed at the last close. Closing prices of {M['asof']}." + ('' if T else ' No trade is filled yet: all orders wait for the first open.') + ' Backtest: yearly return 2016-2026 after costs and tax. Companies that were delisted are missing, so these numbers are too optimistic. Worst fall: Switch 48%, XLK 34%. The fast strategies include the 50% stop, Switch and Breakout do not.'
json.dump(L, open(f, 'w'), ensure_ascii=False, indent=1); print(json.dumps(L, ensure_ascii=False))
