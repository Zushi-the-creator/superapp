"""End-to-end stop test on a full copy of paper_fund, through the real command lines. sim.py OUT TOOLS [FIELD_JSON]
Real bars up to 2026-12-31 of the last 24 sessions, prices of the crash books' stocks cut by 70% from session 4 on."""
import sys,os,json,shutil,subprocess
S='/tmp/claude-0/s/407773499896/scratchpad';out,tools=sys.argv[1:3];extra=json.loads(sys.argv[3]) if len(sys.argv)>3 else {}
N=int(os.environ.get('N','24'));R=out+'/pf';shutil.rmtree(out,ignore_errors=True);os.makedirs(R);shutil.copytree(tools,R+'/tools');[shutil.copytree(f'/home/user/superapp/paper_fund/{d}',f'{R}/{d}') for d in('village',)]
os.makedirs(R+'/research');shutil.copy('/home/user/superapp/paper_fund/research/odds_model.json',R+'/research');os.makedirs(R+'/snapshots');[open(f'{R}/{f}','w').write(open('/home/user/superapp/paper_fund/'+f).read()) for f in('flow.json','world.json','odds.csv')]
B=json.load(open(S+'/exe6/small.json'));cal=[r[0] for r in B['SPY']];days=cal[-N:];P=json.load(open('/home/user/superapp/paper_fund/portfolio.json'))
P.update(trades=[],orders=[],vetoes=[],benchmark_start=None,**extra);P['last_mark']['asof']=days[0];json.dump(P,open(R+'/portfolio.json','w'));json.dump(dict(forecasts=[]),open(R+'/forecasts.json','w'));open(R+'/vetoes.csv','w').write('signal,sleeve,ticker,kind,price,replacement,why\n')
D=out+'/data';os.makedirs(D);shutil.copy(S+'/q6/names.json',D);W=S+'/exe6/wrap.py'
def run(tool,*a):
    r=subprocess.run([sys.executable,'-B',W,R+'/tools/'+tool,D,*a],capture_output=True,text=True);open(out+'/log','a').write(f'== {tool} {a}\n{r.stdout[-6000:]}{r.stderr[-3000:]}\n');return r
crash=None;cut=set();T0=None
for n,d in enumerate(days):
    if n==4:P=json.load(open(R+'/portfolio.json'));cut={t['ticker'] for t in P['trades'] if t['sleeve'] in('breakout','monthly','weekly_mom')}-{'XLK','SPY'};T0=d
    b={t:[[r[0],*[x*(.3 if t in cut and r[0]>=T0 else 1) if x is not None else x for x in r[1:5]],r[5],*(x*(.3 if t in cut and r[0]>=T0 else 1) for x in r[6:])] for r in v if r[0]<=d] for t,v in B.items()}
    # a halted name on the sale day
    if os.environ.get('HALT') and n in (5,6):h=sorted(cut)[0];b[h]=[r for r in b[h] if r[0]!=d]
    json.dump(b,open(D+'/bars.json','w'))
    if n:
        r=run('fund.py');assert r.returncode==0,(d,r.stdout[-500:],r.stderr[-900:])
        if os.environ.get('TWICE'):run('fund.py')
    if os.environ.get('PEAK') and n==2:   # a fake high makes books that hold XLK or both stop as well
        import csv;E=list(csv.DictReader(open(R+'/equity.csv')));[E[0].update({g:'300000'}) for g in os.environ['PEAK'].split(',')];h=open(R+'/equity.csv','w',newline='');w=csv.DictWriter(h,E[0],lineterminator='\n');w.writeheader();w.writerows(E);h.close()
    r=run('plan.py','--write');assert r.returncode==0,(d,r.stderr[-900:],r.stdout[-300:])
    if os.environ.get('TWICE'):run('plan.py','--write')
