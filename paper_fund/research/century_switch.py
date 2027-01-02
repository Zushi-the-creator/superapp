"""Round 2: try to break the switch rule on delisting-free data. Usage: century_switch.py DIR. Same conventions as century.py (fall 7%, 90 sessions unless said)."""
import sys; from century import *
rng = np.random.default_rng(1); b33 = rf + 1.33 * (mk - rf); big4 = MM[:, 19]; ind5, _ = indmom(I49, 5, 63); ind5 = np.where(np.isnan(ind5), tech, ind5)
def row(nm, r, to): print(f'{nm:52}' + ' || '.join(f'{q[0]:5.1f} {q[1]:4.0f} {q[2]:5.2f} t tech {blk(r, tech, a, z):+.1f}' for a, z in ((a0, m), (m, n)) for q in [net(r, to, a, z)]), flush=True)
print('after-tax %/yr, worst fall, Sharpe | 1964-94 || 1995-2026'); row('tech, taxed yearly (same tax basis as the switch)', tech, 0); q = [net(tech, 0, a, z, True) for a, z in ((a0, m), (m, n))]; print('tech held, taxed at the end', [[round(x, 2) for x in y] for y in q])
for nm, alt in (('momentum decile, all sizes', mom), ('LARGE-cap momentum (closest to our top 600)', bigmom), ('second size group momentum', big4), ('5 momentum industries', ind5), ('large profitable companies', bigop), ('CONTROL market', mk), ('CONTROL market x1.33 (same beta as momentum)', b33), ('CONTROL cash', rf)):
    r, to = switch(tech, alt, .07, .15, 90); row('tech -> ' + nm, r, to)
for lo, hi_ in ((.03, .07), (.07, .15), (.15, .25), (.25, .60)): r, to = switch(tech, mom, lo, hi_, 90); row(f'tech -> momentum when the fall is {lo*100:.0f}-{hi_*100:.0f}%', r, to)
r, to = switch(tech, mom, .07, .15, 90); row('half the book switches', (r + tech) / 2, to / 2)
t_ = np.mean([switch(tech, mom, .07, .15, h)[0] for h in (63, 75, 90, 105, 126)], 0); row('five holds side by side (63..126)', t_, 5)
t_ = np.mean([switch(tech, mom, l, .15, 90)[0] for l in (.05, .06, .07, .08, .09)], 0); row('five thresholds side by side (5..9%)', t_, 5); row('all 25 side by side', np.mean([switch(tech, mom, l, .15, h)[0] for l in (.05, .06, .07, .08, .09) for h in (63, 75, 90, 105, 126)], 0), 5)
for lag in (1, 5, 21): x = switch(np.roll(tech, -lag), np.roll(mom, -lag), .07, .15, 90)[0]; row(f'act {lag} sessions later', np.roll(x, lag), to)
on = r != tech; on[:252] = False; L = on.astype(int)
def shifted(k): return np.where(np.roll(L, k).astype(bool), mom, tech)
ks = rng.integers(500, n - 500, 300)
for nm, a, z in (('1964-94', a0, m), ('1995-2026', m, n)):
    v = net(r, to, a, z)[0]; c = [net(shifted(k), to, a, z)[0] for k in ks]; print(f'{nm}: switch {v:.1f}% a year against 300 books with the same switches at shifted dates: mean {np.mean(c):.1f}, beats {np.mean(v > np.array(c))*100:.0f}%; time in momentum {L[a:z].mean()*100:.0f}%')
ep = np.flatnonzero(np.diff(L) == 1) + 1; X = []
for e in ep: z = min(e + 90, n); X.append((D[e], np.prod(1 + mom[e:z]) - 1, np.prod(1 + tech[e:z]) - 1, np.prod(1 + mk[e:z]) - 1))
d = np.array([x[1] - x[2] for x in X]); d2 = np.array([x[1] - x[3] for x in X]); print(f'{len(X)} entries 1964-2026: momentum minus tech {d.mean()*100:+.1f} pts per 90 sessions, t {d.mean()/d.std(ddof=1)*len(d)**.5:.1f}, ahead {np.mean(d>0)*100:.0f}%; minus market {d2.mean()*100:+.1f}, t {d2.mean()/d2.std(ddof=1)*len(d)**.5:.1f}, ahead {np.mean(d2>0)*100:.0f}%')
