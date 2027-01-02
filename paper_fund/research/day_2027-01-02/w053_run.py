from eng import *;import sys
Q=D.astype('M8[M]').astype(int)//3
def tq(a,b,i0s,e):
    d=np.nanmean([np.log(x/y) for x,y in zip(a,b)],0);s=i0s[-1]+1;k=[j for j in range(s,e) if Q[j]!=Q[j+1]]
    z=np.diff(d[k]);return 0. if z.std()<1e-5 else z.mean()/z.std(ddof=1)*len(z)**.5
B_=sys.argv[2].split(',') if len(sys.argv)>2 else list(BK)
med=np.median
for stop in [sys.argv[1]=='1']:
    print('\n=== 50% stop',stop,'| median of 9 starts, pt/yr; [min, starts>=0]')
    for b in B_:
        for pi,(a,e) in enumerate(PER):
            I=[a+o for o in OFF];N={};G={}
            for v in ('','A','B','C','D','E','F'): N[v]=[sim(b,v,i,e,stop=stop) for i in I];G[v]=[sim(b,v,i,e,0,0,stop) for i in I] if not stop else None
            n_=lambda v:np.array([x[0] for x in N[v]]);base=n_('')
            if not stop:
                g=lambda v:np.array([x[0] for x in G[v]]);co=np.array([sim(b,'',i,e,0,1)[0] for i in I]);print(f"{b} {('16-21','22-26')[pi]} gross {med(g('')):.1f} net {med(base):.1f} | COST {med(g('')-co):.2f} TAX {med(co-base):.2f} trades/yr {med([x[2] for x in N['']]):.0f}")
            else: print(b,('16-21','22-26')[pi],f'net {med(base):.1f}')
            for v in 'ABCDEF':
                d=n_(v)-base;o=f"   {v} total {med(d):+.2f} [{d.min():+.2f}, {(d>=-1e-9).sum()}/9]"
                if not stop:
                    ar=n_('C')-base if v in 'ABC' else d if v=='D' else (g('')-base)-(g(v)-n_(v));o+=f" arith {med(ar):+.2f} [{ar.min():+.2f}, {(ar>=-1e-9).sum()}/9] names {med(d-ar):+.2f} t {tq([x[1] for x in G[v]],[x[1] for x in G['']],I,e):+.1f} trades {med([x[2] for x in N[v]]):.0f} harv {np.mean([x[3] for x in N[v]]):.1f}"
                print(o,flush=True)
