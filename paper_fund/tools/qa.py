"""Quality control of the operation itself: did everyone do their job, and is the next shift safe? Usage: qa.py [DATADIR]   (read-only, ~1 minute; with DATADIR also runs the engine tests)
Prints OK / WARN / FAIL lines; exit code 1 on any FAIL. It cannot see the schedules: compare those with list_triggers by hand."""
import sys, os, re, json, csv, glob, subprocess, hashlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
import requests
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T); G = os.path.dirname(R); BR = 'claude/stoic-knuth-mfqs78'; bad = 0
HOL = set(re.findall(r'20\d\d-\d\d-\d\d', re.search(r'HOL = \{.*?\}', open(T + '/scan.py').read(), re.S)[0])); j = lambda f: json.load(open(f'{R}/{f}')); git = lambda *a: subprocess.run(['git', '-C', G, *a], capture_output=True, text=True).stdout
def say(s, m):
    global bad; bad += s == 'FAIL'; print(f'{s:4} {m}')
def chk(c, ok, no, s='FAIL'): say('OK', ok) if c else say(s, no)
now = dt.datetime.now(ZoneInfo('America/New_York')); utc = dt.datetime.now(dt.timezone.utc); age = lambda t: (utc - dt.datetime.fromisoformat(t.replace('Z', '+00:00'))).total_seconds() / 86400
d = now.date() if now.hour >= 19 else now.date() - dt.timedelta(1)          # the 17:12 run must be finished by 19:00
while d.weekday() > 4 or str(d) in HOL: d -= dt.timedelta(1)
P = j('portfolio.json')
if now.hour >= 16 and P['last_mark']['asof'] == str(now.date()): d = now.date()   # the close already ran today
last = str(d); F = j('forecasts.json'); L = j('village/live.json')
# 1. shifts
chk(P['last_mark']['asof'] == last, f'daily close is up to date ({last})', f"daily close did not run: marked {P['last_mark']['asof']}, last session {last}")
S = [r['signal_date'] for r in csv.DictReader(open(R + '/shadow_picks.csv'))]; chk(max(S) == last, 'shadow lab up to date', f'shadow lab stops at {max(S)}')
if P['trades']: E = [r['date'] for r in csv.DictReader(open(R + '/equity.csv'))]; chk(E[-1] == last and len(E) == len(set(E)), 'equity.csv up to date', f'equity.csv ends at {E[-1]} or repeats a date')
sn = sorted(glob.glob(R + '/snapshots/*.csv')); PAU = 'PAUSED' in open(R + '/tools/snapshot.py').read(); PAU and say('WARN', 'analyst snapshot is paused, last ' + (sn[-1][-14:-4] if sn else 'never')); PAU or chk(sn and (utc.date() - dt.date.fromisoformat(sn[-1][-14:-4])).days <= 8 and len(open(sn[-1]).readlines()) > 500, f'analyst snapshot is fresh ({len(sn)} saved)', 'weekly analyst snapshot is missing: this history cannot be rebuilt later')
# 2. agents
A = {os.path.basename(f)[:-3]: open(f).read() for f in glob.glob(G + '/.claude/agents/fund-*.md')}; RT = open(R + '/ROUTINE.md').read()
for n, s in A.items():
    if not re.match(rf'---\nname: {n}\ndescription: .+\ntools: .+\n---\n', s) or 'READ-ONLY' not in s or n not in RT: say('FAIL', f'{n}: broken header, no read-only limit, or not in ROUTINE.md')
chk(len(A) == 9 and len(L['agents']) == 10, '9 agent files, 10 robots', f'{len(A)} agent files and {len(L["agents"])} robots, expected 9 and 10')
SJ = j('village/stocks.json'); want = sorted([(o['sleeve'] if o['sleeve'] not in ('core', 'main', 'lab') else 'mix', o['ticker']) for o in P['orders'] if o['side'] == 'BUY']); got = sorted((b['key'], r['t']) for b in SJ['books'] for r in b['rows'] if r['s'] == 'buy'); chk(want == got and SJ['asof'] == P['last_mark']['asof'], f'stock screen matches the orders ({len(got)})', 'stock screen differs from the orders: run stocks.py')
fl = subprocess.run([sys.executable, T + '/flow.py', 'check'], capture_output=True, text=True); chk(not fl.returncode, f'no stuck job ({len(fl.stdout.splitlines())} open)', fl.stdout.strip())
for w in P['last_mark'].get('warnings', []): say('WARN', 'engine: ' + w)
for k, a in L['agents'].items():
    if a['state'] == 'work' and age(a['at']) > 3 / 24: say('FAIL', f'{k}: marked as working for {age(a["at"]) * 24:.0f} hours')
    elif age(a.get('done', a['at'])) > 9: say('WARN', f'{k}: nothing delivered for {age(a.get("done", a["at"])):.0f} days')
