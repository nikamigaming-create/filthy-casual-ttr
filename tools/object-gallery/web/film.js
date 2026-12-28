// Montage renderer. Every frame is a pure function of time, cut to "Dust on the Dial" (0.56 s beat).
import { Stage, THREE } from './stage.js';

export const W = 1920, H = 1080, FPS = 60, BAR = 2.24;
const { items } = await (await fetch('catalog.json')).json();
const find = id => items.find(i => i.id === id);
const canvas = document.createElement('canvas'), stage = new Stage(canvas, { preserve: true });
stage.cache = new Map(); stage.resize(W, H, 1.5);
const out = document.getElementById('out'); out.width = W; out.height = H;
const pen = out.getContext('2d', { alpha: false });
const ease = x => x * x * (3 - 2 * x), mix = (a, b, k) => a + (b - a) * k, clamp = x => Math.min(1, Math.max(0, x));
const total = items.reduce((n, i) => n + i.variants.length, 0);

async function load(url) {  // Outside the viewer's small cache: the film keeps its cast loaded.
  const g = await stage.loader.loadAsync(url); return stage.prepare(g.scene);
}
async function lineup(id, versions, gap) {  // Several versions of one object side by side.
  const group = new THREE.Group(), meshes = [];
  for (const [n, v] of versions.entries()) {
    const m = await load(find(id).variants[v].url); m.position.x = (n - (versions.length - 1) / 2) * gap;
    m.position.y = m.userData.size.y / 2; group.add(m); meshes.push(...m.userData.meshes);
  }
  group.userData = { size: new THREE.Vector3(gap * versions.length, 1.8, 1), meshes, low: 0 }; return group;
}

// bars, object, version, camera from [azimuth, elevation, zoom] to the same, aim offset, title
const shots = [
  { bars: 1.5, id: 'logo', from: [-28, 6, 1.25], to: [10, 2, 0.98], card: true },
  { bars: 1, id: 'wrist-controls', from: [58, 34, 0.62], to: [22, 46, 0.95], aim: [0, .2, 0] },
  { bars: 1, id: 'field-controller', from: [70, 20, 0.7], to: [24, 34, 1] },
  { bars: .5, id: 'wrist-lamp', from: [178, 16, 0.62], to: [158, 22, 0.8], aim: [.2, .1, 0] },
  { bars: .5, id: 'controls-book', from: [-20, 6, 0.9], to: [8, 6, 0.95], pages: [0, 1, 2, 3] },
  { bars: 1, id: 'archery-copperhead', from: [168, 14, 0.5], to: [118, 24, 0.86] },
  { bars: .5, id: 'archery-recurve', from: [90, 4, 0.62], to: [64, 6, 0.95] },
  { bars: .5, id: 'targets', v: 2, from: [44, 6, 0.6], to: [16, 8, 0.92], aim: [0, .25, 0] },
  { bars: .5, id: 'saddle', from: [96, 14, 0.7], to: [122, 20, 0.9] },
  { bars: 1, id: 'barding', v: 2, from: [168, 8, 0.72], to: [122, 14, 0.95] },
  { bars: 1.5, id: 'fc27', from: [186, 4, 0.5], to: [136, 16, 0.8] },
  { bars: 1, id: 'cockpit', from: [146, 30, 0.86], to: [178, 38, 0.4] },
  { bars: 1.5, id: 'easy-pete', from: [206, 2, 0.42], to: [160, 6, 0.95], aim: [0, .6, 0], settle: true },
  { bars: 1, id: 'buttercup', from: [160, 4, 0.58], to: [122, 10, 0.95], aim: [0, .2, 0] },
  { bars: 1, id: 'protectrons', line: [4, 2, 0, 1, 3, 5, 6], gap: 1.0, from: [166, 5, 3.3], to: [176, 7, 8.1], pan: [2.2, 0] },
  { bars: 1, id: 'mutants', line: [2, 1, 0, 3, 4, 5], gap: 1.3, from: [194, 5, 3.3], to: [182, 7, 9], pan: [-2.4, 0] },
  { bars: 1, id: 'jeep', from: [168, 10, 0.72], to: [132, 16, 0.9], pages: [16, 4, 19, 1, 14, 11, 5, 15] },
  { bars: .5, id: 'motorcycle', from: [104, 5, 0.68], to: [122, 10, 0.92] },
  { bars: .5, id: 'sedan', from: [136, 13, 0.92], to: [154, 8, 0.7] },
  { bars: .5, id: 'pool-set', from: [2, 24, 0.66], to: [22, 34, 0.92] },
  { bars: .5, id: 'chalkboard', from: [-66, 6, 0.98], to: [-84, 4, 0.8] },
  { bars: .5, id: 'store-fronts', from: [14, 4, 0.92], to: [6, 4, 0.98], pages: [0, 1, 2, 3, 4, 5, 6, 7] },
  { bars: 1, id: 'wanderer', from: [8, 6, 0.5], to: [-26, 14, 0.86], aim: [0, .1, 0] },
  { bars: .5, id: 'astr0n1c', from: [150, 4, 0.72], to: [172, 5, 0.94] },
  { bars: 5, wall: true },
];
let clock = 0; for (const s of shots) { s.at = clock; s.length = s.bars * BAR; clock += s.length; }
export const LENGTH = clock;

