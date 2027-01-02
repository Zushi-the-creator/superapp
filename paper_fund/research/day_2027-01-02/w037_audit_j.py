import re,numpy as np
S='/tmp/claude-0/s/407773499896/scratchpad/';A=S+'r2/ff/';B=S+'res6/data/'
def tab(f,k=0):
    """k-th monthly block -> dict header->{ym:ret}"""
    L=[l.rstrip('\r\n') for l in open(f,encoding='latin1')];n=-1;h=None;o=None;prev=False
    for l in L:
        p=[z.strip() for z in l.split(',')];m=bool(re.fullmatch(r'\d{6}',p[0]))
        if m and not prev:
            n+=1
            if n==k:o={c:{} for c in h}
        if m and n==k:
            for c,z in zip(h,p[1:]):
                if float(z)>-99:o[c][int(p[0])]=float(z)/100
        if not m and p[0]=='' and len(p)>2:h=[z for z in p[1:] if z!='']
        prev=m
        if n>k:break
    return o
F=tab(B+'F-F_Research_Data_Factors.csv');T=[t for t in F['Mkt-RF'] if t>=196307];mk=np.array([F['Mkt-RF'][t] for t in T]);rf=np.array([F['RF'][t] for t in T]);T=np.array(T);yy=T//100
ser=lambda d:np.array([d.get(int(t),np.nan) for t in T])
def reg(y,X,L=6):
    X=np.c_[np.ones(len(y)),X];I=np.linalg.inv(X.T@X);b=I@X.T@y;e=y-X@b;q=X*e[:,None];M=q.T@q
    for l in range(1,L+1):g=q[l:].T@q[:-l];M+=(1-l/(L+1))*(g+g.T)
    return b,b[0]/(I@M@I)[0,0]**.5,e
G={}
v=tab(A+'Portfolios_Formed_on_VAR.csv');print(list(v));m=tab(A+'10_Portfolios_Prior_12_2.csv');ni=tab(A+'Portfolios_Formed_on_NI.csv');ac=tab(A+'Portfolios_Formed_on_AC.csv');op=tab(A+'Portfolios_Formed_on_OP.csv');oi=tab(A+'32_Portfolios_ME_OP_INV_2x4x4.csv');bo=tab(B+'32_Portfolios_ME_BEME_OP_2x4x4.csv')
bk=[c for c in bo if c.upper().startswith('BIG') and ('HIBM' in c.upper() or 'BM4' in c)];iv=[c for c in oi if c.upper().startswith('BIG') and ('LOINV' in c.upper() or 'INV1' in c)];print(bk,iv)
avg=lambda d,c:np.nanmean([ser(d[k]) for k in c],0)
tails={'low variance D1':(ser(v['Lo 10']),2006,2.),'low variance D2':(ser(v['Dec 2']),2006,2.),'low variance Q1':(ser(v['Lo 20']),2006,2.),'momentum D10':(ser(m['Hi PRIOR']),1993,3.),'momentum D9':(ser(m['PRIOR 9']),1993,3.),'repurchase (NI<0)':(ser(ni[[c for c in ni if '<' in c][0]]),2008,.5),'low accruals D1':(ser(ac['Lo 10']),1996,.8),'profitable D10':(ser(op['Hi 10']),2013,.25),'big low-investment':(avg(oi,iv),2008,.7),'big value':(avg(bo,bk),1985,.35)}
def show(nm,r,M,c=0):
    y=(r-rf-c/12)[M];b,t,e=reg(y,mk[M]);d=(r-mk-rf-c/12)[M];n=M.sum();return f'{nm:24} n {n} alpha {b[0]*1200:+.2f} t {t:+.2f} beta {b[1]:.2f} raw {d.mean()*1200:+.2f} t {d.mean()/d.std(ddof=1)*n**.5:+.2f} resid {e.std()*1200/12**.5:.1f}'
for k,(r,y,to) in tails.items():
    M=(yy>y)&~np.isnan(r)
    for lab,c in(('zero cost',0),('assumed',2*to*.0005),('turnover x4',8*to*.0005)):
        print(show(k+' '+lab[:9],r,M,c))
    a=np.flatnonzero(M);h=len(a)//2
    for z in(a[:h],a[h:]):
        q=np.zeros(len(T),bool);q[z]=1;print('      half',T[z[0]],show('',r,q,2*to*.0005)[25:])
# joint: one tail a characteristic, chosen by theory (extreme tail), averaged as soon as published; zero cost, pre-tax
P=['low variance D1','momentum D10','repurchase (NI<0)','low accruals D1','profitable D10','big low-investment','big value']
def joint(names,c=0,start=0,hedge=True):
    Z=[]
    for k in names:
        r,y,to=tails[k];w=(r-rf-c*2*to*.0005/12).copy();w[(yy<=max(y,start))]=np.nan;Z.append(w)
    Z=np.array(Z);M=~np.isnan(Z).all(0);return np.nanmean(Z,0),M
for lab,nm in(('7 extreme tails',P),('same, D2/D9 for var/mom',['low variance D2','momentum D9']+P[2:])):
    for st in(0,2008,2013):
        for c in(0,1):
            y,M=joint(nm,c,st);b,t,e=reg(y[M],mk[M]);d=(y-mk)[M];print('JOINT',lab,'since',max(st+1,T[M][0]//100),'cost',c,f'alpha {b[0]*1200:+.2f} t {t:+.2f} beta {b[1]:.2f} raw {d.mean()*1200:+.2f} t {d.mean()/d.std(ddof=1)*len(d)**.5:+.2f} resid {e.std()*3464:.1f}')
# before-publication sanity
for k in P[:3]:r,y,_=tails[k];print('BEFORE',show(k,r,(yy<=y)&~np.isnan(r)))
# GRS (good+bad tails), p by F simulation
rg=np.random.default_rng(0)
def grs(R,M,lab):
    Y=(R-rf[:,None])[M];n,k=Y.shape;X=np.c_[np.ones(n),mk[M]];b=np.linalg.lstsq(X,Y,rcond=None)[0];e=Y-X@b;Sg=e.T@e/(n-2)*(n-2)/n;s2=mk[M].mean()**2/mk[M].var();f=(n-k-1)/k*(b[0]@np.linalg.solve(Sg,b[0]))/(1+s2);z=(rg.chisquare(k,200000)/k)/(rg.chisquare(n-k-1,200000)/(n-k-1));print('GRS',lab,'n',n,'k',k,f'F {f:.2f} p {np.mean(z>=f):.4f}','alphas',np.round(b[0]*1200,1))
sv=np.array([ser(v[c]) for c in v if c in('Lo 10','Hi 10') or c.startswith('Dec')]).T;sm=np.array([ser(m[c]) for c in m]).T
grs(sv,yy>2006,'variance deciles');grs(sm,yy>1993,'momentum deciles')
q=np.array([tails[k][0] for k in P]).T;grs(q,(yy>2013),'7 good tails 2014+')
# mean-of-tails chance: same test on the BAD tails
bad=[(ser(v['Hi 10']),2006),(ser(m['Lo PRIOR']),1993),(ser(ac['Hi 10']),1996),(ser(op['Lo 10']),2013),(ser(ni['Hi 10']),2008)]
Z=np.array([np.where(yy>y,r-rf,np.nan) for r,y in bad]);M=~np.isnan(Z).all(0);b,t,e=reg(np.nanmean(Z,0)[M],mk[M]);print('BAD tails joint alpha %.2f t %.2f'%(b[0]*1200,t))
for (r,y),k in zip(bad,('var','mom','ac','op','ni')):print('  bad',show(k,r,yy>y))
