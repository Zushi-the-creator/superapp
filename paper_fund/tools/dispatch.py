"""Who has to work tonight, and on what. Nobody runs without a reason. Usage:
  dispatch.py                                   the list for this night shift
  dispatch.py add WHO VALUE "task" "why"        new improvement item (value 1-3), from a report or from the robot itself
  dispatch.py done ID "result"                  close an item (also a negative result)
Order for each robot: 1 need = something happened that only it can handle; 2 self = its own work was returned too often, so it improves its method; 3 improve = the most valuable open item of research/backlog.json;
4 propose = no item is left, so it suggests its next improvement (at most once in 7 days; the researcher every night, it always searches); 5 rest. A robot is never sent twice for the same event: an event counts only if it is newer than the robot's last delivery."""
import sys, os, json, csv, subprocess, datetime as dt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/tools'); FN = R + '/research/backlog.json'
import flow
WHO = ('researcher', 'lab', 'backtest', 'data', 'news', 'execution', 'coach', 'redteam', 'qa')
read = lambda f, d: json.load(open(R + '/' + f)) if os.path.exists(R + '/' + f) else d
backlog = lambda: read('research/backlog.json', [])
stamp = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
def changed(*paths):
    o = subprocess.run(['git', 'log', '-1', '--format=%cI', '--', *paths], cwd=R, capture_output=True, text=True).stdout.strip(); return stamp(o) if o else None
def need(k, J, last):
    P = read('portfolio.json', {}); ny = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))); day = lambda d: dt.datetime.fromisoformat(d + 'T21:30+00:00')
    for j in J:
        v = flow.view(j)
        if flow.waiting(v, k) is not None: return 'Results are waiting for it: ' + j['title']
    if k == 'execution':
        n = [t for t in P.get('trades', []) if last is None or day(t['date']) > last]
        if n: return f'{len(n)} new trades to recompute'
    if k == 'coach':
        n = [t for t in P.get('trades', []) if t['side'] == 'SELL' and (last is None or day(t['date']) > last)]
        if n: return f'{len(n)} finished trades to compare with their forecasts'
    if k == 'news' and ny.weekday() in (6, 0, 1, 2, 3) and (P.get('orders') or P.get('trades')) and (last is None or (dt.datetime.now(dt.timezone.utc) - last).total_seconds() > 10 * 3600): return 'The market opens tomorrow: check news and earnings of our stocks'
    if k == 'backtest': c = changed('research/*.py'); return 'Test code changed since its last check' if c and last and c > last else None
    if k == 'qa':
        c = changed('tools', 'village/index.html', 'village/scene.js', 'village/robot.js')
        if c and (last is None or c > last): return 'Tools or the page changed since its last check'
        if ny.weekday() == 5: return 'Weekly check of all robots and shifts'
    if k == 'data' and ny.day <= 7 and (last is None or (dt.datetime.now(dt.timezone.utc) - last).days >= 7): return 'Monthly check of the whole price history'
    if k == 'redteam' and ny.weekday() == 4 and (last is None or (dt.datetime.now(dt.timezone.utc) - last).days >= 5): return 'Attack the weekly conclusions'
def choose(k, J=None):
    J = flow.load() if J is None else J; H = flow.record(J).get(k, []); last = max((stamp(h['at']) for h in H), default=None); n = need(k, J, last)
    if n: return dict(who=k, mode='need', task=n, why='event')
    o = [h['ok'] for h in H if h['ok'] is not None][-6:]; B = [b for b in backlog() if b['who'] == k]
    if len(o) >= 3 and sum(o) / len(o) < .7 and not any(b['why'] == 'self' and (dt.datetime.now(dt.timezone.utc) - stamp(b['made'])).days < 14 for b in B): return dict(who=k, mode='self', task='Find why its work was returned and improve its own method', why='self')
    B = sorted((b for b in B if not b.get('done')), key=lambda b: (-b['value'], b['made']))
    if B: return dict(who=k, mode='improve', task=B[0]['task'], why=B[0]['why'], id=B[0]['id'])
    p = max((stamp(b['made']) for b in backlog() if b['who'] == k), default=None)
    if k == 'researcher' or p is None or (dt.datetime.now(dt.timezone.utc) - p).days >= 7: return dict(who=k, mode='propose', task='Look for the next improvement in its field', why='its list is empty')
    return dict(who=k, mode='rest', task='', why='nothing needs it')
def main(a):
    B = backlog(); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    if a[:1] == ['add']: assert a[1] in WHO and a[2] in '123' and all(ord(c) < 0x590 for c in a[3] + a[4]), 'who, value 1-3, English text'; B.append(dict(id=f'I{len(B) + 1:03}', who=a[1], value=int(a[2]), task=a[3], why=a[4], made=now))
    elif a[:1] == ['done']: b = next(b for b in B if b['id'] == a[1] and not b.get('done')); b.update(done=now, result=a[2])
    else:
        for k in WHO: c = choose(k); print(f"{k:10} {c['mode']:8} {c.get('id', ''):5} {c['task']}" + (f"  ({c['why']})" if c['why'] else ''))
        return
    json.dump(B, open(FN, 'w'), indent=1, ensure_ascii=False); print(B[-1]['id'] if a[0] == 'add' else 'closed')
if __name__ == '__main__': main(sys.argv[1:])
