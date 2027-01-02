"""Long history for research. Usage: hist_fetch.py OUTDIR  -> hist.npz (dates, tickers, O, C adjusted for splits+dividends; DV = raw close x volume)
Covers every stock listed TODAY (~5,270), so names that were delisted are missing: survivorship-biased, compare only with random picks from the same data."""
import sys, re, time, random, datetime as dt, numpy as np, requests
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]; P1 = int(dt.datetime(2015, 1, 1).timestamp()); P2 = int(time.time())
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
DROP = re.compile(r'\bwarrants?\b|\brights?\b|\bunits?\b|\bpreferred\b|\bpreference\b|\bnotes?\b|\bdebentures?\b|depositary shares? (each )?representing .*(prefer|series)|%|\bfund\b|trust certificates|\bacquisition\b', re.I); ALLOW = {'ITUB', 'PFBC'}   # whole words only: "United", "Community", "Wright" are companies
def get(u, **k):
    for i in range(4):
        try:
            r = requests.get(u, headers=UA, timeout=20, **k)
            if r.status_code == 200: return r
            if r.status_code in (400, 404): return None
        except requests.RequestException: pass
        time.sleep(2 ** i * random.uniform(.7, 1.3))
def one(t):
    r = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=P1, period2=P2, interval='1d'))
    try:
        x = r.json()['chart']['result'][0]; q = x['indicators']['quote'][0]; a = np.array(x['indicators']['adjclose'][0]['adjclose'], float); assert x['meta'].get('instrumentType') == 'EQUITY' or t in ('SPY', 'XLK')   # no ETNs such as VXX
        o, c, v = (np.array(q[k], float) for k in ('open', 'close', 'volume')); d = (np.array(x['timestamp']) + x['meta']['gmtoffset']) // 86400
        return t, d, np.where((a > 0) & (a < 1e7), o * a / c, np.nan), np.where((a > 0) & (a < 1e7), a, np.nan), c * v
    except Exception: return t, None, None, None, None
L = [l.split('|') for l in get('https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt').text.splitlines()[1:-1]]
T = ['SPY', 'XLK'] + [f[1].replace('.', '-') for f in L if f[5] == 'N' and f[7] == 'N' and (f[1] in ALLOW or not DROP.search(f[2])) and re.fullmatch(r'[A-Z]+(\.[A-Z])?', f[1])]
t0 = time.time(); R = []
with ThreadPoolExecutor(14) as ex:
    for i, x in enumerate(ex.map(one, T)):
        R.append(x)
        if i % 500 == 0: print(i, f'{time.time()-t0:.0f}s', flush=True)
days = R[0][1]; ix = {d: i for i, d in enumerate(days)}; K = [r for r in R if r[1] is not None]
A = [np.full((len(days), len(K)), np.nan, 'f4') for _ in range(3)]
for j, (t, d, *s) in enumerate(K):
    k = np.array([ix.get(z, -1) for z in d]); m = k >= 0
    for a, z in zip(A, s): a[k[m], j] = z[m]
N_ = [r[0] for r in K]   # Yahoo joins the wiped-out Oasis shares to the new company (x258 on 2020-11-20). Two different shares: the old one, a real failure, stays as OAS
if 'CHRD' in N_:
    j = N_.index('CHRD'); old = days < (np.datetime64('2020-11-20') - np.datetime64('1970-01-01')).astype(int)
    A = [np.hstack([a, np.where(old, a[:, j], np.nan)[:, None]]) for a in A]; N_.append('OAS')
    for a in A: a[old, j] = np.nan
RAW = np.full(len(days), np.nan); r0 = get('https://query1.finance.yahoo.com/v8/finance/chart/SPY', params=dict(period1=P1, period2=P2, interval='1d')).json()['chart']['result'][0]
RAW[[ix[z] for z in (np.array(r0['timestamp']) + r0['meta']['gmtoffset']) // 86400]] = np.array(r0['indicators']['quote'][0]['close'], float)
np.savez(OUT + '/hist.npz', dates=np.array(days, 'M8[D]'), tickers=N_, O=A[0], C=A[1], DV=A[2], SPYRAW=RAW)   # SPYRAW: not dividend-adjusted, as the market-state rule requires
print('done', len(K), 'of', len(T), A[0].shape, f'{time.time()-t0:.0f}s')
