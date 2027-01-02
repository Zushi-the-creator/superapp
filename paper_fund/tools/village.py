"""Prepare the robot village's data, in English. Usage: village.py who=work:"task" ... | who=rest:"finding" ... [--log who[>to]:"text" ...] [--next "text"] [--research mark:"name|verdict|text" ...]
Updates village/live.json (money figures come from portfolio.json, equity.csv and world.json) and village/live.js. Then: commit + push (public page) and publish_files of live.js to the artifact (page inside Claude).
Call it at every real step, not only at the end: the page is live and never replays. who=work with a new text = the current step; --log = a result, and the robot carries it over at once.
Only write what really happened: no state 'work' without a running task. Nothing private: live.json is public."""
import sys, json, os, csv, re, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); f = f'{R}/village/live.json'; L = json.load(open(f)) if os.path.exists(f) else dict(agents={}, log=[], research=[]); P = json.load(open(f'{R}/portfolio.json')); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'); mode = ''
KEYS = ('manager', 'researcher', 'backtest', 'news', 'data', 'lab', 'redteam', 'execution', 'coach', 'qa')
LABEL = dict(mix='Mix', switch='Switch', breakout='Breakout', revision='Analyst revisions', random='Random control', daily='Daily', weekly_mom='Weekly momentum', weekly_panic='Weekly panic', monthly='Monthly')
for a in [a for a in sys.argv[1:] if a != '--print']:
    assert not re.search('[\u0590-\u05ff]', a), 'the village is in English'
    if a in ('--log', '--next', '--research'): mode = a; continue
    if mode == '--next': L['next'] = a; mode = ''; continue
    k, t = a.split(':', 1)
    if mode == '--research':
        assert k in ('ok', 'no', 'mid'), k; n, v, x = t.split('|'); L['research'] = ([dict(name=n, verdict=v, text=x, mark=k)] + [r for r in L['research'] if r['name'] != n])[:12]
    elif mode == '--log':
        w, _, to = k.partition('>'); assert w in KEYS and to in KEYS + ('',), k; L['log'] = ([dict(who=w, to=to or 'manager', at=now, text=t, task=L['agents'].get(w, {}).get('task', ''))] + L['log'])[:60]
    else:
        w, s = k.split('='); assert w in KEYS and s in ('work', 'rest', 'alert'), k; o = L['agents'].setdefault(w, {}); o['since'] = o.get('since', now) if s == 'work' == o.get('state') else now; o.update(state=s, at=now); o['task' if s == 'work' else 'found'] = t
        if s != 'work': o['done'] = now   # last real delivery; qa.py reads it
# backtest, % a year after costs and tax, 2016-2026, survivors only (experiments.md). Fast books include the 50% stop; switch and breakout do not. Update only from a documented test.
TEST = dict(switch=28.3, breakout=7.2, daily=-3.7, weekly_mom=7.0, weekly_panic=-.8, monthly=7.6, XLK=19.8)
# ledger arithmetic, independent of fund.py so that it needs no price folder
M = P['last_mark']; mb = M.get('books', {}); bench = M.get('bench_pct_after_tax', {}); start = sum(P['start_capital'].values()); T = P['trades']; cash = start; fees = tax = 0; pos = {}; cost = {}; wins = closed = 0
for t in T:
    k = (t['sleeve'], t['ticker']); q, x, fee = t['qty'], t['price'], t.get('fee', 0)
    if t['side'] == 'BUY': cash -= q * x + fee; fees += fee; pos[k] = pos.get(k, 0) + q; cost[k] = cost.get(k, 0) + q * x + fee
    elif t['side'] == 'SELL': c = cost[k] * q / pos[k]; g = q * x - fee - c; cash += q * x - fee; fees += fee; cost[k] -= c; pos[k] -= q; closed += 1; wins += g > 0
    elif t['side'] == 'DIV': cash += q * x
    elif t['side'] == 'SPLIT': pos[k] += q
    elif t['side'] == 'TAX': cash -= x; tax += x
