"""Who works for whom. Every job moves through fixed stations; the next robot starts only from what the previous one handed over. Ledger: flow.json (only grows). The village shows it live.
  flow.py open KIND "title" [--who researcher]          first station starts
  flow.py send ID WHO "result" --evidence "file or command" [--secs N]   (N = the run time the agent tool reports) WHO carries the result to the next station and waits there
  flow.py accept ID WHO "what I do with it"             the receiver takes it and starts; the carriers go home
  flow.py back ID WHO "what is wrong"                   the receiver returns it one station; the third return closes the job as rejected
  flow.py close ID WHO adopted|rejected|done "outcome"  last station only
  flow.py inbox WHO | status | check                    what waits for me | open jobs | exit 1 when something is stuck
Stations in one set work in parallel. Nobody can skip a station or approve their own work, and nothing moves without evidence."""
import sys, os, json, subprocess, tempfile, fcntl, datetime as dt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); FN = R + '/flow.json'
PIPE = dict(
    close=[['data'], ['execution', 'news'], ['manager'], ['qa']],                 # every trading day: prices -> fills and news -> orders -> control
    ready=[['data', 'news', 'execution', 'coach'], ['manager'], ['qa']],          # before a new week or after a big change
    idea=[['?'], ['backtest'], ['redteam'], ['manager']],                         # researcher or lab -> try to break it -> attack the conclusion -> decide
    review=[['coach'], ['redteam'], ['manager']],                                 # are the live rules still behaving like their tests
    agent=[['?'], ['redteam'], ['qa'], ['manager']],                              # a robot proposes a new robot -> attack the need -> trial on known cases -> decide
    finding=[['?'], ['manager']],                                                 # a robot improved or measured something in its own field -> decide what changes
    fault=[['?'], ['manager'], ['?']])                                            # finder -> fix -> the finder confirms the fix
_ALL = ('data', 'news', 'execution', 'coach', 'backtest', 'redteam', 'qa', 'lab', 'researcher')
OPEN = dict(finding=_ALL, idea=('researcher', 'lab'), agent=_ALL, fault=('data', 'news', 'execution', 'coach', 'backtest', 'redteam', 'qa', 'lab', 'researcher'))
# what each robot reads while it works, apart from the hand-over itself
FEED = dict(data=None, execution='data', news='manager', researcher='coach', lab='data', backtest='data', redteam='backtest', coach='execution', qa='execution', manager='redteam')
LIMIT = 26   # hours a job may stand still

def load(): return json.load(open(FN)) if os.path.exists(FN) else []
def steps(j): return [[j['who'] if w == '?' else w for w in s] for s in PIPE[j['kind']]]
def view(j):
    """State of every station, derived from the events alone. st[n, w]: work | sent; took[n, w]: number of the last event w has seen."""
    S = steps(j); st = {(0, w): 'work' for w in S[0]}; sent = {}; took = {}; backs = 0; done = None
    at = lambda w, want: next((n for n in range(len(S)) if w in S[n] and st.get((n, w)) == want), None)
    for k, e in enumerate(j['events'][1:], 1):
        a, w = e['act'], e['who']
        if a == 'send': n = at(w, 'work'); st[n, w] = 'sent'; sent[n, w] = k
        elif a == 'accept': n = e['n']; st[n, w] = 'work'; took[n, w] = k
        elif a == 'back':
            n = at(w, 'work'); backs += 1
            for x in S[n]: st.pop((n, x), None); took.pop((n, x), None)
            for x in e['to'].split(','): st[n - 1, x] = 'work'; sent.pop((n - 1, x), None)
        elif a == 'close': done = e['to']
    return dict(S=S, st=st, sent=sent, took=took, backs=backs, done=done, at=at)
