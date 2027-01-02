import sys;sys.argv=['x','-']
exec(open('run.py').read().split("if 'A' in")[0].split("print('BENCH')")[0])
T=['XLK','IEF','GLD'];O=np.stack([P[t][:,0] for t in T],1);Cm=np.stack([P[t][:,1] for t in T],1);w=np.array([.6,.2,.2])
def go(nm,w,x,y,h=252,off=0):
    W=np.full((N,3),np.nan);W[x-1]=w
    for i in range(x-1+off,y,h): W[i]=w
    o,s=rep(nm,*sim(O,Cm,W,RF,yr,x,y),x,y,quiet=1);print(nm,days[x],days[y-1],f"aftertax {s['cagr']:.1f} vol {s['vol']:.1f} Sh {s['sh']:.2f} dd {s['dd']:.0f}",{k:(round(float(v[0]),1),round(float(v[1]),1)) for k,v in o.items()})
for a,b in(('2006-01-03','2014-12-31'),('2015-01-02','2020-12-31'),('2021-01-04','2023-12-29'),('2024-01-02','2026-12-31'),('2015-01-02','2023-12-29'),('2006-01-03','2026-12-31')): go('60/20/20',w,ix(a),ix(b)+1)
for a,b in(('2006-01-03','2014-12-31'),('2015-01-02','2026-12-31')): go('levered 1.5x',w*1.5,ix(a),ix(b)+1)
