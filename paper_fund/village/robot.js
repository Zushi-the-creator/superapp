// A robot with a human skeleton: pelvis, spine, neck, shoulders, elbows, wrists, hips, knees, ankles.
// Legs are solved from the feet (two-bone IK), so a planted foot never slides. Everything else is a pose that the joints follow softly.
import * as THREE from 'three';
const THIGH = .47, SHIN = .45, ANKLE = .1, HIP = 1.0, { sin, cos, PI, abs, min, max, exp, hypot, atan2, acos } = Math, lim = (v, a, b) => min(b, max(a, v)), soft = (x, a, b) => { const q = lim((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q); }, turn = d => ((d % (2 * PI)) + 3 * PI) % (2 * PI) - PI;

export function makeRobot(a, kit, i) {
  const { grp, ball, cyl, box, rbox, M, steel, rubber, shell, glass, paper, red, wood } = kit, g = grp(), P = grp(g);
  const cap = (r, l, m, x, y, z, p) => { const o = new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 4, 12), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; p.add(o); return o; };
  const enamel = new THREE.MeshPhysicalMaterial({ color: a.color, roughness: .34, metalness: .3, clearcoat: .8, clearcoatRoughness: .25 }), eye = M('#9ff5ea', .3, 0, { emissive: '#46e6d2', emissiveIntensity: 2.2 });
  // pelvis and spine
  const pelvis = grp(P, 0, HIP, 0); rbox(.42, .22, .3, .1, steel, 0, .02, 0, pelvis); rbox(.36, .1, .25, .05, rubber, 0, .13, 0, pelvis);
  const spine = grp(pelvis, 0, .14, 0); cap(.135, .1, rubber, 0, .09, 0, spine); const ribs = grp(spine, 0, .17, 0);
  const torso = rbox(.56, .5, .36, .16, enamel, 0, .24, 0, ribs); rbox(.64, .2, .3, .1, enamel, 0, .4, -.01, ribs); rbox(.3, .2, .04, .04, shell, 0, .28, .175, ribs); const heart = cyl(.04, .04, .03, eye, .08, .31, .195, ribs, 14); heart.rotation.x = PI / 2; for (let k = 0; k < 3; k++) box(.1, .016, .014, rubber, -.06, .33 - k * .04, .196, ribs); rbox(.34, .36, .12, .05, steel, 0, .26, -.2, ribs);
  // neck and head: screen face with eyes, brows and a mouth
  const neck = grp(ribs, 0, .5, 0); cyl(.065, .08, .14, rubber, 0, .04, 0, neck, 14); const head = grp(neck, 0, .1, .01); rbox(.44, .42, .42, .16, shell, 0, .2, 0, head); rbox(.36, .27, .08, .07, glass, 0, .2, .185, head); for (const s of [-1, 1]) { const e = cyl(.075, .075, .06, enamel, s * .235, .2, 0, head, 18); e.rotation.z = PI / 2; } cyl(.011, .011, .17, steel, .13, .47, -.05, head, 6); ball(.032, eye, .13, .57, -.05, head, 10);
  const face = grp(head, 0, .2, .229), eyes = [-.085, .085].map(x => { const e = new THREE.Mesh(new THREE.CapsuleGeometry(.03, .035, 4, 12), eye); e.position.set(x, .02, 0); e.scale.z = .35; face.add(e); return e; }), brows = [-.085, .085].map(x => { const b = new THREE.Mesh(new THREE.CapsuleGeometry(.008, .055, 3, 6), eye); b.rotation.z = PI / 2; b.position.set(x, .088, 0); face.add(b); return b; }), mouth = new THREE.Mesh(new THREE.TorusGeometry(.04, .007, 6, 14, 2.2), eye); mouth.rotation.z = PI + .47; mouth.position.set(0, -.04, 0); mouth.scale.y = .5; face.add(mouth);
  // arms: shoulder, elbow, wrist, a hand with four fingers and a thumb
  const arms = [-1, 1].map(s => { const sh = grp(ribs, s * .345, .41, 0); ball(.1, steel, 0, 0, 0, sh, 16); cap(.068, .19, enamel, 0, -.17, 0, sh); const el = grp(sh, 0, -.34, 0); ball(.062, rubber, 0, 0, 0, el, 12); cap(.054, .17, enamel, 0, -.15, 0, el); const wr = grp(el, 0, -.3, 0); rbox(.085, .1, .05, .022, shell, 0, -.05, 0, wr); const f = grp(wr, 0, -.1, 0), tip = grp(f, 0, -.046, 0); for (const x of [-.03, -.01, .01, .03]) { cap(.0095, .035, steel, x, -.022, 0, f); cap(.009, .026, steel, x, -.016, 0, tip); } const fingers = [[f, tip]], th = grp(wr, -s * .045, -.04, .01); th.rotation.z = -s * .6; cap(.011, .045, steel, 0, -.03, 0, th); return { sh, el, wr, fingers, s }; });
  // legs: hip, knee, ankle
  const legs = [-1, 1].map(s => { const hip = grp(P, s * .125, HIP, 0); ball(.095, steel, 0, 0, 0, hip, 14); cap(.083, THIGH - .2, enamel, 0, -THIGH / 2, 0, hip); const knee = grp(hip, 0, -THIGH, 0); ball(.077, rubber, 0, 0, 0, knee, 14); rbox(.1, .1, .05, .03, steel, 0, 0, .065, knee); cap(.066, SHIN - .2, enamel, 0, -SHIN / 2, 0, knee); const foot = grp(knee, 0, -SHIN, 0); ball(.055, steel, 0, 0, 0, foot, 12); rbox(.145, .09, .21, .04, rubber, 0, -.052, .0, foot); const toe = grp(foot, 0, -.06, .1); rbox(.14, .075, .13, .035, rubber, 0, 0, .05, toe); return { hip, knee, foot, toe, s }; });
  // what the hands hold
  const tool = grp(arms[1].wr, 0, -.07, .03); let held = 'tablet';
  if (a.key === 'redteam') { held = 'hammer'; cyl(.022, .022, .5, wood, 0, 0, .16, tool, 8).rotation.x = PI / 2; box(.11, .11, .24, steel, 0, 0, .4, tool).rotation.y = PI / 2; } else if (a.key === 'lab') { held = 'wrench'; box(.035, .03, .36, steel, 0, 0, .14, tool); cyl(.065, .065, .03, steel, 0, 0, .33, tool, 6); } else { const t = grp(tool, -.1, -.02, .07); t.rotation.set(1.05, 0, 0); rbox(.3, .02, .22, .01, rubber, 0, 0, 0, t); rbox(.265, .008, .185, .004, M('#bfeee6', .3, 0, { emissive: '#5fd6c6', emissiveIntensity: .55 }), 0, .014, 0, t); }
  const mail = grp(ribs, 0, .1, .42); mail.rotation.x = -.35; rbox(.36, .24, .025, .01, paper, 0, 0, 0, mail); cyl(.035, .035, .02, red, 0, -.01, .018, mail, 12).rotation.x = PI / 2; mail.visible = false;
  compact(g, new Set([torso, mouth, ...eyes, ...brows])); const size = .98 + (i * 7 % 5) * .025; g.scale.setScalar(1.12 * size); g.traverse(o => { o.userData.key = a.key; });
  return { g, P, pelvis, spine, ribs, torso, neck, head, face, eyes, brows, mouth, arms, legs, tool, held, mail, eye, size: 1.12 * size, q: {}, phase: i * .37, way: { arm: .85 + (i * 3 % 7) * .05, sway: .8 + (i * 5 % 4) * .15, pace: .94 + (i * 2 % 5) * .03 }, blink: 1 + i * .4, gaze: [0, 0], next: 0, act: 'type', until: 0, gt: null, strike: 0 };
}

