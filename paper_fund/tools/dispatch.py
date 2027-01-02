"""Who has to work tonight, and on what. Nobody runs without a reason. Usage:
  dispatch.py                                   the list for this night shift
  dispatch.py watch                             the list for a shift between the big ones: every need, and one improvement
  dispatch.py add WHO VALUE "task" "why"        new improvement item (value 1-3), from a report or from the robot itself
  dispatch.py did KEY                           a fixed check was started (news, qa-week, data-month, redteam-week), so it is not asked for again
  dispatch.py wait ID "why"                     blocked from outside: stays open, not offered; wait ID "" frees it
  dispatch.py done ID "result"                  close an item (also a negative result)
Order for each robot: 1 need = something happened that only it can handle; 2 self = its own work was returned too often, so it improves its method; 3 improve = the most valuable open item of research/backlog.json;
4 propose = no item is left, so it suggests its next improvement (at most once in 7 days; the researcher every night, it always searches); 5 rest. A robot is never sent twice for the same event: an event counts only if it is newer than the robot's last delivery."""
import sys, os, json, re, subprocess, datetime as dt
from zoneinfo import ZoneInfo
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/tools'); FN = R + '/research/backlog.json'
import flow
WHO = ('researcher', 'lab', 'backtest', 'data', 'news', 'execution', 'coach', 'redteam', 'qa')
read = lambda f, d: json.load(open(R + '/' + f)) if os.path.exists(R + '/' + f) else d
backlog = lambda: read('research/backlog.json', [])
stamp = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
def changed(*paths):
    o = subprocess.run(['git', 'log', '-1', '--format=%cI', '--', *paths], cwd=R, capture_output=True, text=True).stdout.strip(); return stamp(o) if o else None
HOL = set(re.findall(r'20\d\d-\d\d-\d\d', re.search(r'HOL = \{.*?\}', open(R + '/tools/scan.py').read(), re.S)[0])); NOW = lambda: dt.datetime.now(dt.timezone.utc)   # tests replace NOW
NY = ZoneInfo('America/New_York'); CK = R + '/research/checks.json'   # the last date of every fixed check, written by `dispatch.py did KEY`
def need(k, J, last):
    P = read('portfolio.json', {}); ny = NOW().astimezone(NY); today = str(ny.date()); did = read('research/checks.json', {}); day = lambda d: dt.datetime.fromisoformat(d + 'T16:00').replace(tzinfo=NY)
    for j in J:
        v = flow.view(j)
        if v['done']: continue
        if flow.waiting(v, k) is not None: return 'Results are waiting for it: ' + j['title'], ''
        e = j['events'][-1]
        if v['at'](k, 'work') is not None and (e['act'] == 'back' or (NOW() - stamp(e['at'])).total_seconds() > 3 * 3600): return 'Unfinished work, take it up again: ' + j['title'], ''   # returned to it, or the shift died in the middle
    T = P.get('trades', [])
    if k == 'execution':
        n = [t for t in T if last is None or day(t['date']) > last]
        if n: return f'{len(n)} new trades to recompute', ''
    if k == 'coach':
        n = [t for t in T if t['side'] == 'SELL' and (last is None or day(t['date']) > last)]
        if n: return f'{len(n)} finished trades to compare with their forecasts', ''
    if k == 'news' and ny.hour >= 20 and (P.get('orders') or T) and did.get('news') != today:
        x = ny.date() + dt.timedelta(1)
        if x.weekday() < 5 and str(x) not in HOL: return 'The market opens tomorrow: check news and earnings of our stocks', 'news'
    if k == 'backtest':
        c = changed('research/*.py')
        if c and last and c > last: return 'Test code changed since its last check', ''
    if k == 'qa':
        c = changed('tools', 'village/index.html', 'village/scene.js', 'village/robot.js')
        if c and (last is None or c > last): return 'Tools or the page changed since its last check', ''
        if ny.weekday() == 5 and did.get('qa-week') != today: return 'Weekly check of all robots and shifts', 'qa-week'
    if k == 'data' and did.get('data-month', '')[:7] != today[:7]: return 'Monthly check of the whole price history', 'data-month'
    if k == 'redteam' and ny.weekday() == 4 and ny.hour >= 20 and did.get('redteam-week') != today: return 'Attack the weekly conclusions', 'redteam-week'
