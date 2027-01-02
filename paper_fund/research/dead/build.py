import pickle,os,io,csv,re,json,numpy as np,collections,warnings,sys
warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';H=S+'hist_dead/'
z=np.load(S+'h3/hist.npz');D=z['dates'];T=list(z['tickers']);C0=z['C'];DV0=z['DV'];ix={str(x):i for i,x in enumerate(D)}
J,miss=pickle.load(open(H+'data/jobs.pkl','rb'));C,un,N,by,meta,cut,d=pickle.load(open(H+'data/cand.pkl','rb'));P,nl=pickle.load(open(H+'data/plan.pkl','rb'));Q=pickle.load(open(H+'data/q.pkl','rb'))
pt={a[0]:(t,a[1]) for t,v in meta.items() for a in v}
K=[];A=[];empty=0
for id_,k in J:
    f=H+'data/px/'+id_+'.csv'
    if not os.path.exists(f):continue
    R=[l.split(',') for l in open(f).read().split('\n')[1:] if l]
    if len(R)<30:empty+=1;continue
    a=np.full((5,len(D)),np.nan,'f4')
    for r in R:
        i=ix.get(r[0])
        if i is None:continue
        c,o,v,ac,ao=(float(r[j] or 'nan') for j in(1,4,5,6,9))
        if c>0 and ac>0:a[:,i]=(ao if ao>0 else np.nan,ac,c*v,c,v)
    t=pt[id_][0] if id_ in pt else id_
    K.append((id_,t,k,R[0][0],R[-1][0]));A.append(a)
A=np.array(A).transpose(1,2,0);print('files',len(K),'empty/short',empty,A.shape)
np.savez(H+'data/raw.npz',A=A);pickle.dump(K,open(H+'data/K.pkl','wb'))
# duplicates: daily returns against ours and each other
def ret(C):
    r=np.diff(np.log(C),axis=0);r[~np.isfinite(r)]=0;return np.clip(r,-.5,.5).astype('f4')
R1=ret(A[1]);R0=ret(C0);Z=np.c_[R0,R1];names=T+[k[0] for k in K]
yr=D[1:].astype('M8[Y]').astype(int)+1970;best={}
for y in range(2015,2027):
    for h in(0,1):
        m=np.where(yr==y)[0];m=m[:len(m)//2] if h==0 else m[len(m)//2:]
        X=Z[m];act=(X!=0).sum(0);X=X/np.sqrt((X**2).sum(0)+1e-12);M=R1[m];M=M/np.sqrt((M**2).sum(0)+1e-12);G=M.T@X
        for j in range(len(K)):
            if act[len(T)+j]<40:continue
            g=G[j].copy();g[len(T)+j]=0;g[act<40]=0
            b=int(g.argmax())
            if g[b]>.985:best.setdefault(j,collections.Counter())[b]+=1
print('dup candidates',len(best));pickle.dump(best,open(H+'data/best.pkl','wb'))
print([(K[j][0],K[j][4],names[b.most_common(1)[0][0]],b.most_common(1)[0][1]) for j,b in best.items()][:200])