def arrivals(v, n, w): return [x for x in v['S'][n - 1] if v['sent'].get((n - 1, x), -1) > v['took'].get((n, w), 0)] if n else []   # results at w's door that w has not taken
def waiting(v, w): return None if v['done'] else next((n for n in range(1, len(v['S'])) if w in v['S'][n] and v['st'].get((n, w)) != 'sent' and arrivals(v, n, w)), None)
def complete(v, n): return n == 0 or all(v['st'].get((n - 1, x)) == 'sent' for x in v['S'][n - 1])
def places(J):
    """Where each robot really is: at the receiver's door while its result waits there, otherwise at home. Robots on different jobs, or in one set, are independent of each other."""
    at, feed = {}, {}
    for j in J:
        v = view(j)
        if v['done']: continue
        for (n, w), s in v['st'].items():
            if s == 'sent' and n + 1 < len(v['S']): at.update({w: x for x in v['S'][n + 1] if x != w and w in arrivals(v, n + 1, x)})
            elif s == 'work': feed[w] = next((x for x in v['S'][n - 1] if x != w), None) if n else FEED[w]
    return at, feed
def public(J):
    out = []
    for j in J:
        v = view(j); rows = [dict(who=w, n=n, s='done' if v['done'] or v['st'].get((n, w)) == 'sent' else v['st'].get((n, w)) or ('wait' if arrivals(v, n, w) else 'todo')) for n, s in enumerate(v['S']) for w in s]
        L = j['events'][-1]; out.append(dict(id=j['id'], kind=j['kind'], title=j['title'], steps=rows, at=L['at'], last=L['text'], by=L['who'], done=v['done']))
    return [x for x in out if not x['done']] + [x for x in out if x['done']][-4:][::-1]

def waits(J):
    """Robots that handed something over, have no other work, and wait for an answer: {robot: who holds the job now}."""
    busy, out = set(), {}
    for j in J:
        v = view(j)
        if v['done']: continue
        busy |= {w for (n, w), s in v['st'].items() if s == 'work'}; n = max((n for (n, w), s in v['st'].items() if s == 'work'), default=None)
        if n is None: n = max(n for (n, w), s in v['st'].items() if s == 'sent') + 1
        for (m, w), s in v['st'].items():
            if s == 'sent': out[w] = next((x for x in v['S'][n] if x != w), None)
    return {w: x for w, x in out.items() if x and w not in busy}

def record(J):
    """What each robot did, newest first. ok: True = the receiver took it and did not return it, False = returned, None = no answer yet, or the robot closed the job itself."""
    out = {}; sec = lambda a, b: (dt.datetime.fromisoformat(b.replace('Z', '+00:00')) - dt.datetime.fromisoformat(a.replace('Z', '+00:00'))).total_seconds()
    for j in J:
        S = steps(j); began = {w: j['events'][0]['at'] for w in S[0]}; what = {w: j['title'] for w in began}
        def mark(names, ok):
            for x in names:
                for z in reversed(out.get(x, [])):
                    if z['job'] == j['id'] and z['act'] == 'send': z['ok'] = ok; break
        for e in j['events'][1:]:
            w = e['who']
            if e['act'] == 'accept': began[w] = e['at']; what[w] = e['text']; mark(S[e['n'] - 1], True)
            else:
                t0 = began.pop(w, e['at']); out.setdefault(w, []).append(dict(at=e['at'], task=what.get(w, j['title']), text=('Returned it: ' if e['act'] == 'back' else '') + e['text'], secs=e.get('secs') or round(sec(t0, e['at'])), job=j['id'], act=e['act'], ok=None))
                if e['act'] == 'back':
                    mark(e['to'].split(','), False)
                    for x in e['to'].split(','): began[x] = e['at']; what[x] = 'Fixing: ' + e['text']
    return out

