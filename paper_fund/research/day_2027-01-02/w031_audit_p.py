src=open('/home/user/superapp/paper_fund/research/day_2027-01-02/w031_s.py').read().split("mid=post(sw")[0]
exec(src);print('----')
m_x=post(xe,sex,0,.024)
for nm,ps in(('switch prior sd 2.4',post(sw,sesw,0,.024)),('sd 8 (scaled to 40% leftover vol)',post(sw,sesw,0,.08)),('flat, past after 5-pt cut',(sw,sesw,1)),('flat, no cut',(raw,sesw,1))):
    e=m_x[0]+m_x[1]*z1;dr=ps[0]+ps[1]*z2;Rx=X0+e/252;VX=hold(Rx,dyX)
    for stop in(.5,0):
        VW,dead,ins=switch(Rx,(e+dr/q)/252,stop);o=[]
        for k,w in list(SP.items()):
            V=w[0]*VS+w[1]*VX+w[2]*VW;o.append(f'{k} {V.mean()*100:.0f}/{np.median(V)*100:.0f}/{np.mean(V<.9*VS)*100:.0f}%')
        c=[next((h for h in range(100,-1,-1) if np.mean((1-h/100)*VS+h/100*VW<.9*VS)<=.1),0)]
        print(f'{nm}: edge {ps[0]*100:+.1f}+-{ps[1]*100:.1f} w {ps[2]:.2f}, stop {stop}, stopped {dead.mean()*100:.0f}% | mean/median/risk:',' ; '.join(o),'| max switch share at 10% limit',c[0])
VX=hold(X0+(m_x[0]+m_x[1]*z1)/252,dyX)
print('XLK share allowed by limit:',{(L_,c_):max(h for h in range(101) if np.mean((1-h/100)*VS+h/100*VX<c_*VS)<=L_) for c_ in(.95,.9,.8,.7) for L_ in(.05,.1,.2,.3)})
W5=(W[:,0]+W[:,1])/2;print('real windows 50/50 >10% below',np.mean(W5<.9*W[:,0]),'XLK',np.mean(W[:,1]<.9*W[:,0]),'independent windows',len(rs)/2520)
