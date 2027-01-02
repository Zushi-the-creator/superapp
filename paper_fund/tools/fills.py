"""Real prices around each of our paper fills, so that the assumed 0.05% cost can be tested. Usage: fills.py   (after the close, same day: one-minute history disappears after some days)
Appends to fills_quotes.csv. cost_bp = how much worse the average price of the first 5 minutes was than the price we booked (plus = we were too optimistic).
Also, in basis points: range_bp = high over low of the first minute (mostly movement, an upper limit for the spread only if both sides traded; decides nothing). avg1_bp = first-minute average against the official open, plus = worse for us (movement, about 90 a fill: 400 fills cannot show 5; decides nothing).
s2_bp2 = squared effective spread from the open, high, low and close of minutes 2-30 (EDGE: Ardia, Guidotti, Kroencke 2024). Negative is normal noise: average the squares, root last. NOT known: the true quoted bid and ask, the spread at 9:30:00, and our share of the auction.
RULE, written 2027-01-02 before the first fill: read once, after the first 20 sessions with daily-book fills. M = mean of the 20 daily means of s2_bp2 (each name once a day), se = their sd / root 20.
  M - 2 se > 100 (half spread surely above 5 bp): the cost of daily becomes half the root of M, rounded up to a whole bp, per side, for later fills only. Otherwise it stays 5. It is never lowered, past trades never change, and the other books stay at 5 (too few days)."""
import os, csv, json, time, math, datetime as dt, numpy as np, requests
from zoneinfo import ZoneInfo
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); FN = R + '/fills_quotes.csv'; NY = ZoneInfo('America/New_York'); UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def minutes(t, day):
    a = dt.datetime.fromisoformat(day + 'T09:30').replace(tzinfo=NY); r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=int(a.timestamp()), period2=int(a.timestamp()) + 1800, interval='1m'), headers=UA, timeout=15); r.raise_for_status()
    x = r.json()['chart']['result'][0]; q = x['indicators']['quote'][0]; return [(s, *v) for s, *v in zip(x.get('timestamp', []), q.get('open', []), q.get('high', []), q.get('low', []), q.get('close', []), q.get('volume', [])) if None not in v and s >= a.timestamp()]
def edge2(m):
    """signed squared spread in bp^2 from rows (time, open, high, low, close, volume); None when it cannot be computed"""
    if len(m) < 20: return None
    o, h, l, c = np.log(np.array([x[1:5] for x in m], float)).T; e = (h + l) / 2; h1, l1, c1, e1 = h[:-1], l[:-1], c[:-1], e[:-1]; o, h, l, c, e = o[1:], h[1:], l[1:], c[1:], e[1:]
    t = (h != l) | (l != c1); po = (t & (o != h)).mean() + (t & (o != l)).mean(); pc = (t & (c1 != h1)).mean() + (t & (c1 != l1)).mean()
    if t.sum() < 2 or not po or not pc: return None
    r1, r2, r3, r4, r5 = e - o, o - e1, e - c1, c1 - e1, o - c1; d1, d3, d5 = (r - r.mean() / t.mean() * t for r in (r1, r3, r5)); a = -4 / po * d1 * r2 - 4 / pc * d3 * r4; b = -4 / po * d1 * r5 - 4 / pc * d5 * r4; v = a.var() + b.var()
    return float((b.var() * a.mean() + a.var() * b.mean()) / v * 1e8) if v else None
def decide(rows):
    """rows of fills_quotes.csv as dicts -> text. Looks at the first 20 sessions only, and not before they are complete"""
    D = {}
    for r in rows:
        if r['sleeve'] == 'daily' and r['s2_bp2'] not in ('', None): D.setdefault(r['date'], {})[r['ticker']] = float(r['s2_bp2'])
    d = sorted(D)[:20]
    if len(d) < 20: return f'daily cost: {len(d)} of 20 sessions, not read yet'
    v = [np.mean(list(D[x].values())) for x in d]; M = np.mean(v); se = np.std(v, ddof=1) / 20 ** .5; new = math.ceil(math.sqrt(M) / 2 - 1e-9) if M - 2 * se > 100 else 5
    return f'daily cost after 20 sessions ({d[-1]}): M {M:.0f} +- {se:.0f} bp^2, half spread {math.sqrt(max(M, 0)) / 2:.1f} bp -> ' + (f'CHANGE to {new} bp a side' if new > 5 else 'STAYS 5 bp a side')
def row(tr, m):
    f = m[:5]; vol = sum(x[5] for x in f); vw = sum((x[2] + x[3] + x[4]) / 3 * x[5] for x in f) / vol if vol else sum(x[4] for x in f) / len(f); sg = 1 if tr['side'] == 'BUY' else -1
    off = tr['price'] / (1 + sg * .0005); o, h, l, c = m[0][1:5]; s2 = edge2([x for x in m if m[0][0] < x[0] < m[0][0] + 1800]); extra = [round((h / l - 1) * 1e4, 1), round(((h + l + c) / 3 / off - 1) * 1e4 * sg, 1), '' if s2 is None else round(s2, 1)]
    return [tr['id'], tr['date'], tr['sleeve'], tr['ticker'], tr['side'], tr['price'], *(round(v, 4) for v in m[0][1:5]), m[0][5], round(vw, 4), vol, round((vw / tr['price'] - 1) * 1e4 * sg, 1), *extra, dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')]
if __name__ == '__main__':
    have = {r[0] for r in csv.reader(open(FN))} if os.path.exists(FN) else set(); lo = str(dt.date.today() - dt.timedelta(6)); T = [t for t in json.load(open(R + '/portfolio.json'))['trades'] if t['side'] in ('BUY', 'SELL') and t['date'] >= lo and str(t['id']) not in have]; C, out, bad = {}, [], []
    for t in T:
        k = t['ticker'], t['date']
        try:
            if k not in C: C[k] = minutes(*k); time.sleep(.3)
            out.append(row(t, C[k])) if C[k] else bad.append(t['ticker'])
        except requests.HTTPError as e:
            if e.response.status_code == 429: print('429: stopped, run again later today'); break
            bad.append(t['ticker'])
        except requests.RequestException: bad.append(t['ticker'])   # what was collected is still saved
    new = not os.path.exists(FN)
    if out:
        with open(FN, 'a', newline='') as h:
            w = csv.writer(h, lineterminator='\n')
            if new: w.writerow('trade_id,date,sleeve,ticker,side,booked,open_1m,high_1m,low_1m,close_1m,vol_1m,vwap_5m,vol_5m,cost_bp,range_bp,avg1_bp,s2_bp2,fetched'.split(','))
            w.writerows(out)
        c = sorted(r[13] for r in out); print(f'{len(out)} fills checked, median extra cost {c[len(c) // 2]:+.1f} bp, worst {c[-1]:+.1f}')
    print('missing:', sorted(set(bad)) if bad else 'none', f'| {len(T) - len(out)} left')
    if os.path.exists(FN): print(decide(csv.DictReader(open(FN))))
