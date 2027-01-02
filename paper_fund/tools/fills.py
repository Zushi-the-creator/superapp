"""Real prices around each of our paper fills, so that the assumed 0.05% cost can be tested. Usage: fills.py   (after the close, same day: one-minute history disappears after some days)
Appends to fills_quotes.csv. cost_bp = how much worse the average price of the first 5 minutes was than the price we booked (plus = we were too optimistic)."""
import os, csv, json, time, datetime as dt, requests
from zoneinfo import ZoneInfo
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); FN = R + '/fills_quotes.csv'; NY = ZoneInfo('America/New_York'); UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def minutes(t, day):
    a = dt.datetime.fromisoformat(day + 'T09:30').replace(tzinfo=NY); r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=int(a.timestamp()), period2=int(a.timestamp()) + 1800, interval='1m'), headers=UA, timeout=15); r.raise_for_status()
    x = r.json()['chart']['result'][0]; q = x['indicators']['quote'][0]; return [(s, *v) for s, *v in zip(x.get('timestamp', []), q.get('open', []), q.get('high', []), q.get('low', []), q.get('close', []), q.get('volume', [])) if None not in v and s >= a.timestamp()]
def row(tr, m):
    f = m[:5]; vol = sum(x[5] for x in f); vw = sum((x[2] + x[3] + x[4]) / 3 * x[5] for x in f) / vol if vol else sum(x[4] for x in f) / len(f); sg = 1 if tr['side'] == 'BUY' else -1
    return [tr['id'], tr['date'], tr['sleeve'], tr['ticker'], tr['side'], tr['price'], *(round(v, 4) for v in m[0][1:5]), m[0][5], round(vw, 4), vol, round((vw / tr['price'] - 1) * 1e4 * sg, 1), dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')]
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
            if new: w.writerow('trade_id,date,sleeve,ticker,side,booked,open_1m,high_1m,low_1m,close_1m,vol_1m,vwap_5m,vol_5m,cost_bp,fetched'.split(','))
            w.writerows(out)
        c = sorted(r[13] for r in out); print(f'{len(out)} fills checked, median extra cost {c[len(c) // 2]:+.1f} bp, worst {c[-1]:+.1f}')
    print('missing:', sorted(set(bad)) if bad else 'none', f'| {len(T) - len(out)} left')
