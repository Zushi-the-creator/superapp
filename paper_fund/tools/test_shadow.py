"""Checks shadow.py's scoring on past days against a separate calculation. Usage: test_shadow.py DATADIR [days]"""
import sys, csv, re, subprocess, tempfile, os, numpy as np, scan, signals
N = int(sys.argv[2]) if len(sys.argv) > 2 else 15; full = scan.B; cal = list(scan.cal); rows = [['signal_date', 'rule', 'tickers']]
liq = sorted((t for t in full if t != '^VIX'), key=lambda t: -np.mean([r[4] * r[5] for r in full[t][-63:]]))[:700] + ['SPY', 'XLK']
for d in cal[-N:]:
    scan.B = {t: [r for r in full[t][-420:] if r[0] <= d] for t in liq}; scan.B = {t: r for t, r in scan.B.items() if r}; scan.SPY = scan.B['SPY']; scan.cal = [r[0] for r in scan.SPY]; scan.ASOF = d; sc = signals.scores(scan.feats())
    rows += [[d, 'UNIVERSE', ' '.join(sorted(sc['rev1']))]] + [[d, n, ' '.join(signals.top(sc, n))] for n in signals.NAMES]
tmp = tempfile.mkdtemp(); csv.writer(open(f'{tmp}/shadow_picks.csv', 'w', newline='')).writerows(rows); here = os.path.dirname(os.path.abspath(__file__))
out = subprocess.run([sys.executable, '-c', f"import sys; sys.path.insert(0, {here!r}); sys.argv = ['shadow.py', {sys.argv[1]!r}]; import fund; fund.ROOT = {tmp!r}; exec(open({here + '/shadow.py'!r}).read())"], capture_output=True, text=True); assert not out.returncode, out.stderr
O = {t: {r[0]: r[1] for r in full[t]} for t in liq}; n = 0
for h in (1, 5):
    for s in signals.NAMES:
        x, e = [], []
        for d, r, tk in rows[1:]:
            i = cal.index(d)
            if r != s or i + 1 + h >= len(cal): continue
            f = lambda L: np.mean([O[t][cal[i + 1 + h]] / O[t][cal[i + 1]] - 1 for t in L]); a = f(tk.split()); u = f(next(z[2] for z in rows if z[0] == d and z[1] == 'UNIVERSE').split()); x.append(a - .0012); e.append(a - u)
        m = re.search(rf'h{h} +{s} .*?net +([-+]?\d+)bp vs universe +([-+]?\d+)', out.stdout); assert abs(float(m[1]) - np.mean(x) * 1e4) < .6 and abs(float(m[2]) - np.mean(e) * 1e4) < .6, (h, s, m.groups()); n += 1
print(f'{n} rule/hold pairs match'); print('ALL TESTS PASSED')
