import sys; sys.path.insert(0,'.'); from tlh2 import *
for s_ in (False,True):
    r={(t,h):run('XLK','VGT',.1,1,t,h,strict=s_)[2][:398].copy() for t in (.25,0.) for h in (1,0)}; y={k:(v/100)**(1/15) for k,v in r.items()}
    g=y[.25,1]-y[.25,0]; t=g-(y[0.,1]-y[0.,0]); print(s_,'worse share',np.mean(g<-1e-11),'| tax-only as $ on 100k after 15y, median',round(float(np.median(((y[.25,0]+t)**15-y[.25,0]**15)*1e5))),'of',round(float(np.median(r[.25,0]*1000))))
