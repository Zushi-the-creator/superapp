import numpy as np,csv,json,re,collections,os,pickle,warnings
warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';H=S+'hist_dead/'
z=np.load(S+'h3/hist.npz');D=z['dates'];T=list(z['tickers']);DV=z['DV'];TS=set(T)
d=D[D>=np.datetime64('2015-12-28')][::5];ix={str(x).replace('-',''):i for i,x in enumerate(d)}
V=collections.defaultdict(lambda:np.zeros(len(d)))
for f in os.listdir(H+'data/finra'):
    i=ix[f[-8:]]
    for l in open(H+'data/finra/'+f):
        p=l.split('|')
        if len(p)>=5 and p[0].isdigit():
            try:V[p[1].replace('/','-').replace('.','-')][i]+=float(p[4])
            except ValueError:pass
# 63d cutoff DV from ours
ours=np.setdiff1d(np.arange(len(T)),[0,1]);cut=[]
for x in d:
    k=np.where(D==x)[0][0];a=np.nanmean(DV[max(0,k-62):k+1][:,ours],0);a=np.nan_to_num(a);cut.append(np.partition(a,-600)[-600])
cut=np.array(cut);print('cut $M',[(str(d[i]),round(cut[i]/1e6)) for i in range(0,len(d),50)])
def need(v): # min price needed to enter top 600 (TRF share .38), rolling 13 samples (min 3 traded)
    c=np.cumsum(np.r_[0,v]);r=np.array([(c[i+1]-c[max(0,i-12)])/min(13,i+1) for i in range(len(v))])
    with np.errstate(divide='ignore'):q=cut/(r/.38)
    return q.min(),int(q.argmin()),r.max()
R=[r for r in csv.DictReader(open(H+'zip/supported_tickers.csv')) if r['priceCurrency']=='USD' and r['startDate']]
by=collections.defaultdict(list)
for r in R: by[r['ticker']].append(r)
N={}
for s,v in V.items():
    nz=np.nonzero(v)[0]
    if len(nz)<2 or not re.fullmatch(r'[A-Z]{1,5}(-[A-Z])?',s): continue
    N[s]=(*need(v),d[nz[0]],d[nz[-1]])
meta=collections.defaultdict(list)
for m in json.load(open(H+'data/meta.json')):meta[m['ticker'].upper()].append((m['permaTicker'],m['name'],m['isActive'],m['location']))
C=[];un=[]
for s,(p,i,mx,a,b) in N.items():
    pk=str(d[i])
    if p>1500: continue
    rows=[r for r in by[s] if r['startDate']<=pk<=r['endDate'] or (r['startDate']<=pk and np.datetime64(r['endDate'])>=b-10)]
    dead=[r for r in by[s] if r['assetType']=='Stock' and '2016-01-01'<=r['endDate']<'2026-12-28']
    if dead: C.append((s,p,pk,mx,str(a),str(b),dead))
    elif s in TS or any(r['assetType']=='ETF' for r in by[s]): pass
    elif rows: C.append((s,p,pk,mx,str(a),str(b),rows)) # alive in Tiingo, not in ours: OTC
    else: un.append((s,p,pk,mx,str(a),str(b),[(r['ticker'],r['startDate'],r['endDate'],r['exchange']) for r in by[s]]))
pickle.dump((C,un,N,by,dict(meta),cut,d),open(H+'data/cand.pkl','wb'))
print('cands',len(C),'unmatched',len(un),'alive-not-ours',sum(r[6][0]['endDate']>='2026-12-28' for r in C))
for q in(5,10,20,30,50,75,100,150,200,300,500,1000):print(q,sum(c[1]<=q for c in C),sum(c[1]<=q for c in un))
for c in sorted([c for c in C if c[6][0]['endDate']>='2026-12-28'],key=lambda c:c[1])[:40]:print(c[0],round(c[1]),c[2],c[6][0]['exchange'],c[6][0]['startDate'],meta.get(c[0],[['','']])[0][1])
print(' '.join(f"{c[0]}:{c[1]:.0f}:{c[4][:7]}:{c[5][:7]}" for c in sorted(un,key=lambda c:c[1])[:260]))
