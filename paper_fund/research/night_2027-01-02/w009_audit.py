import numpy as np
r=np.random.default_rng(1);N=200000
# skill-free normal scores sd 1.45; look at k=48 once vs every basket to 150
z=r.normal(0,1.45,(20000,150)).cumsum(1)/np.sqrt(np.arange(1,151))/1.45
print('one look',(z[:,47]>1.64).mean(),'every basket 48..150',(z[:,47:]>1.64).any(1).mean(),'any of 9 books once',1-(1-.0505)**9)
print('years for 48 baskets hold 1,5,21,90:',[round(48*h/252,1) for h in(1,5,21,90)],'86/59 at 90:',86*90/252,59*90/252)
