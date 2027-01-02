import sys,csv,re,collections,numpy as np
S='/tmp/claude-0/s/407773499896/scratchpad/'
R=list(csv.DictReader(open(S+'hist_dead/zip/supported_tickers.csv')))
U=[r for r in R if r['assetType']=='Stock' and r['priceCurrency']=='USD']
print(collections.Counter(r['exchange'] for r in U).most_common(30))
z=np.load(S+'h3/hist.npz');T=set(z['tickers'])
EX={'NYSE','NASDAQ','AMEX','NYSE MKT','NYSE ARCA','BATS'}
E=[r for r in U if r['endDate'] and '2016-01-01'<=r['endDate']<'2026-12-28']
print('ended any exch',len(E),collections.Counter(r['exchange'] for r in E).most_common(12))
M=[r for r in E if r['exchange'] in EX]
print('ended main',len(M),collections.Counter(r['endDate'][:4] for r in M))
print('empty end',sum(not r['endDate'] for r in U))
c=[r for r in M if re.fullmatch(r'[A-Z]{1,5}(-[A-Z])?',r['ticker'])]
print('plain',len(c),'in ours',sum(r['ticker'] in T for r in c))
for t in 'TWTR ATVI SIVB SIVBQ FRC FRCB BBBY BBBYQ SBNY SBNYQ CELG MON AET TWX RHT ALXN XLNX VMW SPLK SGEN PXD HES WBA DISCA VIAC FB ANTM X JNPR DFS K YHOO EMC HTZ CHK LUK BRK-B'.split():
    print(t,[(r['exchange'],r['startDate'],r['endDate']) for r in R if r['ticker']==t and r['priceCurrency']=='USD'])