let wall;
async function buildWall() {
  // Every version of every object, best-looking ones at the centre and repeated road sections at the rim.
  const group = new THREE.Group(), slots = [], rank = [], columns = 27;
  const order = ['easy-pete', 'fc27', 'buttercup', 'protectrons', 'archery-copperhead', 'barding', 'field-controller', 'wrist-controls', 'mutants', 'saddle', 'jeep', 'motorcycle', 'astr0n1c', 'logo', 'store-fronts', 'controls-book', 'targets', 'sedan', 'archery-recurve', 'signs', 'chalkboard', 'cockpit', 'pool-set', 'wrist-lamp', 'fleet', 'cellars', 'prints', 'mutant-armor'];
  items.forEach((i, k) => i.variants.forEach((v, n) => {
    const p = order.indexOf(i.id), dull = i.id === 'road-signs' ? 900 : i.id === 'stencils' ? 500 : 0;
    rank.push({ i, v, score: (p < 0 ? 60 + k : p) + n * (dull ? 1 : 13) + dull });
  }));
  rank.sort((a, b) => a.score - b.score);
  const rows = Math.ceil(rank.length / columns);
  for (let y = 0; y < rows; y++) for (let x = 0; x < columns; x++) {
    const px = x - (columns - 1) / 2, py = (rows - 1) / 2 - y; slots.push({ px, py, d: Math.hypot(px, py * 1.6) });
  }
  slots.sort((a, b) => a.d - b.d);
  // Textures can share one image, so shrink by image. The wall needs its own copies: the close-up shots keep theirs at full size.
  const shrink = new Map(); stage.cache.clear();
  let next = 0; const worker = async () => {
    while (next < rank.length) {
      const n = next++, { i, v } = rank[n], m = await load(v.url);
      for (const o of m.userData.meshes) {
        o.castShadow = o.receiveShadow = false; const f = o.userData.finished;
        for (const [k, t] of Object.entries(f)) if (t?.isTexture && (shrink.has(t.source) || t.image && Math.max(t.image.width, t.image.height) > 512)) {
          if (!shrink.has(t.source)) {
            const s = 512 / Math.max(t.image.width, t.image.height), c = new OffscreenCanvas(t.image.width * s, t.image.height * s);
            c.getContext('2d').drawImage(t.image, 0, 0, c.width, c.height); shrink.set(t.source, new THREE.Source(c.transferToImageBitmap())); t.image.close?.();
          }
          const small = t.clone(); small.source = shrink.get(t.source); small.needsUpdate = true; t.dispose(); f[k] = small;
        }
      }
      const cell = new THREE.Group(), [az, el] = i.view ?? [32, 16];
      cell.add(m); m.rotation.y = THREE.MathUtils.degToRad(-az); cell.rotation.x = THREE.MathUtils.degToRad(Math.min(el, 40));
      cell.position.set(slots[n].px * 1.42, slots[n].py * 1.42, 0); cell.scale.setScalar(0.76); cell.userData = { m, base: m.rotation.y, d: slots[n].d }; group.add(cell);
      state.textContent = `Wall ${n + 1} of ${rank.length}`;
    }
  };
  await Promise.all(Array.from({ length: 6 }, worker));
  group.userData = { size: new THREE.Vector3(columns * 1.42, rows * 1.42, 1), meshes: [] };
  return group;
}

