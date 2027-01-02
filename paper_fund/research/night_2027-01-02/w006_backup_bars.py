"""Backup for fetch.py when Yahoo blocks us. Usage: backup_bars.py OUT.json [--names A,B] [--days 30] [--prices F.parquet --div F.parquet] [--vix F.csv]
Without the file options it downloads each file once. Stocks: Hugging Face defeatbeta/yahoo-finance-data (ODC-BY). VIX: CBOE csv, else FRED (close only).
Names absent there (most ETFs): Tiingo, only if TIINGO_API_KEY is set. Any name still missing or stale -> exit 1, file not written."""
import sys, os, json, csv, datetime as dt, requests, pyarrow.parquet as pq
A = sys.argv; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
UA = {'User-Agent': 'paper-fund-backup/1.0'}; here = os.path.dirname(os.path.abspath(__file__))
HF = 'https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/US/'
def get(u, **k):
    r = requests.get(u, headers={**UA, **k.pop('h', {})}, timeout=90, **k); r.raise_for_status(); return r   # one try, no retry on 403/429
def part(k, f):
    p = opt(k)
    if not p: p = os.path.join(here, f); open(p, 'wb').write(get(HF + f).content)
    return p
P = '/home/user/superapp/paper_fund/portfolio.json'
names = opt('--names').split(',') if opt('--names') else sorted({o['ticker'] for o in json.load(open(P))['orders']} | {'SPY', 'XLK'})
since = str(dt.date.today() - dt.timedelta(int(opt('--days', 30)))); out = {}
rows = pq.read_table(part('--prices', 'stock_prices.parquet'), filters=[('symbol', 'in', names), ('report_date', '>=', since)]).to_pylist()
for r in sorted(rows, key=lambda r: r['report_date']):
    out.setdefault(r['symbol'], []).append([r['report_date'], *(float(r[k]) for k in ('open', 'high', 'low', 'close')), r['volume'], float(r['close'])])
for d in pq.read_table(part('--div', 'stock_dividend_events.parquet'), filters=[('symbol', 'in', names), ('report_date', '>=', since)]).to_pylist():
    b = out.get(d['symbol'], []); before = [r for r in b if r[0] < d['report_date']]
    if before and b[-1][0] >= d['report_date']:
        f = 1 - float(d['amount']) / before[-1][4]
        for r in before: r[6] *= f
if os.environ.get('TIINGO_API_KEY'):
    for t in [n for n in names if n not in out]:
        x = get(f'https://api.tiingo.com/tiingo/daily/{t}/prices', params=dict(startDate=since), h={'Authorization': 'Token ' + os.environ['TIINGO_API_KEY']}).json()
        k = 1.0; v = []   # split-adjust raw prices; adjClose covers splits and dividends
        for r in reversed(x):
            v.append([r['date'][:10], r['open']/k, r['high']/k, r['low']/k, r['close']/k, int(r['volume']*k), r['adjClose']]); k *= r.get('splitFactor') or 1
        out[t] = v[::-1]
def vix():
    try: txt = open(opt('--vix')).read() if opt('--vix') else get('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv').text
    except requests.RequestException:
        txt = get('https://fred.stlouisfed.org/graph/fredgraph.csv', params=dict(id='VIXCLS', cosd=since)).text
        return [[d, *[float(c)] * 4, 0, float(c)] for d, c in list(csv.reader(txt.splitlines()))[1:] if c not in ('', '.')]
    v = [[f'{r[0][6:]}-{r[0][:2]}-{r[0][3:5]}', *map(float, r[1:5]), 0, float(r[4])] for r in list(csv.reader(txt.splitlines()))[1:]]
    return [r for r in v if r[0] >= since]
try: out['^VIX'] = vix()
except (requests.RequestException, OSError) as e: print('VIX failed:', type(e).__name__); out['^VIX'] = []
spy = out.get('SPY', [['none']])[-1][0]; want = names + ['^VIX']
bad = [f'{t}: ' + (f'ends {out[t][-1][0]}' if out.get(t) else 'missing') for t in want if not out.get(t) or out[t][-1][0] != spy]
print(f'{len(want) - len(bad)} of {len(want)} names up to SPY session {spy}; problems: {bad[:20]}')
if bad and '--partial' not in A: sys.exit('NOT WRITTEN (use --partial to inspect)')
json.dump(out, open(A[1], 'w'))