say('OK', 'last delivery, days: ' + ', '.join(f'{k} {age(a.get("done", a["at"])):.1f}' for k, a in L['agents'].items()))
# 3. orders and ledger
q = [o for o in P['orders'] if o['side'] == 'BUY']; chk(all(o['signal'] == last for o in q), f'{len(q)} buy orders, all from {last}', 'some buy orders are older than the last session', 'WARN')
by = {}; [by.__setitem__(o['sleeve'], by.get(o['sleeve'], 0) + o['budget']) for o in q]; chk(all(v <= P['start_capital'][s] * 3 for s, v in by.items()) and (P['trades'] or all(v <= P['start_capital'][s] for s, v in by.items())), 'order budgets fit the books', f'order budgets are too large: {by}')
chk(len({(o['sleeve'], o['ticker'], o['side']) for o in P['orders']}) == len(P['orders']), 'no duplicate orders', 'duplicate orders')
OD = {(r[0], r[1], r[2]) for r in csv.reader(open(R + '/odds.csv'))}; BK = {s: b for b, S in P['books'].items() for s in S}; no = [o['ticker'] for o in q if o['ticker'] not in ('XLK', 'SPY') and (o['signal'], BK.get(o['sleeve'], o['sleeve']), o['ticker']) not in OD]; chk(not no, 'every waiting stock has a stored chance', f'no stored chance, run odds.py --write before the open: {no[:8]}')
FQ = {r[0] for r in csv.reader(open(R + '/fills_quotes.csv'))} if os.path.exists(R + '/fills_quotes.csv') else set(); mf = [t for t in P['trades'] if t['side'] in ('BUY', 'SELL') and str(t['id']) not in FQ and (utc.date() - dt.date.fromisoformat(t['date'])).days <= 6]; chk(not mf, 'opening prices of recent fills are recorded', f'{len(mf)} recent fills have no opening prices, run fills.py (it can only look back 6 days)', 'WARN')
# 4. history only grows
def grows(f, get):   # every committed version, and the file on disk, must begin with the version before it
    prev = None
    for h in git('log', '--format=%h', '--reverse', '--', f'paper_fund/{f}').split() + [None]:
        t = get(git('show', f'{h}:paper_fund/{f}') if h else open(f'{R}/{f}', encoding='utf8').read())
        if prev is not None and t[:len(prev)] != prev and f'{f}@{h}' not in KNOWN: return f'{f} at {h or "disk"}'
        prev = t
KNOWN = {'audits.md@728ab8e'};   # a section was inserted in the middle, no line was removed
txt = lambda s: s.rstrip(); fc = lambda s: [{k: v for k, v in x.items() if k not in ('result', 'brier', 'void')} for x in json.loads(s)['forecasts']]
H = [x for x in (grows('portfolio.json', lambda s: json.loads(s)['trades']), grows('forecasts.json', fc), *(grows(f, txt) for f in ('journal.md', 'equity.csv', 'shadow_picks.csv', 'vetoes.csv', 'odds.csv', 'fills_quotes.csv') if os.path.exists(f'{R}/{f}')), grows('audits.md', txt), *(grows('flow.json', lambda s, i=i: (json.loads(s)[i:i + 1] or [dict(events=[])])[0]['events']) for i in range(len(j('flow.json'))))) if x] + [f'{f} is missing' for f in git('ls-tree', '-r', '--name-only', 'HEAD', '--', 'paper_fund').split() if f.startswith('paper_fund/') and not os.path.exists(f"{R}/{f[11:]}")]; okh = not H
chk(okh, 'history only grows: trades, forecasts, journal, equity, picks, vetoes', f'history was changed: {H}')
def sessions(a):   # trading sessions after day a, up to the last finished one
    x = dt.date.fromisoformat(a); return sum(1 for i in range(1, (d - x).days + 1) if (y := x + dt.timedelta(i)).weekday() < 5 and str(y) not in HOL)
late = [f for f in F['forecasts'] if 'result' not in f and 'void' not in f and sessions(f['made']) > f['hold'] + 2]; chk(not late, f"{len(F['forecasts'])} forecasts, none overdue", f'{len(late)} forecasts are overdue and not scored')
# 5. saved and visible
net = subprocess.run(['git', '-C', G, 'fetch', '-q', 'origin', BR]).returncode == 0; chk(net, 'GitHub answers', 'GitHub does not answer: cannot tell whether the work is saved'); chk(not git('status', '--porcelain', 'paper_fund', '.claude/agents').strip(), 'all work is committed', 'uncommitted work: it is lost if the container closes', 'WARN')
chk(git('rev-parse', 'HEAD') == git('rev-parse', f'origin/{BR}'), 'everything is pushed', 'local and remote branches differ')
sha = lambda b: hashlib.sha1(b).hexdigest()
try:
    V = 'https://robot-village.vercel.app/'; x = {f: requests.get(V + f, timeout=20) for f in ('', 'scene.js', 'robot.js')}; chk(x[''].ok, 'public page answers', 'public page is down'); chk(all(r.ok for r in x.values()), 'all files of the public page answer', 'a file of the public page is missing: it waits for a deploy', 'WARN')
    chk(all(sha(r.content) == sha(open(f'{R}/village/{f or "index.html"}', 'rb').read()) for f, r in x.items()), 'public page runs the current code', 'public page runs older code than the repository', 'WARN')
    r = requests.get(f'https://raw.githubusercontent.com/Zushi-the-creator/superapp/{BR}/paper_fund/village/live.json', timeout=20).json(); chk(abs(age(r['updated']) - age(L['updated'])) < 1 / 48, 'public data is current', 'public data is behind by more than 30 minutes', 'WARN')
except Exception as e: say('WARN', f'public page not checked: {type(e).__name__}')
chk(not re.search(r'[\w.]+@[\w.]+\.\w+|[\u0590-\u05ff]', json.dumps(L, ensure_ascii=False)), 'public data: no e-mail, no Hebrew', 'public data holds an e-mail or Hebrew')
# 6. engine tests
if len(sys.argv) > 1:
    D = sys.argv[1]; t = ('fund', 'fast', 'shadow', 'edge', 'dispatch')
    with ThreadPoolExecutor(4) as X: res = list(X.map(lambda n: subprocess.run([sys.executable, f'{T}/test_{n}.py', D], capture_output=True, text=True, timeout=300), t))
    for n, r in zip(t, res): chk(r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout, f'engine test {n}', f'engine test {n}: {(r.stderr or r.stdout)[-200:]}')
print('VERDICT:', 'FAIL' if bad else 'PASS'); sys.exit(bool(bad))
