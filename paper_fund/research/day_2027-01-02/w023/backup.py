"""Second price source (TradingView public screener, no key, 15 min delayed). backup(tickers, day, base) -> (rows, dropped)
rows = {ticker: [date, open, high, low, close, volume, adjclose]}, same as bars() in fetch.py, for ONE session.
base = last good Yahoo bars {ticker: rows}, ending on the session before `day`. Raises RuntimeError when nothing may be used."""
import time, datetime as dt, requests
from zoneinfo import ZoneInfo
NY = ZoneInfo('America/New_York'); F = ('open', 'high', 'low', 'close', 'volume')
C = ['name', 'time', 'time[1]', *F, *(f + '[1]' for f in F)]
def _ask(where, body):
    r = requests.post(f'https://scanner.tradingview.com/{where}/scan', json=body | {'columns': C}, headers={'User-Agent': 'Mozilla/5.0'}, timeout=20)
    if r.status_code != 200: raise RuntimeError(f'backup source answered {r.status_code}: stop')
    return [dict(zip(C, x['d'])) for x in r.json()['data']]
def backup(tickers, day, base, must=('SPY', 'XLK', '^VIX'), now=None, ask=_ask):
    now = now or dt.datetime.now(NY)
    if now < dt.datetime.fromisoformat(day + 'T16:30').replace(tzinfo=NY): raise RuntimeError('session not closed for 30 minutes yet')
    prev = base['SPY'][-1][0]; got = {}; rows = {}; drop = {}; stocks = [t for t in tickers if t[0] != '^']
    if prev >= day: raise RuntimeError(f'base already ends {prev}')
    for i in range(0, len(stocks), 500):
        part = [t.replace('-', '.') for t in stocks[i:i + 500]]
        for x in ask('america', {'markets': ['america'], 'filter': [{'left': 'name', 'operation': 'in_range', 'right': part}], 'range': [0, 1500]}):
            k = x['name'].replace('.', '-'); got[k] = None if k in got else x   # same symbol twice: do not guess
        time.sleep(1.1)
    if '^VIX' in tickers: got['^VIX'] = (ask('global', {'symbols': {'tickers': ['CBOE:VIX']}}) or [None])[0]
    date = lambda s: dt.datetime.fromtimestamp(s, NY).strftime('%Y-%m-%d') if s else None
    for t in tickers:
        x = got.get(t); b = base.get(t)
        if not x or not b: drop[t] = 'no answer' if not x else 'no Yahoo history'; continue
        if t == '^VIX': x['volume'] = x['volume'] or 0; x['volume[1]'] = 0
        v = [x[f] for f in F]; p = [x[f + '[1]'] for f in F]; y = b[-1]
        if date(x['time']) != day: drop[t] = f"bar is {date(x['time'])}"
        elif date(x['time[1]']) != prev or y[0] != prev: drop[t] = 'previous session differs'
        elif None in v or None in p or not 0 < v[2] <= min(v[0], v[3]) <= max(v[0], v[3]) <= v[1] or (v[4] <= 0 and t != '^VIX'): drop[t] = 'bad bar'
        elif any(abs(p[j] - y[j + 1]) > max(.011, .003 * y[j + 1]) for j in (0, 3)): drop[t] = f'previous open/close {p[0]}/{p[3]} against Yahoo {y[1]:.3f}/{y[4]:.3f}: split or adjusted price'
        else: rows[t] = [day, *v, v[3]]
    bad = [t for t in must if t not in rows]
    if bad or len(rows) < .97 * len(tickers): raise RuntimeError(f'backup refused: {len(rows)} of {len(tickers)} usable, needed names missing {bad}: {[drop.get(t) for t in bad]}')
    return rows, drop
