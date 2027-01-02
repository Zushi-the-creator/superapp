import numpy as np,warnings,sys; warnings.filterwarnings('ignore')
Z=np.load('w.npz'); D=Z['dates']; mo=D.astype('M8[M]').astype(int); yr=mo//12+1970
R={'mom252':21,'mom252_over_vol':5,'high52':21,'rev5':1,'volspike_down':5}; WD=(10,20,40,60,100); MS=('RAW','BETA','SECTOR'); g=np.random.default_rng(1)
def bl(x,i,h):
    b=mo[i]//(2 if h>=21 else 1); return np.array([x[b==u].mean() for u in np.unique(b)]),(6 if h>=21 else 12)
ir=lambda y,p:y.mean()/y.std(ddof=1)*np.sqrt(p); need=lambda q:12*(2.8/q)**2 if q>0 else np.inf
IR={}; Y={}
for r,h in R.items():
    v=Z[r]; i=v[:,0].astype(int); print(f'\n{r} h{h} names available median {np.median(v[:,1]):.0f}, days under 10 names {np.mean(v[:,1]<10)*100:.0f}%')
    for m,M in enumerate(MS):
        for a,w in enumerate(WD):
            x=v[:,2+4*a+m]; s=''
            for P,k in (('S',yr[i]<2022),('V',yr[i]>=2022),('A',yr[i]>0)):
                y,p=bl(x[k],i[k],h); IR[r,M,w,P]=ir(y,p); Y[r,M,w,P]=(y,p); s+=f' {P}: {x[k].mean()*1e4:+6.0f}bp IR {ir(y,p):+.2f} |'
            ya,pa=Y[r,M,w,'A']; print(f'{M:6}{w:4}{s} net12 {x.mean()*1e4-12:+5.0f} yearly excess {x.mean()*252/h*100:+5.1f}% noise {ya.std(ddof=1)*252/h/np.sqrt(pa)*100:4.1f}% months80 {need(IR[r,M,w,"A"]):6.0f}'+(f' beta {v[:,5+4*a].mean():.2f}' if m==0 else ''))
print('\nMEAN IR over 5 rules'); 
for M in MS:
    f=lambda P:[np.mean([IR[r,M,w,P] for r in R]) for w in WD]; s=f('S'); b=int(np.argmax(s)); q=f('V'); print(M,'select',np.round(s,2),'-> width',WD[b],'| check',np.round(q,2),'| all',np.round(f('A'),2))
    for w in (20,40,60,100):
        o=[]
        for P in 'SV':
            q={}
            # common calendar resample: 2-month block positions
            nb=len(Y['mom252',M,10,P][0]); dd=[]
            for _ in range(1000):
                j=g.integers(0,nb,nb); z=[]
                for r in R:
                    y1,p=Y[r,M,w,P]; y0,_p=Y[r,M,10,P]; jj=j if p==6 else np.minimum(np.concatenate([2*j,2*j+1]),len(y1)-1); z.append(ir(y1[jj],p)-ir(y0[jj],p))
                dd.append(np.mean(z))
            o.append(f'{P} gap 5/50/95 {np.round(np.percentile(dd,[5,50,95]),2)}')
        print('   ',w,'vs 10',o)
print('\nFRENCH VW momentum deciles')
import re
def load(f):
    rows=[]
    for l in open(f,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{8}',p[0]) and len(p)>10:
            if rows and int(p[0])<rows[-1][0]: break
            rows.append([int(p[0])]+[float(x) for x in p[1:11]])
    return np.array(rows)
A=load('/tmp/claude-0/s/407773499896/scratchpad/r2/ff/10_Portfolios_Prior_12_2_Daily.csv'); d=A[:,0].astype(int); X=A[:,1:]/100; k=d>=19620101; d,X=d[k],X[k]; u=X.mean(1); cs=lambda z:np.concatenate([[0],np.cumsum(z)])
for q in (1,2,3,5):
    b=X[:,-q:].mean(1); N=252; f=lambda z:cs(z)[N:-1]-cs(z)[:-N-1]; beta=(f(b*u)-f(b)*f(u)/N)/(f(u*u)-f(u)**2/N); e=(b-u)[N:]; eh=b[N:]-beta*u[N:]; dt=d[N:]; s=f'top {q*10}% '
    for nm,z in (('raw',e),('beta',eh)):
        for a0,a1 in ((19630701,19941231),(19950101,20151231),(20160101,20211231),(20220101,20991231)):
            kk=(dt>=a0)&(dt<=a1); m=dt[kk]//100; zz=z[kk]; _,ix=np.unique(m,return_index=True); y=np.add.reduceat(zz,ix); s+=f' {nm} {str(a0)[:4]}: {y.mean()*1200:+.1f}%/{y.std(ddof=1)*np.sqrt(12)*100:.1f}% IR {ir(y,12):+.2f};'
    print(s)
