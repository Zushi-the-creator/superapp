"""Does momentum work outside the US? Usage: world_momentum.py DIR (unzipped Kenneth French regional csv files: *_25_Portfolios_ME_Prior_12_2, *_3_Factors, Emerging 6).
Monthly, in USD, before tax, delisted companies included by the source. Cost: COST % a month taken off the momentum side only (assumption)."""
import sys, re, numpy as np
D = sys.argv[1]; COST = .25
def load(f):
    R = {}; n = None; on = False
    for l in open(f'{D}/{f}.csv', encoding='latin1'):
        c = [x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{6}', c[0]): R[c[0]] = np.array([float(x) for x in c[1:] if x]); on = True
        elif on: break   # first block only: value weighted, monthly
    return R
def stat(r):
    w = np.cumprod(1 + r / 100); pk = np.maximum.accumulate(np.r_[1, w])[1:]; return (w[-1] ** (12 / len(r)) - 1) * 100, (w / pk - 1).min() * 100
def t(x): return x.mean() / x.std(ddof=1) * len(x) ** .5
us = load('North_America_3_Factors'); MK = lambda f, m: f[m][0] + f[m][-1]
print(f"{'region':24}{'period':10}{'market':>14}{'top-momentum big':>20}{'next size down':>18}{'ann. gap':>10}{'t':>6}{'gap vs N.America mkt':>22}{'t':>6}")
for g, nm in (('North_America', 'North America'), ('Developed_ex_US', 'Developed ex US'), ('Europe', 'Europe'), ('Japan', 'Japan'), ('Asia_Pacific_ex_Japan', 'Asia Pacific ex Japan'), ('Emerging', 'Emerging')):
    em = g == 'Emerging'; P = load('Emerging_Markets_6_Portfolios_ME_Prior_12_2' if em else f'{g}_25_Portfolios_ME_Prior_12_2'); F = load('Emerging_5_Factors' if em else f'{g}_3_Factors')
    for a, b in (('199011', '200812'), ('200901', '202612')):
        m = [x for x in sorted(P) if a <= x <= b and x in F and x in us and min(P[x]) > -99]; mk = np.array([MK(F, x) for x in m]); u = np.array([MK(us, x) for x in m])
        hi = np.array([P[x][5 if em else 24] for x in m]) - COST; h2 = np.array([P[x][2 if em else 19] for x in m]) - COST; f = lambda r: '%5.1f%% /%4.0f' % stat(r)
        print(f'{nm:24}{m[0][:4]}-{m[-1][2:4]:4}{f(mk):>14}{f(hi):>20}{f(h2):>18}{stat(hi)[0]-stat(mk)[0]:>+10.1f}{t(hi-mk):>6.1f}{stat(hi)[0]-stat(u)[0]:>+22.1f}{t(hi-u):>6.1f}')