due = sum(max(0, b.get('tax_due', 0)) for b in mb.values()); value = M['total'] - due
E = list(csv.DictReader(open(f'{R}/equity.csv'))) if os.path.exists(f'{R}/equity.csv') else []; eq = [sum(float(r[b]) for b in P['books']) for r in E]; path = [start] + eq; day = eq[-1] - path[-2] if eq else None
pk = dd = 0
for v in path: pk = max(pk, v); dd = min(dd, v / pk - 1)
W = json.load(open(f'{R}/us_universe.json')) if os.path.exists(f'{R}/us_universe.json') else {}; ret = (value / start - 1) * 100; top = max((b for b in mb if b != 'random'), key=lambda b: mb[b]['pct_after_tax']) if T and mb else None
n = re.search(r'TESTS=(\d+)', open(f'{R}/experiments.md', encoding='utf8').read()); d0 = min((o['signal'] for o in P['orders']), default=None)
# The benchmarks are shown as if sold and taxed today, so the books must be too: 25% of each book's net unrealized gain comes off as well.
import ledger
def sold_tax(S, gain):
    bk = ledger.book(P); y = M['asof'][:4]; done = sum(bk[s]['realized'] for s in S); bk[S[0]]['year'][y] = bk[S[0]]['year'].get(y, 0) + gain - done
    return ledger.tax_owed(bk, S)
liq = {}
for b, S in P['books'].items():
    cap = sum(P['start_capital'][s] for s in S)
    if b in mb: paid = sum(t['price'] for t in T if t['side'] == 'TAX' and t['sleeve'] in S); liq[b] = mb[b]['value'] - sold_tax(S, mb[b]['value'] + paid - cap)   # as if everything were sold today, by the engine's own tax rules
    else: liq[b] = cap
lret = (sum(liq.values()) / start - 1) * 100
L['money'] = dict(started=bool(T), asof=M['asof'], books=len(P['books']), value=round(value, 2), invested=round(M['total'] - cash, 2), cash=round(cash, 2), planned=sum(o.get('budget') or 0 for o in P['orders'] if o['side'] == 'BUY'), positions=sum(q > 0 for q in pos.values()), orders=len(P['orders']), profit=round(value - start, 2), ret=round(ret, 3), day=None if day is None else round(day, 2), day_from=(E[-2]['date'] if len(E) > 1 else None), day_pct=None if day is None else round(day / path[-2] * 100, 3), drawdown=round(dd * 100, 2), closed=closed, wins=wins, costs=round(fees + tax + due, 2),
    vs_xlk=round(lret - bench['XLK'], 2) if 'XLK' in bench else None, vs_spy=round(lret - bench['SPY'], 2) if 'SPY' in bench else None, best_name=LABEL.get(top or 'switch'), best_note=f"{mb[top]['pct_after_tax']:+.2f}% since the start" if top else f"26 to 28% a year against {TEST['XLK']}% for XLK. Could be luck, and could lose half", market=(E[-1].get('state') if E else L.get('money', {}).get('market')) or 'DANGER', start_label=L.get('money', {}).get('start_label', '4 Jan, 16:30 Israel') if not T else None, stocks=W.get('priced'), ranked=W.get('kept'), tests=n and int(n[1]), proven=0)
