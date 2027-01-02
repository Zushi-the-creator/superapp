"""python3 -B test_w041.py : run mk.py, then sim.py for o1,o2 (today's tools) n1,n2 (patched, field absent) p2 (patched, field on). Reads their results."""
import json,csv,re,os,sys,subprocess,copy,numpy as np,warnings;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));J=lambda o:json.load(open(f'{H}/{o}/pf/portfolio.json'));T0='/home/user/superapp/paper_fund/tools';T1=H+'/nt'
strip=lambda f:re.sub(r'"(created|cancelled)": "[^"]*"','',open(f).read())
for a,b in(('o1','n1'),('o2','n2')):
    for f in('portfolio.json','equity.csv','forecasts.json','vetoes.csv'):assert strip(f'{H}/{a}/pf/{f}')==strip(f'{H}/{b}/pf/{f}'),(a,f)
print('1 field absent: fund + plan, 2 runs with a stop, a halt and double runs: all 4 files identical')
# read-only tools, same inputs, old and new code
U=' '.join(sorted(json.load(open(H+'/small.json'))));R=H+'/o1/pf';P=J('o1')
open(R+'/shadow_picks.csv','w').write('signal_date,rule,tickers\n'+''.join(f'{d},UNIVERSE,{U}\n' for d in sorted({t['signal'] for t in P['trades'] if t.get('signal')})))
def tool(T,f,*a):r=subprocess.run([sys.executable,'-B',f'{T}/{f}',*a],capture_output=True,text=True);assert r.returncode==0,r.stderr[-600:];return r.stdout
a,b=(tool(T,'skill.py',R,H+'/o1/data') for T in(T0,T1));assert a==b and 'percentile' in a;print('2 skill.py identical,',a.count('#'),'baskets')
Z=H+'/../exe4/case_zero';a,b=(tool(T,'hurdle.py',Z,Z) for T in(T0,T1));assert a==b;a,b=(tool(T,'hurdle.py',R,H+'/o1/data') for T in(T0,T1));assert a==b;print('  hurdle.py identical on the 10-year case and on the stopped run')
# village, run in two copies
def vill(T):
    import shutil;D=H+'/v';shutil.rmtree(D,ignore_errors=True);shutil.copytree(R,D);shutil.rmtree(D+'/tools');shutil.copytree(T,D+'/tools');[shutil.copy('/home/user/superapp/paper_fund/'+f,D) for f in('experiments.md','us_universe.json','journal.md','audits.md')]
    r=subprocess.run([sys.executable,'-B',D+'/tools/village.py'],capture_output=True,text=True)
    if r.returncode:return 'FAILED '+r.stderr[-300:]
    L=json.load(open(D+'/village/live.json'));return {k:L.get(k) for k in('money','books','parked')}
a,b=vill(T0),vill(T1);print('  village money and books',('identical' if a==b and isinstance(a,dict) else 'DIFFER or not run: '+str(b)[:300]));
# field on
Q=J('p2');E=lambda o:list(csv.DictReader(open(f'{H}/{o}/pf/equity.csv')));K=Q['parked'];import collections
assert all(x['breakout']==y['breakout'] and x['monthly']==y['monthly'] for x,y in zip(E('o2'),E('p2')));fz=Q['last_mark']['frozen'];n=collections.Counter((x['book'],x['side']) for x in K);assert set(n.values())=={1}
for g,v in fz.items():assert abs(v['score']-float(E('p2')[-1][g]))<.005 and all(r[g]==E('p2')[-1][g] for r in E('p2') if r['date']>=v['date']);assert all(x['date']>v['date'] for x in K if x['book']==g)
print('3 field on, plus halt and double runs: scores equal to today\'s, constant from the sale; parked rows',dict(n),{g:(v['date'],v['score'],v['parked_value']) for g,v in fz.items()})
assert not any(t['ticker']=='SPY' for t in Q['trades']) and not any(o['ticker']=='SPY' for o in Q['orders'])
# cost: recover it from the fills
bar={t:{r[0]:r for r in v} for t,v in json.load(open(H+'/p2/data/bars.json')).items()};c=collections.defaultdict(set)
for t in Q['trades']:
    if t['side'] in('BUY','SELL') and t['date'] in bar[t['ticker']]:c['daily' if t['sleeve']=='daily' else 'others','from 12-28' if t['date']>='2026-12-28' else 'before'].add(round(abs(t['price']/bar[t['ticker']][t['date']][1]-1)*1e4,1))
print('4 cost a side, bp:',dict(c));assert c['daily','from 12-28']=={9.} and all(v=={5.} for k,v in c.items() if k!=('daily','from 12-28'))
# hurdle on a stopped book
sys.path.insert(0,T1);import hurdle,ledger
P,Eq,B=json.load(open(Z+'/portfolio.json')),list(csv.DictReader(open(Z+'/equity.csv'))),json.load(open(Z+'/bars.json'));cal=[r[0] for r in B['SPY']];s=1000;d=cal[s];bars={r[0]:r for r in B['SYN']}
for g in('mix','breakout','monthly','switch'):
    W=copy.deepcopy(P);L=W['books'][g];W['trades']=[t for t in W['trades'] if t['sleeve'] in L and t['date']<d];W['books']={g:L};bk=ledger.book(W)
    for x in L:
        for t,q in bk[x]['pos'].items():
            if q>1e-9:W['trades'].append(dict(id=0,date=d,sleeve=x,ticker=t,side='SELL',qty=q,price={r[0]:r for r in B[t]}[d][1],fee=0,reason='50% stop'))
    bk=ledger.book(W);v=sum(bk[x]['cash'] for x in L)-max(0,ledger.tax_owed(bk,L));e=[{**r,g:(v if r['date']>=d else r[g])} for r in Eq]
    off=hurdle.analyse(W,e,B)[g];W['park']={'from':'2020-01-01','ticker':'SPY'};on=hurdle.analyse(W,e,B)[g];r=on['rounds'];print('5',g,'rounds without field',len(off['rounds']),'with',len(r),'last ends',r[-1]['z'],'stop',d,'| average score %+.4f points'%(np.mean([x['risk'] for x in r])*100),'| waiting',(off['wait'] or {}).get('sessions'),'->',(on['wait'] or {}).get('sessions'));assert r[-1]['z']<=d