// Parts that never move against each other become one mesh per material: a tenth of the drawing work.
function compact(root, keep) { const groups = []; root.traverse(o => { if (o.isGroup) groups.push(o); }); for (const g of groups) { const by = new Map(); for (const o of [...g.children]) if (o.isMesh && !keep.has(o) && !o.children.length) by.set(o.material, [...(by.get(o.material) || []), o]);
  for (const [m, L] of by) { if (L.length < 2) continue; const G = L.map(o => { o.updateMatrix(); const q = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone(); q.applyMatrix4(o.matrix); return q; }), out = new THREE.BufferGeometry(); for (const [n, k] of [['position', 3], ['normal', 3], ['uv', 2]]) { const A = new Float32Array(G.reduce((a, q) => a + q.attributes[n].array.length, 0)); let i = 0; for (const q of G) { A.set(q.attributes[n].array, i); i += q.attributes[n].array.length; } out.setAttribute(n, new THREE.BufferAttribute(A, k)); } const M = new THREE.Mesh(out, m); M.castShadow = M.receiveShadow = true; L.forEach(o => { g.remove(o); o.geometry.dispose(); }); g.add(M); } } }

const ZERO = { px: 0, py: 0, pz: 0, prx: 0, pry: 0, prz: 0, sx: 0, sy: 0, sz: 0, hx: 0, hy: 0, hz: 0, ax0: 0, ay0: 0, az0: .1, e0: -.25, w0: 0, c0: .35, ax1: 0, ay1: 0, az1: .1, e1: -.25, w1: 0, c1: .35, fx0: 0, fy0: 0, fz0: 0, fp0: 0, fx1: 0, fy1: 0, fz1: 0, fp1: 0, brow: 0, smile: .5, lid: 1 };
// Poses. a = forward (negative raises the arm), ay = turn inwards, az = away from the body, e = elbow (negative bends), w = wrist, c = finger curl. 0 = right-hand side of the picture is the left arm.
const hold = T => { T.ax1 = -.5; T.ay1 = -.35; T.e1 = -1.35; T.c1 = .9; T.w1 = .1; };
function work(r, T, t, rnd) { const b = r.bot;
  if (t > b.until) { const o = b.held === 'tablet' ? ['type', 'type', 'type', 'think', 'look', 'read', 'stretch'] : ['type', 'type', 'type', 'look', 'wipe']; let n = o[rnd() * o.length | 0]; if (b.act !== 'type' && n !== 'type') n = 'type'; b.act = n; b.until = t + (n === 'type' ? 4 + rnd() * 5 : 1.8 + rnd() * 2); b.t0 = t; }
  const p = t + r.ph, k = t - b.t0;
  if (b.held === 'hammer' && b.act === 'type') { // wind up slowly, strike fast, rebound
    const u = (k * .8) % 1, up = u < .55 ? soft(u, 0, .55) : u < .66 ? 1 - ((u - .55) / .11) ** 2 : .12 * sin((u - .66) / .34 * PI); b.strike = u > .655 && u < .8 ? (u - .655) / .145 : 0;
    T.ax1 = -.55 - up * 1.75; T.e1 = -.5 - up * 1.0; T.az1 = .15 + up * .2; T.w1 = -.35 * up; T.c1 = 1.5; T.sx = .3 - up * .34; T.sy = -.05 - up * .32; T.pry = .12 * up; T.py = -.09 + up * .05; T.ax0 = -.75; T.e0 = -.7; T.ay0 = .2; T.fz0 = .2; T.fz1 = -.14; T.fx0 = -.05; T.fx1 = .05; T.brow = -.5; T.fast = true; return [0, .62 - up * .2]; }
  b.strike = 0;
  if (b.held === 'wrench' && b.act === 'type') { const u = sin(p * 2.1); T.ax1 = -1.0 + u * .25; T.e1 = -.95 - u * .2; T.ay1 = -.15; T.w1 = .3 + u * .5; T.c1 = 1.5; T.sx = .22 + u * .03; T.sy = u * .1; T.pz = .02; T.ax0 = -1.05; T.e0 = -.75; T.ay0 = .2; T.c0 = .9; T.fz0 = .15; T.fz1 = -.1; T.py = -.05; T.brow = -.3; return [0, .45]; }
  if (b.held === 'tablet') hold(T); else { T.c1 = 1.3; T.e1 = -.4; }
  switch (b.act) {
    case 'think': T.ax0 = -.95; T.ay0 = .62; T.az0 = -.05; T.e0 = -2.2; T.w0 = -.25; T.c0 = .9; T.hz = .13; T.brow = .5; T.px = .05; return [.28, -.2];
    case 'look': T.ax0 = -.1; T.sy = .18 * sin(p * .7); T.brow = .3; return [.75 * sin(p * .8), -.05];
    case 'read': T.ax1 = -.72; T.e1 = -1.55; T.ax0 = -.72; T.ay0 = .4; T.e0 = -1.45; T.c0 = .8; T.brow = -.25; T.hz = .05 * sin(p * .5); return [.12 * sin(p * 2.2), .48];
    case 'stretch': { const u = sin(min(1, k / 2.6) * PI); T.ax0 = -2.75 * u; T.az0 = .1 + .45 * u; T.e0 = -.25 - .5 * u; T.ax1 = -.5 - .3 * u; T.sx = -.16 * u; T.hx = -.3 * u; T.lid = 1 - .8 * u; return [0, 0]; }
    case 'wipe': { const u = sin(min(1, k / 1.9) * PI); T.ax0 = -1.5 * u; T.ay0 = .6 * u; T.e0 = -.25 - 2.0 * u; T.w0 = .3 * sin(k * 7) * u; T.hx = .1; return [0, .1]; }
    default: { const burst = sin(p * .9) > -.55; T.ax0 = -.72; T.ay0 = .52; T.e0 = -1.28 + (burst ? sin(p * 11) * .035 : 0); T.w0 = burst ? .12 + sin(p * 15) * .13 : 0; T.c0 = .5 + (burst ? .25 * sin(p * 13) : 0); T.sx = .07; T.brow = -.15; T.type = burst; return [.07 * sin(p * 1.3), .5]; } } }