const state = document.getElementById('state');
export async function prepare(only) {
  await document.fonts.ready;
  for (const [n, s] of shots.entries()) {
    if (only && !only.includes(n)) continue; if (s.model || s.models) continue; state.textContent = `Loading shot ${n + 1}`;
    if (s.wall) { wall ??= await buildWall(); s.model = wall; }
    else if (s.line) s.model = await lineup(s.id, s.line, s.gap);
    else if (s.pages) { s.models = []; for (const v of s.pages) s.models.push(await load(find(s.id).variants[v].url)); }
    else s.model = await load(find(s.id).variants[s.v ?? 0].url);
  }
  state.textContent = 'Loaded';
}

const names = { protectrons: 'Seven Protectrons', mutants: 'Super mutant races', jeep: 'Jeep, twenty paint jobs', barding: 'Bighorner armor', targets: 'Archery range', saddle: 'Bighorner saddle', fc27: 'FC-27 aircraft', buttercup: 'Giddyup Buttercup', motorcycle: 'Refitted motorcycle', sedan: 'Corvega sedan', 'pool-set': 'Pool hall', chalkboard: 'Scoring chalkboard', 'wrist-controls': 'Wrist controls', 'store-fronts': 'The Long Haul, store fronts' };
const setFont = px => { pen.font = `${px}px "Rockwell Extra Bold", Rockwell, serif`; };
export function draw(time) {
  const s = shots.findLast(x => time >= x.at - 1e-6) ?? shots[0], t = time - s.at, k = clamp(t / s.length);
  const model = s.models ? s.models[Math.min(s.models.length - 1, Math.floor(k * s.models.length))] : s.model;
  if (stage.model !== model) {
    stage.holder.clear(); stage.model = model; stage.holder.add(model);
    stage.floor.visible = !s.wall && find(s.id).floor !== false;
    stage.floor.position.y = (model.userData.low ?? -model.userData.size.y / 2) - 0.004;
  }
  const cam = stage.camera;
  if (s.wall) {
    stage.renderer.shadowMap.enabled = false; stage.ao.enabled = false;
    const e = ease(clamp(k / 0.66)), z = mix(3.6, 41, e ** 1.5);
    cam.near = 0.5; cam.far = 90; cam.position.set(mix(-1.2, 0, e), mix(0.5, 0, e), z); cam.lookAt(mix(-0.4, 0, e), 0, 0); cam.updateProjectionMatrix();
    stage.setLight(-32);
    for (const c of model.children) c.userData.m.rotation.y = c.userData.base + Math.sin(t * 0.9 + c.userData.d * 0.35) * 0.55;
  } else {
    stage.renderer.shadowMap.enabled = true; stage.ao.enabled = true;
    const e = s.settle ? 1 - (1 - k) ** 2.2 : mix(k, ease(k), 0.5), [a, l, zoom] = s.from.map((x, n) => mix(x, s.to[n], e));
    let f;
    if (s.line) {
      const az = THREE.MathUtils.degToRad(a), el = THREE.MathUtils.degToRad(l);
      f = { dir: new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)), distance: 1 };
    } else f = stage.fit(a, l, 1.18);
    const aim = new THREE.Vector3(...(s.aim ?? [0, 0, 0])).multiplyScalar(clamp((1 - zoom) * 2.2)); if (s.line) aim.set(mix(s.pan[0], s.pan[1], e), mix(1.05, 0.84, e), 0);
    cam.near = 0.02; cam.far = 60; cam.position.copy(f.dir).multiplyScalar(f.distance * zoom).add(aim); cam.lookAt(aim); cam.updateProjectionMatrix();
    stage.setLight((s.from[0] + s.to[0]) / 2 - 50);
  }
  stage.render(); pen.imageSmoothingQuality = 'high'; pen.drawImage(canvas, 0, 0, W, H);
  // Lettering
  pen.textBaseline = 'alphabetic'; pen.shadowColor = 'rgba(0,0,0,.55)'; pen.shadowBlur = 18;
  if (s.card) {
    const g = pen.createLinearGradient(0, H - 330, 0, H); g.addColorStop(0, 'rgba(10,13,14,0)'); g.addColorStop(1, 'rgba(10,13,14,.85)'); pen.shadowBlur = 0; pen.fillStyle = g; pen.fillRect(0, H - 330, W, 330); pen.shadowBlur = 18;
    pen.globalAlpha = clamp((t - 0.5) / 0.5); pen.textAlign = 'center'; pen.fillStyle = '#f0ece0'; setFont(74); pen.fillText('Everything we modded', W / 2, H - 92); pen.globalAlpha = 1;
  } else if (s.wall) {
    const on = clamp((t - s.length * 0.75) / 0.6);
    if (on) {
      pen.shadowBlur = 0; pen.fillStyle = `rgba(12,15,16,${0.62 * on})`; pen.fillRect(0, H / 2 - 150, W, 300); pen.globalAlpha = on; pen.textAlign = 'center';
      pen.fillStyle = '#f0ece0'; setFont(104); pen.fillText('Filthy Casuals', W / 2, H / 2 + 6);
      pen.fillStyle = '#7cc4ba'; pen.font = '600 42px "Segoe UI"'; pen.fillText(`${items.length} objects, ${total} models`, W / 2, H / 2 + 84); pen.globalAlpha = 1;
    }
  } else {
    const g = pen.createRadialGradient(0, H, 0, 0, H, 760); g.addColorStop(0, 'rgba(10,13,14,.8)'); g.addColorStop(1, 'rgba(10,13,14,0)'); pen.shadowBlur = 0; pen.fillStyle = g; pen.fillRect(0, H - 760, 760, 760); pen.shadowBlur = 18;
    pen.globalAlpha = clamp(t / 0.12); pen.textAlign = 'left'; pen.fillStyle = '#f0ece0'; setFont(56); pen.fillText(names[s.id] ?? find(s.id).title, 84, H - 84); pen.globalAlpha = 1;
  }
  pen.shadowBlur = 0;
  const dark = Math.max(clamp(1 - time / 0.4), clamp((time - LENGTH + 0.9) / 0.8)); if (dark) { pen.fillStyle = `rgba(0,0,0,${dark})`; pen.fillRect(0, 0, W, H); }
}