def main(a):
    if a[:1] and a[0] not in ('inbox', 'status', 'check'): global _LOCK; _LOCK = open(tempfile.gettempdir() + '/paper_fund_flow.lock', 'w'); fcntl.flock(_LOCK, fcntl.LOCK_EX)   # two robots may report at the same moment
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'); J = load(); cmd = a[0]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    if cmd == 'inbox':
        n = 0
        for j in J:
            v = view(j)
            if not v['done'] and (waiting(v, a[1]) is not None or v['at'](a[1], 'work') is not None):
                n += 1; print(f"{j['id']} [{j['kind']}] {j['title']} - {'new results are waiting for you' if waiting(v, a[1]) is not None else 'you are working on it'}")
                for e in j['events']: print(f"   {e['at']} {e['who']} {e['act']}{' -> ' + e['to'] if e.get('to') else ''}: {e['text']}" + (f" | evidence: {e['evidence']}" if e.get('evidence') else ''))
        return print('inbox is empty') if not n else None
    if cmd in ('status', 'check'):
        bad = 0
        for j in J:
            v = view(j)
            if v['done']: continue
            h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(j['events'][-1]['at'])).total_seconds() / 3600; late = h > LIMIT; bad += late
            print(('STUCK ' if late else '') + f"{j['id']} {j['title']}: {', '.join(f"{w} {s}" for (n, w), s in v['st'].items())} {h:.1f}h")
        if cmd == 'check': sys.exit(bool(bad))
        return
    for x in a: assert all(ord(c) < 0x590 or ord(c) > 0x5ff for c in x), 'English only: the village shows this'
    vil = []
    if cmd == 'open':
        k, title = a[1], a[2]; who = opt('--who'); assert k in PIPE, k; assert (who in OPEN[k]) if k in OPEN else who is None, f'{k}: --who must be one of {OPEN.get(k)}'
        j = dict(id=f'W{len(J) + 1:03}', kind=k, title=title, who=who, events=[dict(at=now, who=who or 'manager', act='open', text=title)]); J.append(j)
        for w in steps(j)[0]: vil.append(f'{w}=work:{opt("--task") or title}')
    else:
        j = next(x for x in J if x['id'] == a[1]); w, t = a[2], a[3]; v = view(j); S = v['S']; assert not v['done'], 'the job is closed'; to = ev = None; n = v['at'](w, 'work')
        if cmd == 'accept':
            n = waiting(v, w); assert n is not None, f'nothing is waiting for {w}'; vil.append(f'{w}=work:{t}')
            for x in arrivals(v, n, w): vil.append(f"{x}=rest:{next(e['text'] for e in reversed(j['events']) if e['who'] == x and e['act'] == 'send')}")
        else:
            assert n is not None, f'{w} is not working on {j["id"]}'; assert complete(v, n) and not arrivals(v, n, w), 'not every result has arrived and been taken yet'
            if cmd == 'send':
                ev = opt('--evidence'); assert ev, 'nothing moves without evidence'; assert n + 1 < len(S), 'last station: use close'; to = ','.join(S[n + 1]); vil += [f'{w}=rest:{t}', '--log', *(f'{w}>{x}:{t}' for x in S[n + 1][:1])]
            elif cmd == 'back':
                assert n > 0, 'nobody to return it to'; to = opt('--to') or ','.join(S[n - 1]); assert set(to.split(',')) <= set(S[n - 1]); vil += [f'{w}=rest:Returned it: {t}', *(f'{x}=work:Fixing: {t}' for x in to.split(',')), '--log', f"{w}>{to.split(',')[0]}:Returned: {t}"]
            elif cmd == 'close':
                to, t = a[3], a[4]; assert to in ('adopted', 'rejected', 'done'); assert n == len(S) - 1 or to == 'rejected' and n > 0, f'only the last station can close: {S[-1]}'; vil += [f'{w}=rest:{t}', '--log', f'{w}:{t}']
            else: sys.exit(__doc__)
        j['events'].append(dict(at=now, who=w, act=cmd, n=n, text=t, **({'to': to} if to else {}), **({'evidence': ev} if ev else {}), **({'secs': int(opt('--secs'))} if opt('--secs') else {})))
        if cmd == 'back' and v['backs'] == 2: j['events'].append(dict(at=now, who=w, act='close', n=n, to='rejected', text='Rejected after three returns'))
    json.dump(J, open(FN + '.tmp', 'w'), indent=1, ensure_ascii=False); os.replace(FN + '.tmp', FN); print(j['id'], view(j)['st'], file=sys.stderr)
    # A robot that handed over one job but already works on another stays at work: the handover must not put it to rest.
    for x in [v for v in vil if '=rest:' in v]:
        k = x.split('=')[0]; o = next((y for y in reversed(J) if not (z := view(y))['done'] and z['at'](k, 'work') is not None), None)
        if o: vil[vil.index(x)] = f"{k}=work:{o['title']}"
    subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/village.py', *vil], check=True)
if __name__ == '__main__': main(sys.argv[1:])