function walk(r, T, v) { const b = r.bot, A = soft(v, .05, 1.1), L = .62 + .4 * v, D = .62, S = D * L, s = b.size, f = 2 * PI * (b.phase - .31);
  for (const i of [0, 1]) { const u = (b.phase + i * .5) % 1; let z, y = 0, p;
    if (u < D) { const q = u / D; z = S * (.5 - q); p = q < .14 ? -.3 * (1 - q / .14) : q > .68 ? .75 * soft(q, .68, 1) : 0; } else { const w = (u - D) / (1 - D), e = w * w * (3 - 2 * w); z = S * (e - .5); y = .15 * sin(w * PI) * (1 - .35 * w); p = w < .35 ? .75 * (1 - soft(w, 0, .5)) : .75 * (1 - soft(w, 0, .5)) - .3 * soft(w, .55, 1); }
    y += p > 0 ? sin(p) * .15 : sin(-p) * .05; const back = p > 0 ? (1 - cos(p)) * .1 : 0; T['fz' + i] = (z / s + back) * A; T['fy' + i] = y * A; T['fp' + i] = p * A; T['fx' + i] = (i ? -1 : 1) * .045 * A; }
  const c = cos(2 * PI * b.phase); T.py = (-.05 + .04 * cos(2 * f)) * A; T.px = -.034 * cos(f) * A * b.way.sway; T.prz = .05 * cos(f) * A * b.way.sway; T.pry = .13 * c * A; T.sy = -.24 * c * A; T.sz = -.04 * cos(f) * A; T.sx = (.03 + .018 * v) * A;
  const w = b.way.arm * A, sw = .5 * w * c; T.ax0 = sw + .04; T.ax1 = -sw + .04; T.e0 = -.25 - .2 * w - max(0, -sw) * .8; T.e1 = -.25 - .2 * w - max(0, sw) * .8; T.az0 = T.az1 = .09; T.fast = true; }
