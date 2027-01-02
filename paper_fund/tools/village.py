"""Prepare the robot village's data. Usage: village.py who=work:"task" ... | who=rest:"finding" ... [--log who[>to]:"text" ...] [--next "text"]
Updates village/live.json (books come from portfolio.json) and prints it on one line. Then send it with the artifact tool db_write: op set, path village/live, ifVersion from db_get.
Only write what really happened: no state 'work' without a running task."""
import sys, json, os, datetime as dt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); f = f'{R}/village/live.json'; L = json.load(open(f)) if os.path.exists(f) else dict(agents={}, log=[], research=[]); P = json.load(open(f'{R}/portfolio.json')); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'); mode = ''
KEYS = ('manager', 'researcher', 'backtest', 'news', 'data', 'lab', 'redteam', 'execution', 'coach')
for a in sys.argv[1:]:
    if a in ('--log', '--next'): mode = a; continue
    if mode == '--next': L['next'] = a; mode = ''; continue
    k, t = a.split(':', 1)
    if mode == '--log':
        w, _, to = k.partition('>'); assert w in KEYS and to in KEYS + ('',), k; L['log'] = ([dict(who=w, to=to or 'manager', at=now, text=t, task=L['agents'].get(w, {}).get('task', ''))] + L['log'])[:14]
    else:
        w, s = k.split('='); assert w in KEYS and s in ('work', 'rest', 'alert'), k; o = L['agents'].setdefault(w, {}); o.update(state=s, at=now); o['task' if s == 'work' else 'found'] = t
m = P['last_mark'].get('books', {}); b = P['last_mark'].get('bench_pct', {}); L['updated'] = now
L['books'] = [dict(name=k, pct=round(m.get(k, {}).get('pct_after_tax', 0), 2)) for k in P['books']] + ([dict(name=k, pct=round(v, 2), ref=1) for k, v in b.items()] if b else [])
L['money_title'] = 'תשעה תיקי נייר, תשואה מאז הכניסה' if P['trades'] else 'תשעה תיקי נייר, לפני הקנייה הראשונה'
L['money_note'] = f"כסף וירטואלי בלבד, 100,000 דולר לתיק, אחרי עלויות ומס. מחירי סגירה של {P['last_mark']['asof']}. {len(P['orders'])} פקודות ממתינות."
json.dump(L, open(f, 'w'), ensure_ascii=False, indent=1); print(json.dumps(L, ensure_ascii=False))
