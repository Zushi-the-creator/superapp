"""Does the dispatcher wake the right robot, once? No data folder needed. Usage: test_dispatch.py"""
import datetime as dt, dispatch as d, flow
U = dt.timezone.utc; at = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=d.NY).astimezone(U); F = {}; real = d.read
d.read = lambda f, x: F.get(f, x) if f in ('research/checks.json', 'portfolio.json', 'research/backlog.json') else real(f, x); d.changed = lambda *p: None
def go(k, t, J=(), last=None): d.NOW = lambda: at(t); return d.need(k, list(J), at(last) if last else None)
F.update({'portfolio.json': dict(orders=[1], trades=[]), 'research/checks.json': {}})
ev = lambda who, act, t, **k: dict(at=at(t).isoformat(), who=who, act=act, text='x', **k)
job = dict(id='W1', kind='finding', title='T', who='data', events=[ev('data', 'open', '2027-01-04T21:41')])
assert go('data', '2027-01-04T22:00', [job])[1] == 'data-month' and 'Unfinished' in go('data', '2027-01-05T01:23', [job])[0]      # the shift died in the middle
back = dict(job, kind='idea', who='lab', events=[ev('lab', 'open', '2027-01-04T10:00'), ev('lab', 'send', '2027-01-04T11:00', n=0), ev('backtest', 'accept', '2027-01-04T11:10', n=1), ev('backtest', 'back', '2027-01-04T11:20', n=1, to='lab')]); assert 'Unfinished' in go('lab', '2027-01-04T11:21', [back])[0]
for t, w in (('2027-01-04T21:41', 1), ('2027-01-05T01:23', 0), ('2027-01-05T13:23', 0), ('2027-01-08T21:41', 0), ('2027-01-09T21:41', 0), ('2027-01-10T21:41', 1), ('2027-01-17T21:41', 0), ('2027-01-18T21:41', 1)): assert bool(go('news', t)) == bool(w), t   # only the evening before a session; 18 January is a holiday
assert go('qa', '2027-01-09T01:23')[1] == 'qa-week' and go('redteam', '2027-01-08T21:41', last='2027-01-06T22:00')[1] == 'redteam-week'
F['research/checks.json'] = {'qa-week': '2027-01-09', 'data-month': '2027-01-02', 'redteam-week': '2027-01-08', 'news': '2027-01-04'}
assert not go('qa', '2027-01-09T05:23') and go('qa', '2027-01-16T01:23') and not go('data', '2027-01-30T21:41') and go('data', '2027-02-01T21:41') and not go('redteam', '2027-01-08T22:41') and not go('news', '2027-01-04T22:30')   # once each
F['portfolio.json'] = dict(orders=[], trades=[dict(date='2027-03-16', side='SELL')]); assert not go('execution', '2027-03-16T21:41', last='2027-03-16T17:25') and go('execution', '2027-03-16T17:12', last='2027-03-15T17:25') and go('coach', '2027-03-16T17:12')   # summer time
print('ALL TESTS PASSED')