function sit(r, T, t) { const p = t * .6 + r.ph; T.py = (.68 / r.bot.size) - HIP; T.pz = -.02; T.fz0 = .4 + .05 * sin(p * .11); T.fz1 = .36; T.fx0 = -.03; T.fx1 = .03; T.prx = -.08; T.sx = .17 + .03 * sin(p * .4); T.ax0 = T.ax1 = -.62; T.e0 = T.e1 = -.72; T.ay0 = .2; T.ay1 = -.2; T.az0 = T.az1 = .13; T.c0 = T.c1 = .5; T.sy = .05 * sin(p * .23); }

// One step of one robot. env: speed = its walking speed, turning = turn rate, sit, look = point of interest or null, rnd.
export function animate(r, t, dt, env) { const b = r.bot, T = { ...ZERO }, p = t + r.ph, v = env.speed, { rnd } = env; let gz = null, still = false;
  const sway = Math.tanh(1.6 * sin(p * .31) + .5 * sin(p * .83));   // standing: the weight moves from one leg to the other
  if (v > .03 || abs(env.turning) > .6) { const V_ = max(v, min(.55, abs(env.turning) * .16)); b.phase = (b.phase + dt * max(v, V_) / (.62 + .4 * V_)) % 1; walk(r, T, V_); gz = [lim(env.turning * .22, -.6, .6), .04]; }
  else if (env.sit) { sit(r, T, t); still = true; }
  else { still = true; T.px = sway * .055; T.prz = sway * .045; T.sz = -sway * .05; T.fz0 = .03; T.fz1 = -.03; T.ax0 = .05 + .02 * sin(p * .7); T.ax1 = .05; if (env.work) gz = work(r, T, t, rnd); }
  const carry = b.mail.visible; if (carry) { T.ax0 = T.ax1 = -.62; T.e0 = T.e1 = -.98; T.ay0 = .2; T.ay1 = -.2; T.az0 = T.az1 = .02; T.c0 = T.c1 = .9; }
  if (r.give > t) { const u = soft(1 - (r.give - t) / 1.5, 0, .35) * soft((r.give - t) / 1.5, 0, .25); T.ax0 = T.ax1 = -.62 - .75 * u; T.e0 = T.e1 = -.98 + .75 * u; T.ay0 = .2; T.ay1 = -.2; T.sx = .16 * u; T.c0 = T.c1 = .9 - .6 * u; T.smile = 1; T.brow = .5; b.mail.position.z = .42 + .2 * u; } else b.mail.position.z = .42;
  if (r.wave > t) { const u = soft((r.wave - t) / 1.5, 0, .2) * soft(1 - (r.wave - t) / 1.5, 0, .2); T.ax0 = T.ax0 * (1 - u) - 2.3 * u; T.az0 = .1 + .35 * u; T.e0 = T.e0 * (1 - u) + (-.75 + .35 * sin(t * 9)) * u; T.c0 *= 1 - u; T.smile = 1; T.brow = .6; }
  // gaze: the eyes jump first, the head follows, the shoulders help a little
  if (env.look) { gz ??= b.wander || [0, 0]; const dx = env.look.x - r.pos.x, dz = env.look.z - r.pos.z, y = turn(atan2(dx, dz) - b.g.rotation.y); if (abs(y) < 1.75) gz = [lim(y, -1.25, 1.25), lim((2.2 - env.look.y) / max(1, hypot(dx, dz)) * .8, -.5, .5)]; }
  else if (!gz) { if (t > b.next) { b.next = t + 1.5 + rnd() * 4; b.wander = [(rnd() - .5) * 1.3, (rnd() - .35) * .35]; } gz = b.wander || [0, 0]; }
  gz ??= [0, 0]; b.gaze[0] += (gz[0] - b.gaze[0]) * (dt ? 1 - exp(-dt * 22) : 1); b.gaze[1] += (gz[1] - b.gaze[1]) * (dt ? 1 - exp(-dt * 22) : 1);
  const q = b.q, body = T.pry + T.sy; T.sy += still ? gz[0] * .14 : 0; T.hy = lim(gz[0] * .9 - (still ? T.sy : body), -1.3, 1.3); T.hx += gz[1] - T.sx - T.prx; if (env.sleepy) { T.hx += .16 + .1 * sin(p * .35); T.lid = .42; }
  if (still) { T.sx += .012 * sin(p * 1.7); T.ax0 += .008 * sin(p * 1.7); } b.torso.scale.z = 1 + .022 * sin(p * (v > .5 ? 3.1 : 1.7));   // breath
  for (const k in ZERO) { const s = T.fast && !(k[0] === 'h') ? 26 : k[0] === 'h' ? 8 : k[0] === 'f' ? 12 : 7, e = dt ? 1 - exp(-dt * s) : 1; q[k] = q[k] === undefined ? T[k] : q[k] + (T[k] - q[k]) * e; }
  // joints
  b.pelvis.position.set(q.px, HIP + q.py, q.pz); b.pelvis.rotation.set(q.prx, q.pry, q.prz); b.spine.rotation.set(q.sx * .45, q.sy * .4, q.sz * .5 - q.prz); b.ribs.rotation.set(q.sx * .55, q.sy * .6, q.sz * .5); b.neck.rotation.set(q.hx * .35, q.hy * .35, q.hz * .4); b.head.rotation.set(q.hx * .65, q.hy * .65, q.hz * .6);
  for (const i of [0, 1]) { const A = b.arms[i], s = A.s; A.sh.rotation.set(q['ax' + i], q['ay' + i], s * q['az' + i]); A.el.rotation.x = q['e' + i]; A.wr.rotation.x = q['w' + i]; for (const [f, u] of A.fingers) { f.rotation.x = -q['c' + i] * .8; u.rotation.x = -q['c' + i]; }
    const G = b.legs[i], hx = G.s * .125, X = q.px + hx * cos(q.pry), Y = HIP + q.py + hx * sin(q.prz), Z = q.pz - hx * sin(q.pry); G.hip.position.set(X, Y, Z); const dx = hx + q['fx' + i] - X, dy = ANKLE + q['fy' + i] - Y, dz = q['fz' + i] - Z, R = THIGH + SHIN - .004, len = min(R, hypot(dx, dy, dz)), flex = PI - acos(lim((THIGH ** 2 + SHIN ** 2 - len * len) / (2 * THIGH * SHIN), -1, 1)), lead = acos(lim((THIGH ** 2 + len * len - SHIN ** 2) / (2 * THIGH * len), -1, 1)), h = -(atan2(dz, -dy) + lead); G.hip.rotation.set(h, 0, atan2(dx, hypot(dy, dz))); G.knee.rotation.x = flex; G.foot.rotation.x = q['fp' + i] - h - flex; G.toe.rotation.x = -max(0, q['fp' + i]) * .75; }
  // face
  if (t > b.blink) { b.shut = t + .13; b.blink = t + (rnd() < .18 ? .3 : 2 + rnd() * 4); } const lid = b.shut > t ? .08 : q.lid; for (const e of b.eyes) { e.scale.y += (lid - e.scale.y) * (dt ? 1 - exp(-dt * 40) : 1); } const ex = lim(b.gaze[0] - (b.neck.rotation.y + b.head.rotation.y), -1, 1) * .04; b.face.position.x = ex; b.face.position.y = .2 - lim(gz[1] - q.hx, -.5, .5) * .03;
  b.brows.forEach((w, i) => { w.position.y = .088 + q.brow * .022; w.rotation.z = PI / 2 + (i ? -1 : 1) * min(0, q.brow) * .5; }); b.mouth.scale.set(.7 + q.smile * .4, .25 + q.smile * .55, 1);
  b.eye.emissiveIntensity += ((env.sleepy ? .7 : 2.3) - b.eye.emissiveIntensity) * .08; b.tool.visible = env.work && !carry && !(r.give > t) && !env.sit; }
