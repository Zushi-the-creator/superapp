"""Point-in-time analyst snapshot (Finviz): rating, target, earnings date. Usage: snapshot.py -> snapshots/YYYY-MM-DD.csv   (weekly, ~90 s)
Free history of analyst revisions does not exist, so we record our own. Finviz refuses after ~50 pages: large caps only, one pass, stop at the first refusal."""
import re, json, csv, time, sys, os, requests, datetime as dt
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
sys.exit('PAUSED 2027-01-02: Finviz robots.txt closes its screener to automated reading. A compliant source is being checked (W029); nothing written.')
R = {}; s = tot = 1; dec = json.JSONDecoder()
while s <= tot:
    r = requests.get(f'https://finviz.com/screener.ashx?v=152&f=cap_largeover,ind_stocksonly,sh_avgvol_o500,sh_price_o10&c=1,2,3,4,62,63,65,67,68,69&r={s}', headers=UA, timeout=20)
    if r.status_code != 200: sys.exit(f'page {s}: HTTP {r.status_code}; nothing written, try again tomorrow')
    tot = int(re.search(r'#\d+ / (\d+)', r.text).group(1))
    if tot > 960: sys.exit(f'{tot} names is over the page budget; tighten the filter')
    for m in re.finditer(r'\{"text":\{"ticker":', r.text):
        x = dec.raw_decode(r.text, m.start())[0]; t, n = x['text'], x['numbers']
        R[t['ticker'].replace('.', '-')] = [t['ticker'].replace('.', '-'), t.get('sector'), t.get('industry'), n.get('price'), n.get('recom'), n.get('targetPrice'), (t.get('earningsDate') or '')[:10], n.get('averageVolume')]
    s += 20; time.sleep(1.5)
if len(R) < tot * .98: sys.exit(f'parsed {len(R)} of {tot}; nothing written')
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'snapshots'); os.makedirs(d, exist_ok=True)
with open(f'{d}/{dt.date.today()}.csv', 'w', newline='') as h:
    w = csv.writer(h, lineterminator='\n'); w.writerow('ticker sector industry price recom target earnings avgvol'.split()); w.writerows(R[k] for k in sorted(R))
print('saved', len(R), 'of', tot)