export async function record(from = 0, to = LENGTH) {
  const parts = []; let error;
  const enc = new VideoEncoder({ output: c => { const b = new Uint8Array(c.byteLength); c.copyTo(b); parts.push(b); }, error: e => { error = e; } });
  const config = { codec: 'avc1.640033', width: W, height: H, framerate: FPS, bitrate: 48e6, bitrateMode: 'variable', latencyMode: 'quality', avc: { format: 'annexb' } };
  if (!(await VideoEncoder.isConfigSupported(config)).supported) throw Error('H.264 encoding is not available here');
  enc.configure(config); const first = Math.round(from * FPS), last = Math.round(to * FPS), begun = performance.now();
  for (let n = first; n < last; n++) {
    if (error) throw error; draw(n / FPS);
    const f = new VideoFrame(out, { timestamp: Math.round((n - first) * 1e6 / FPS), duration: Math.round(1e6 / FPS) }); enc.encode(f, { keyFrame: (n - first) % 120 === 0 }); f.close();
    while (enc.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 1));
    if (n % 30 === 0) { state.textContent = `Frame ${n - first} of ${last - first}`; await new Promise(r => setTimeout(r, 0)); }
  }
  await enc.flush(); enc.close(); if (error) throw error;
  const r = await fetch('film', { method: 'POST', headers: { 'X-Gallery': '1' }, body: new Blob(parts) }); if (!r.ok) throw Error('Server refused the film: ' + r.status);
  state.textContent = 'Recorded'; return { frames: last - first, seconds: (performance.now() - begun) / 1000, bytes: parts.reduce((n, p) => n + p.length, 0) };
}
Object.assign(window, { film: { prepare, draw, record, shots, LENGTH, stage, out } });
