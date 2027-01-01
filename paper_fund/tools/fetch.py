"""Universe + daily bars from free sources. Usage: fetch.py OUTDIR  (~1 min)
1. nasdaqtrader.com symbol file -> every listed non-ETF, non-test common share/ADR
2. Yahoo spark -> last-session price x volume for all of them -> keep the 1,900 largest
3. Yahoo chart -> 2 years of daily bars for those [date, open, high, low, close, volume, adjclose]; prices split-adjusted, only adjclose also dividend-adjusted
scan.py then ranks the real top 600 by 63-day average dollar volume."""
import sys, os, json, re, time, random, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests
OUT = sys.argv[1]; KEEP = 1900; EXTRA = ['SPY', 'XLK', 'QQQ', '^VIX']
_P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'portfolio.json')))
OURS = {t['ticker'] for t in _P['trades']} | {o['ticker'] for o in _P['orders']}   # holdings are fetched even if illiquid
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
Y = 'https://query1.finance.yahoo.com'
DROP = re.compile(r'\bwarrants?\b|\brights?\b|\bunits?\b|\bpreferred\b|\bpreference\b|\bnotes?\b|\bdebentures?\b|depositary shares? (each )?representing .*(prefer|series)|%|\bfund\b|trust certificates|\bacquisition\b', re.I); ALLOW = {'ITUB', 'PFBC'}   # whole words only: "United", "Community", "Wright" are companies
fails = {}

def get(url, n=4, **kw):
    code = None
    for i in range(n):
        try:
            r = requests.get(url, headers=UA, timeout=12, **kw); code = r.status_code
            if code == 200: return r
            if code in (400, 404): break
        except requests.RequestException as e: code = type(e).__name__
        time.sleep(min(6, 2 ** i) * random.uniform(.7, 1.3))
    fails[code] = fails.get(code, 0) + 1

def spark(chunk):
    r = get(f'{Y}/v7/finance/spark', params=dict(symbols=','.join(chunk), range='1d', interval='1d'))
    out = {}
    for x in (r.json()['spark']['result'] or []) if r else []:
        m = x['response'][0]['meta']
        if m.get('instrumentType') == 'EQUITY' and m.get('regularMarketPrice') and m.get('regularMarketVolume'):
            out[x['symbol']] = m['regularMarketPrice'] * m['regularMarketVolume']
    return out

def bars(t):
    r = get(f'{Y}/v8/finance/chart/{t.replace("^", "%5E")}', params=dict(range='2y', interval='1d'))
    if r is None: return t, None
    try:
        x = r.json()['chart']['result'][0]; q = x['indicators']['quote'][0]; off = x['meta']['gmtoffset']
        return t, [[dt.datetime.fromtimestamp(s + off, dt.timezone.utc).strftime('%Y-%m-%d'), *v]
                   for s, *v in zip(x['timestamp'], q['open'], q['high'], q['low'], q['close'], q['volume'], x['indicators']['adjclose'][0]['adjclose']) if None not in v]
    except (KeyError, TypeError, IndexError): return t, None

t0 = time.time()
names = {}
for line in get('https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt').text.splitlines()[1:-1]:
    f = line.split('|')
    if f[5] == 'N' and f[7] == 'N' and (f[1] in ALLOW or not DROP.search(f[2])) and re.fullmatch(r'[A-Z]+(\.[A-Z])?', f[1]):
        names[f[1].replace('.', '-')] = f[2]
syms = list(names); dv = {}
with ThreadPoolExecutor(8) as ex:
    for o in ex.map(spark, [syms[i:i + 20] for i in range(0, len(syms), 20)]): dv.update(o)
top = sorted(dv, key=lambda t: -dv[t])[:KEEP]
print(f'listed {len(syms)}, priced {len(dv)}, kept {len(top)}, cutoff ${dv[top[-1]]/1e6:.0f}M, {time.time()-t0:.0f}s, fails {fails}', flush=True)
with ThreadPoolExecutor(10) as ex: b = dict(ex.map(bars, list(dict.fromkeys(top + EXTRA + sorted(OURS)))))
miss = [t for t, v in b.items() if not v]
json.dump({t: v for t, v in b.items() if v}, open(OUT + '/bars.json', 'w'))
json.dump({t: names[t] for t in top}, open(OUT + '/names.json', 'w'))
print(f'bars {len(b)-len(miss)}, missing {len(miss)} {miss[:30]}, {time.time()-t0:.0f}s, fails {fails}')
