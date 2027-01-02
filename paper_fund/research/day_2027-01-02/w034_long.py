from m import *;D=data();H=20160;N=250
for w in'AB':
  for bl in(126,252,756):
    for e in(0,1):
      P=paths(D,w,bl,e,N,H,np.random.default_rng([35,bl,e,w=='A']));DG,_=danger(P[0],P[4]);z=sim(*P,DG,0,0,track=True);o=[]
      for s in(.5,.4):
        h=z[4][s];o.append(' '.join(f'{k}r {np.mean((h>=k)|((h<0)&(z[3]>=k)))*100:.0f}%' for k in(10,59)))
      print(w,bl,e,'50%:',o[0],'| 60%:',o[1],'| rounds/80y %.0f'%z[3].mean(),'years per 59 rounds %.0f'%(59/z[3].mean()*80),flush=True)
