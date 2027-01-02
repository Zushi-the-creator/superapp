import json,sys,statistics as st
a=json.load(open(sys.argv[1]));b=json.load(open('../q3/bars.json'));F=['open','high','low','close','volume','adj']
n=ok=0;bad=[];vol=[];adj=0;miss=[];last=0
for t,v in a.items():
    y={r[0]:r for r in b.get(t,[])};have={r[0] for r in v}
    miss+=[(t,d) for d in y if d>=v[0][0] and d not in have]
    for r in v:
        q=y.get(r[0])
        if not q: bad.append((t,r[0],'not in Yahoo'));continue
        n+=1;d=max(abs(r[i]/q[i]-1) for i in range(1,5))
        if d<=.0005: ok+=1
        else: bad.append((t,r[0],round(d*100,3)))
        if q[5]: vol.append(abs(r[5]/q[5]-1))
        adj+=abs(r[6]/q[6]-1)<=.0005
    last+=v[-1][0]=='2026-12-31' and abs(v[-1][4]/y[v[-1][0]][4]-1)<=.0005 if v[-1][0] in y else 0
print(f'names {len(a)}, bars {n}, OHLC within 0.05%: {ok} = {ok/n:.2%}; adj within 0.05% {adj/n:.2%}; last close 12-31 match {last}; volume within 1% {sum(x<.01 for x in vol)/len(vol):.1%}; missing dates {len(miss)} {miss[:5]}')
print(len(bad),sorted(bad,key=lambda x:-x[2] if isinstance(x[2],float) else 0)[:12])
