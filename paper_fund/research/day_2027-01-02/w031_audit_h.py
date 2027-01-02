from d import *
def load(f):
    o=[];
    for l in open(B+'r2/ff/'+f,encoding='latin1'):
        p=l.split(',')
        if re.fullmatch(r'\s*\d{8}\s*',p[0]):
            if o and int(p[0])<=o[-1][0]:break
            o.append([int(p[0])]+[float(z) for z in p[1:]])
    return np.array(o)
M,I,F=load('10_Portfolios_Prior_12_2_Daily.csv'),load('12_Industry_Portfolios_Daily.csv'),load('F-F_Research_Data_Factors_daily.csv')
d=np.intersect1d(np.intersect1d(M[:,0],I[:,0]),F[:,0]);q=lambda A:A[np.isin(A[:,0],d)]
M,I,F=q(M),q(I),q(F);S=(F[:,1]+F[:,4])/100;X=I[:,6]/100;K=M[:,10]/100
ok=(K>-.9)&(X>-.9);print('rows',len(d),'bad',(~ok).sum());a=252**.5
Z=np.load('k.npz');kk=Z['KK'];dt=np.load(B+'h3/hist.npz')['dates'][1:];dd=np.array([int(str(z).replace('-','')) for z in dt]);_,i1,i2=np.intersect1d(d,dd,return_indices=True)
A=K[i1];y=kk[i2,0];g=~np.isnan(y);Q=np.c_[np.ones(g.sum()),A[g]];co=np.linalg.lstsq(Q,y[g],rcond=None)[0];e=y[g]-Q@co
print('2016-26 vol: decile %.2f, our 10 names %.2f; our basket = %.2f x decile, leftover vol %.2f; momentum dates match corr %.2f'%(A[g].std()*a,y[g].std()*a,co[1],e.std()*a,np.corrcoef(A[g],y[g])[0,1]))
H=2520;G=np.random.default_rng(1)
def win(lo,hi,step=63):
    st=[i for i in range(0,len(d)-H,step) if d[i]>=lo and d[i+H-1]<=hi];return np.array(st)[None]+np.arange(H)[:,None]
def nz(sh):
    st=G.integers(0,len(e)-21,(H//21,sh));return e[st.repeat(21,0)+np.tile(np.arange(21),H//21)[:,None]]
for lo,hi in((19270101,19621231),(19630101,19981231),(19981201,20261231),(19270101,20261231)):
    w=win(lo,hi)
    for nm,Kx in(('decile itself (100s of names)',K[w]),('10 names: beta x decile + real leftover noise',K[w]*co[1]+(1-co[1])*K.mean()+nz(w.shape[1])),):
        rep(f'{lo//10000}-{hi//10000} real order, {w.shape[1]} win, {nm}'[:95],sim(S[w],X[w],Kx,dS=.02,dX=.01))
w=win(19981201,20261231);r=sim(S[w],X[w],K[w]*co[1]+(1-co[1])*K.mean()+nz(w.shape[1]),dS=.02,dX=.01);
# windows by start
yy=d[w[0]]//10000;print('stopped by start year',{int(y):round(float(r[1][yy==y].mean()),2) for y in np.unique(yy)})
w2=w.repeat(20,1);r=sim(S[w2],X[w2],K[w2]*co[1]+(1-co[1])*K.mean()+nz(w2.shape[1]),dS=.02,dX=.01);rep('1998-2026, 20 noise draws',r)
w3=win(20030101,20261231).repeat(20,1);rep('2003-2026, 20 noise draws',sim(S[w3],X[w3],K[w3]*co[1]+(1-co[1])*K.mean()+nz(w3.shape[1]),dS=.02,dX=.01))
rep('XLK alone, 2003-26 (basket = XLK)',sim(S[w3],X[w3],X[w3],dS=.02,dX=.01));rep('XLK alone, 1998-26',sim(S[w],X[w],X[w],dS=.02,dX=.01))