import flow
J = flow.load(); at, feed = flow.places(J); L['jobs'] = flow.public(J); L['places'] = at; L['waits'] = flow.waits(J); L['feeds'] = {k: x for k, x in feed.items() if x and L['agents'].get(k, {}).get('state') == 'work'}
# per robot: what it did, what comes next, how long a task takes and how much of its work was accepted the first time
REC = flow.record(J); ISR = ZoneInfo('Asia/Jerusalem'); NY = ZoneInfo('America/New_York'); HOL = set(re.findall(r'20\d\d-\d\d-\d\d', re.search(r'HOL = \{.*?\}', open(f'{R}/tools/scan.py').read(), re.S)[0]))
NIGHT, PRE, CLOSE = (21, 41), (8, 12), (17, 12); WATCH = tuple((h, 23) for h in (1, 4, 10, 13, 15, 19, 23))   # all shifts, New York time; weekday 0 = Monday
PLAN = dict(manager=[*((w, range(7), 'Check everything and keep the research going') for w in WATCH), (NIGHT, range(7), 'Lead the night shift and check every result'), (PRE, range(5), 'Last check before the open'), (CLOSE, range(5), 'Book the day, then write the next orders')], data=[(NIGHT, range(7), 'Improve the price data and its backup'), (CLOSE, range(5), 'Bring the closing prices and refuse partial data')], news=[(NIGHT, range(7), 'Map the events and risks ahead'), (PRE, range(5), 'Check overnight news and earnings of our stocks'), (CLOSE, range(5), 'Check news and earnings of holdings and new names')], execution=[(NIGHT, range(7), 'Compare real trading costs with our assumption'), (CLOSE, range(5), 'Recompute every trade')], lab=[(NIGHT, range(7), 'Test one parameter of one rule')], researcher=[(NIGHT, range(7), 'Search for a better strategy and test it')], backtest=[(NIGHT, range(7), 'Try to break the latest finding')], coach=[(NIGHT, range(7), 'Compare forecasts with results')], qa=[(NIGHT, range(7), 'Check the page, the shifts and every robot')], redteam=[(NIGHT, range(7), 'Attack the latest conclusions')])   # at night dispatch.py decides who is needed; its task replaces the text here
import dispatch
def nxt(k):
    n = dt.datetime.now(NY); best = []
    for (h, m), D, t in PLAN[k]:
        if (h, m) == NIGHT and k != 'manager':
            c = dispatch.choose(k, J)
            if c['mode'] == 'rest': continue
            t = c['task']
        for i in range(9):
            x = (n + dt.timedelta(i)).replace(hour=h, minute=m, second=0, microsecond=0)
            if x > n and x.weekday() in D and not ((h, m) in (PRE, CLOSE) and str(x.date()) in HOL): best.append((x, t)); break
    return [dict(at=x.astimezone(dt.timezone.utc).isoformat(timespec='seconds'), text=t) for x, t in sorted(best)]
for k, a in L['agents'].items():
    F = REC.get(k, []); seen = {x['text'] for x in F}; G = [x for x in F if x['secs'] >= 20]
    a['hist'] = sorted(F + [dict(at=e['at'], task=e.get('task', ''), text=e['text'], secs=e.get('secs')) for e in L['log'] if e['who'] == k and e['text'] not in seen], key=lambda x: x['at'].replace('Z', '+00:00'), reverse=True)[:8]
    a['plan'] = nxt(k); T_ = [x['secs'] for x in a['hist'] if x.get('secs') and x['secs'] >= 20]; a['avg'] = round(sum(T_) / len(T_)) if T_ else None; O_ = [x['ok'] for x in F if x['ok'] is not None]; a['tasks'] = len(O_); a['first'] = sum(O_)
    a['waiting'] = [j['title'] for j in J if flow.waiting(flow.view(j), k) is not None]
nx = dt.datetime.fromisoformat(L['agents']['manager']['plan'][0]['at']).astimezone(ZoneInfo('Asia/Jerusalem')); L['next'] = f'{nx:%a} {nx.day} {nx:%b, %H:%M} Israel'   # always the earliest shift
L['updated'] = now; L.pop('money_title', None)
L['books'] = [dict(name=LABEL.get(k, k), pct=round((liq[k] / sum(P['start_capital'][s] for s in P['books'][k]) - 1) * 100, 2), test=TEST.get(k), value=round(mb.get(k, {}).get('value', sum(P['start_capital'][s] for s in P['books'][k])) - max(0, mb.get(k, {}).get('tax_due', 0)))) for k in P['books']] + [dict(name=k, pct=bench.get(k, 0), test=TEST.get(k), ref=1) for k in (['XLK', 'SPY'] if bench else ['XLK'])]
L['money_note'] = f"Virtual money only. $100,000 per portfolio, as if sold and taxed at the last close. Closing prices of {M['asof']}." + ('' if T else ' No trade is filled yet: all orders wait for the first open.') + ' Backtest: yearly return 2016-2026 after costs and tax. Companies that disappeared are missing, so it is 0 to 5 points a year too high. Worst fall in the test, before the 50% stop: XLK 34%, Switch 48%, both weekly strategies 58%, Monthly 67%, Daily 83%, Breakout 84%.'
json.dump(L, open(f, 'w'), ensure_ascii=False, indent=1); open(f'{R}/village/live.js', 'w').write('export default ' + json.dumps(L, ensure_ascii=False, separators=(',', ':')))   # shipped with the page inside Claude
if '--print' in sys.argv: print(json.dumps(L, ensure_ascii=False))
else: print('village updated', now)
