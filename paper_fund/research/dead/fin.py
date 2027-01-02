import pickle,json,csv,re,io,numpy as np,collections,warnings
warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';H=S+'hist_dead/'
z=np.load(S+'h3/hist.npz');D=z['dates'];T=list(z['tickers']);C0=z['C'];DV0=z['DV'];TS=set(T)
import os
A=np.load(H+'data/raw.npz')['A'];K=pickle.load(open(H+'data/K.pkl','rb'));V=pickle.load(open(H+'data/cand.pkl','rb'))[2]
csvr=collections.defaultdict(list)
for r in csv.DictReader(open(H+'zip/supported_tickers.csv')):
    if r['priceCurrency']=='USD':csvr[r['ticker']].append(r)
def cmp(a,b,w=''):
    if b not in T:return
    x=A[1][:,a];y=C0[:,T.index(b)];rx=np.diff(np.log(x));ry=np.diff(np.log(y));m=np.isfinite(rx)&np.isfinite(ry);rx,ry=rx[m],ry[m]
    if m.sum()>20:print('MATCH',K[a][0],b,w,m.sum(),'days; |dret|<0.1%%: %.2f%%'%(100*(abs(rx-ry)<.001).mean()),'corr %.4f'%np.corrcoef(rx,ry)[0,1],'DV med ratio %.3f'%np.nanmedian(A[2][1:,a][m]/DV0[1:,T.index(b)][m]))
ren={'OAS':'CHRD','VRX':'BHC','DWAC':'DJT'}
for a,k in enumerate(K):
    cmp(a,ren.get(k[0],k[0]),'rename' if k[0] in ren else 'same ticker')
osym={'CHK':'CHK','SIVBQ':'SIVB','FRCB':'FRC','BBBYQ':'BBBY','CPPRQ':'JCP','HTZGQ':'HTZ','DNRCQ':'DNR','FSRNQ':'FSR','LKNCY':'LK'}
HAND={'SIVBQ':'2023-03-27','FRCB':'2023-04-28','BBBYQ':'2023-05-02','CPPRQ':'2020-05-15','HTZGQ':'2020-10-29'}
a=[k[0] for k in K].index('CHK');A[:,D>np.datetime64('2021-03-01'),a]=np.nan;K[a]=K[a][:4]+(str(D[np.isfinite(A[1][:,a])][-1]),)  # old shares cancelled; later row belongs to the new company
rows=[]
for a,k in enumerate(K):
    c=A[3][:,a];ac=A[1][:,a];i=np.where(np.isfinite(ac))[0]
    s=osym.get(k[0],k[0]);last=str(V[s][4]) if s in V else '';e=i[-1];r=ac[i]
    hi=np.nanmax(ac[max(0,e-125):e+1]);ra=ac[e]/hi;ret=np.abs(np.diff(np.log(r)));gaps=int(np.diff(i).max()) if len(i)>1 else 0
    alive=k[4]>='2026-12-28'
    otc=k[0] in osym or any(x['endDate']==k[4] and x['exchange'] in('PINK','OTCMKTS','EXPM','OTCGREY','OTCQX','OTCQB') for x in csvr[k[1]])
    pk=np.nanmax(ac);cl='still trading' if k[0]=='LKNCY' else 'alive/not dead' if alive and not otc else 'in ours/rename' if (k[0] in TS and k[4]>='2026') or k[0] in ren else 'takeover' if ra>=.9 and not otc else 'failure' if otc or ac[e]/pk<.3 else 'unclear'
    rows.append((k[0],k[3],k[4],round(float(c[e]),3),round(float(ra),2),cl,round(float(np.exp(ret.max())),1),gaps,last))
    j=int(ret.argmax())
    if np.exp(ret.max())>2 or gaps>5: g=int(np.diff(i).argmax()); print(k[0],'maxjump x%.1f'%np.exp(ret.max()),D[i[j]],c[i[j]],D[i[j+1]],c[i[j+1]],'gap',gaps,D[i[g]],D[i[g+1]])
print(collections.Counter(r[5] for r in rows))
G=[a for a,r in enumerate(rows) if r[5] in('takeover','failure','unclear')]
np.savez(H+'hist_dead_partial.npz',dates=D,tickers=np.array([K[a][0] for a in G]),O=A[0][:,G],C=A[1][:,G],DV=A[2][:,G],CLOSERAW=A[3][:,G],VOL=A[4][:,G],end=np.array([rows[a][2] for a in G]),last=np.array([rows[a][3] for a in G],float),outcome=np.array([rows[a][5] for a in G]))
# live top-600 slots taken by dead names
E=np.nan_to_num(A[2][:,G]);B=np.nan_to_num(DV0);B[:,:2]=0
cs=lambda x:np.cumsum(np.r_[np.zeros((1,x.shape[1])),x.astype('f8')],0)
c1,c2=cs(E),cs(B);o=collections.defaultdict(list)
for i in range(260,len(D),21):
    a=(c1[i+1]-c1[i-62])/63;b=(c2[i+1]-c2[i-62])/63;cu=np.partition(np.r_[a,b],-600)[-600];o[str(D[i])[:4]].append(int((a>=cu).sum()))
print('dead in top600 avg/yr',{y:round(np.mean(v),1) for y,v in o.items()}, 'ever distinct',sum(1 for g in range(len(G)) if any((c1[i+1,g]-c1[i-62,g])/63>=np.partition((c2[i+1]-c2[i-62])/63,-600)[-600] for i in range(260,len(D),21))))
P,nl=pickle.load(open(H+'data/plan.pkl','rb'));J,miss=pickle.load(open(H+'data/jobs.pkl','rb'));hv={k[0] for k in K};dead=[(k,x) for k,(_,x) in P.items() if x['why']=='dead' and k[0] not in TS]
for t in(1,.5,.17):print('est ratio>=',t,len(a:=[k for k,x in dead if x['r']>=t]),'have',sum(k[0] in hv for k in a))
print('price unknown p<50',sum(x['p']<50 for k,x in nl))
pickle.dump([(j[0],j[1]) for j in J if j[0] not in hv],open(H+'remaining_jobs.pkl','wb'));print('remaining',sum(j[0] not in hv for j in J))
print('ours lacks',[t for t in 'ARCC AMX CIB MPLX ET PAA VRNS SATS SUN ODP PBR-A'.split() if t not in TS])