def choose(k, J=None):
    J = flow.load() if J is None else J; H = flow.record(J).get(k, []); last = max((stamp(h['at']) for h in H), default=None); n = need(k, J, last)
    if n: return dict(who=k, mode='need', task=n[0], why='event' + (f', then: dispatch.py did {n[1]}' if n[1] else ''))
    o = [h['ok'] for h in H if h['ok'] is not None][-6:]; B = [b for b in backlog() if b['who'] == k]
    if len(o) >= 3 and sum(o) / len(o) < .7 and not any(b['why'] == 'self' and (NOW() - stamp(b['made'])).days < 14 for b in B): return dict(who=k, mode='self', task='Find why its work was returned and improve its own method', why='self')
    B = sorted((b for b in B if not b.get('done') and not b.get('wait')), key=lambda b: (-b['value'], b['made']))
    if B: return dict(who=k, mode='improve', task=B[0]['task'], why=B[0]['why'], id=B[0]['id'])
    p = max((stamp(b['made']) for b in backlog() if b['who'] == k), default=None)
    if k == 'researcher' or p is None or (NOW() - p).days >= 7: return dict(who=k, mode='propose', task='Look for the next improvement in its field', why='its list is empty')
    return dict(who=k, mode='rest', task='', why='nothing needs it')
def main(a):
    B = backlog(); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    if a[:1] == ['add']: assert a[1] in WHO and a[2] in '123' and all(ord(c) < 0x590 for c in a[3] + a[4]), 'who, value 1-3, English text'; B.append(dict(id=f'I{len(B) + 1:03}', who=a[1], value=int(a[2]), task=a[3], why=a[4], made=now))
    elif a[:1] == ['did']: d = read('research/checks.json', {}); assert a[1] in ('news', 'qa-week', 'data-month', 'redteam-week'), a[1]; d[a[1]] = str(NOW().astimezone(NY).date()); json.dump(d, open(CK, 'w'), indent=1); return print('noted')
    elif a[:1] == ['done']: b = next(b for b in B if b['id'] == a[1] and not b.get('done')); b.update(done=now, result=a[2])
    elif a[:1] == ['wait']: b = next(b for b in B if b['id'] == a[1] and not b.get('done')); b.update(wait=a[2])   # blocked from outside: kept open, not offered; wait ID "" frees it
    elif a[:1] == ['watch']:   # between the big shifts: everyone with a need, and always one more robot with the most valuable improvement, the longest idle first
        J = flow.load(); R_ = flow.record(J); C = [choose(k, J) for k in WHO]; val = {b['id']: b['value'] for b in B}; idle = lambda k: max((h['at'] for h in R_.get(k, [])), default=''); more = sorted((c for c in C if c['mode'] not in ('need', 'rest')), key=lambda c: (-val.get(c.get('id'), 2), idle(c['who'])))[:1]
        for c in [c for c in C if c['mode'] == 'need'] + more: print(f"{c['who']:10} {c['mode']:8} {c.get('id', ''):5} {c['task']}" + (f"  ({c['why']})" if c['why'] else ''))
        return
    else:
        for k in WHO: c = choose(k); print(f"{k:10} {c['mode']:8} {c.get('id', ''):5} {c['task']}" + (f"  ({c['why']})" if c['why'] else ''))
        return
    json.dump(B, open(FN, 'w'), indent=1, ensure_ascii=False); print(B[-1]['id'] if a[0] == 'add' else 'closed')
if __name__ == '__main__': main(sys.argv[1:])
