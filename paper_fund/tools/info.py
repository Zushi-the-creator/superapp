"""Per-ticker earnings dates, analyst rating, target, headlines. Usage: info.py T1,T2,..."""
import sys, re, html, requests, time
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime as pd
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def g(u):
    try:
        r = requests.get(u, headers=UA, timeout=15); return r.text if r.ok else f'HTTP{r.status_code}'
    except requests.RequestException as e: return type(e).__name__
# finviz Recom: 1 = buy .. 5 = sell; our scale is 6 minus that
txt = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', h, flags=re.S))))
Q = dict(a.split('=') for a in sys.argv[2:])   # optional better news query, e.g. TXG=10x+Genomics
NOISE = re.compile(r'\b(call|put)\b.*(stock|price)|stock price, news|interactive stock chart|stock forecasts?', re.I)
def one(t):
    o = [f'##### {t}']
    f = txt(g(f'https://finviz.com/quote.ashx?t={t}'))
    for k in (r'Recom [\d.-]+', r'Target Price [\d.-]+', r'Earnings [A-Z][a-z]{2} \d\d (?:AMC|BMO)?', r'(?<!Target )Price [\d.,]+ '):
        m = re.search(k, f); o.append('finviz ' + (m.group(0) if m else k + ' ?'))
    s = txt(g(f'https://stockanalysis.com/stocks/{t.lower()}/'))
    for k in (r'Earnings Date [A-Z][a-z]{2} \d+, \d{4}', r'Analysts? [A-Z][a-z ]{2,10}? ', r'Price Target [\d.,]+ \([^)]*\)', r'Market Cap [\d.]+[BMT]'):
        m = re.search(k, s); o.append('sa ' + (m.group(0) if m else k + ' ?'))
    n = g(f'https://news.google.com/rss/search?q={Q.get(t, t + '+stock')}+when:30d&hl=en-US&gl=US&ceid=US:en')
    n += g(f'https://news.google.com/rss/search?q={Q.get(t, t + "+stock")}+(lawsuit+OR+probe+OR+recall+OR+halt+OR+pause+OR+guidance+OR+breach+OR+offering+OR+acquire+OR+downgrade+OR+investigation)+when:30d&hl=en-US&gl=US&ceid=US:en')   # busy names: 22 headlines cover only days
    it = sorted({(pd(re.search('<pubDate>(.*?)</', i).group(1)), html.unescape(re.search('<title>(.*?)</', i).group(1))) for i in re.findall('<item>.*?</item>', n, re.S) if re.search('<title>(.*?)</', i) and re.search('<pubDate>', i)}, reverse=True)
    it = [x for x in it if not NOISE.search(x[1])]
    BAD = re.compile(r'lawsuit|sue[sd]?\b|probe|investigat|recall|halt|paus|guidance|breach|offering|acquir|takeover|merger|downgrade|fraud|misse[sd]|fail|plunge|tumbl|slide|cut[s]?\b|warn', re.I)
    o += [f'  {d:%m-%d} {h[:150]}' for d, h in it[:12]] + ['  -- negative or deal words, 30 days --'] + [f'  {d:%m-%d} {h[:150]}' for d, h in it if BAD.search(h)][:25]
    return '\n'.join(o)
with ThreadPoolExecutor(3) as ex: print('\n'.join(ex.map(one, sys.argv[1].split(','))))
