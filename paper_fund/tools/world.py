"""World stock universe. Usage: world.py OUT.csv [MIN_TURNOVER_USD=2e6]   (~1 min)
Yahoo equity screener, country by country (largest companies first), home exchanges only. Converts to USD, keeps liquid names,
and keeps one listing per company: the one with the largest daily turnover. Turnover = 3-month average volume x last price.
Limits: large foreign companies with a US listing (ADR) count as US; mainland China is over a third of the list and hard for foreigners to trade; Yahoo's own coverage; today's listed companies only, so a backtest on this list has survivorship bias."""
import sys, csv, re, time, json, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests
OUT = sys.argv[1]; MINT = float(sys.argv[2]) if len(sys.argv) > 2 else 2e6; MINCAP = 2e8
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
# region: suffixes of the home exchange(s); '' = no suffix (US)
H = {k: v.split() for k, v in dict(us='-', jp='T', cn='SS SZ', hk='HK', **{'in': 'NS', 'is': 'IC'}, kr='KS KQ', tw='TW TWO', gb='L', de='DE', fr='PA', ch='SW', nl='AS', it='MI', es='MC', se='ST', dk='CO', no='OL', fi='HE', be='BR', at='VI', pt='LS', ie='IR', pl='WA', ca='TO V', au='AX', nz='NZ', br='SA', mx='MX', cl='SN', ar='BA', za='JO', sa='SR', qa='QA', kw='KW', eg='CA', il='TA', tr='IS', gr='AT', sg='SI', my='KL', th='BK', id='JK', cz='PR', hu='BD', ee='TL', lv='RG', lt='VS', ro='RO').items()}
S = requests.Session(); S.headers['User-Agent'] = UA; S.get('https://fc.yahoo.com', timeout=15); CR = S.get('https://query1.finance.yahoo.com/v1/test/getcrumb', timeout=15).text
U = 'https://query1.finance.yahoo.com/v1/finance/screener'; fails = []
FUND = re.compile(r'\b(fund|etf|municipal|income trust|warrants?|preferred)\b', re.I)
def page(r, off):
    q = dict(size=250, offset=off, sortField='intradaymarketcap', sortType='DESC', quoteType='EQUITY', query=dict(operator='AND', operands=[dict(operator='eq', operands=['region', r])]), userId='', userIdType='guid')
    for i in range(4):
        try:
            x = S.post(U, params=dict(crumb=CR, lang='en-US', region='US'), json=q, timeout=25)
            if x.ok: j = x.json()['finance']['result'][0]; return j['quotes'], j['total']
        except (requests.RequestException, KeyError, TypeError, ValueError): pass
        time.sleep(2 ** i)
    fails.append((r, off)); return [], 0
SUB = {'GBp': ('GBP', 100), 'ILA': ('ILS', 100), 'ZAc': ('ZAR', 100), 'KWF': ('KWD', 1000)}; fx = {'USD': 1.0}
def usd(c):
    b, d = SUB.get(c, (c, 1))
    if b not in fx:
        try: m = S.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{b}=X', params=dict(range='5d', interval='1d'), timeout=15).json()['chart']['result'][0]['meta']; fx[b] = 1 / m['regularMarketPrice']
        except Exception: fx[b] = None
    return fx[b] and fx[b] / d, fx[b]
def country(r):
    out = []; off = 0; miss = 0
    while off < 10000 and not (r, off) in fails:
        q, tot = page(r, off); off += 250
        if not q: break
        last = 0
        for z in q:
            s = z['symbol']; suf = s.rsplit('.', 1)[1] if '.' in s else '-'; p, v, mc = z.get('regularMarketPrice'), z.get('averageDailyVolume3Month'), z.get('marketCap'); c = z.get('currency')
            if mc and c: last = mc * (usd(c)[1] or 0)
            if suf not in H[r] or not (p and v and mc and c) or 'OTC' in (z.get('fullExchangeName') or '') or FUND.search(z.get('longName') or z.get('shortName') or ''): continue
            k, kb = usd(c)
            if not k: miss += 1; continue
            if p * v * k >= MINT and mc * kb >= MINCAP: out.append(dict(ticker=s, name=z.get('longName') or z.get('shortName') or s, country=r, exchange=z.get('fullExchangeName'), currency=c, price=p, cap_usd_m=round(mc * kb / 1e6), turnover_usd_m=round(p * v * k / 1e6, 2), chg_52w=z.get('fiftyTwoWeekChangePercent'), asof=dt.datetime.fromtimestamp(z.get('regularMarketTime', 0), dt.timezone.utc).isoformat(timespec='minutes')))
        if last < MINCAP or off >= tot: break
    return r, out, miss
t0 = time.time(); rows = []; by = {}
with ThreadPoolExecutor(8) as ex:
    for r, o, miss in ex.map(country, H): rows += o; by[r] = len(o); miss and print(f'WARNING {r}: {miss} rows without an exchange rate')
name = lambda s: re.sub(r'\b(inc|corp|corporation|co|company|ltd|limited|plc|ag|se|sa|nv|spa|ab|asa|oyj|holdings?|group|class [a-c]|the|adr|n v|s a|s p a|aktiengesellschaft|public|as|a s|incorporated|ord)\b', '', re.sub(r'[^a-z0-9 ]', ' ', s.lower())).split()
best = {}; merged = 0; K = []   # same company = same name key AND (identical full name or market cap within 15%); otherwise both are kept (Compass Group and Compass Inc are two companies)
for x in sorted(rows, key=lambda x: -x['turnover_usd_m']):
    k = ' '.join(name(x['name'])) or x['ticker']; L = best.setdefault(k, [])
    if any(x['name'].lower() == y['name'].lower() or abs(x['cap_usd_m'] / y['cap_usd_m'] - 1) < .15 for y in L): merged += 1; continue
    L.append(x); K.append(x)
w = csv.DictWriter(open(OUT, 'w', newline=''), fieldnames=list(K[0])); w.writeheader(); w.writerows(K)
cnt = {}
for x in K: cnt[x['country']] = cnt.get(x['country'], 0) + 1
print(f'{len(K)} companies from {len(cnt)} countries, {merged} duplicate listings removed, {time.time() - t0:.0f}s; failed pages: {fails or "none"}'); print(json.dumps(cnt))
if not fails: json.dump(dict(asof=dt.date.today().isoformat(), companies=len(K), countries=len(cnt), min_turnover_usd=MINT, min_cap_usd=MINCAP, by_country=dict(sorted(cnt.items(), key=lambda x: -x[1])), source='Yahoo screener'), open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'world.json'), 'w'), indent=1)
