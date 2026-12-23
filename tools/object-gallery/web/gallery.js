import { Stage, THREE } from './stage.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = id => document.getElementById(id);
const count = n => n.toLocaleString('en-US');
const { items, groups } = await (await fetch('catalog.json')).json();
const origin = { scratch: 'Made from scratch', derived: 'Modified from existing models' };
const models = items.flatMap(i => i.variants);
$('totals').textContent = `${items.length} objects, ${count(models.length)} models counting every version, ${count(models.reduce((n, v) => n + v.tris, 0))} triangles.`;

let made = '', order = items;
function wall() {
  const words = $('search').value.toLowerCase().trim();
  order = items.filter(i => (!made || i.made === made) && (!words || (i.title + ' ' + i.group + ' ' + i.blurb).toLowerCase().includes(words)));
  $('groups').replaceChildren(...groups.flatMap(g => {
    const list = order.filter(i => i.group === g); if (!list.length) return [];
    const h = document.createElement('h3'); h.textContent = g;
    const grid = document.createElement('div'); grid.className = 'grid';
    for (const i of list) {
      const b = document.createElement('button'); b.className = 'card';
      const img = new Image(); img.loading = 'lazy'; img.alt = ''; img.src = `thumbs/${i.id}.jpg`;
      const s = document.createElement('span'); s.textContent = i.title;
      const n = document.createElement('small'); n.textContent = i.variants.length > 1 ? `${i.variants.length} versions` : `${count(i.variants[0].tris)} triangles`;
      b.append(img, s, n); b.onclick = () => { location.hash = i.id; }; grid.append(b);
    }
    return [h, grid];
  }));
  if (!order.length) { const p = document.createElement('p'); p.className = 'none'; p.textContent = 'Nothing matches. Try a shorter word or choose Everything.'; $('groups').append(p); }
}
$('search').oninput = wall;
const press = (box, b) => { for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', x === b); };
$('made').onclick = e => { const b = e.target.closest('button'); if (!b) return; made = b.dataset.made; press($('made'), b); wall(); };
wall();

let stage, controls, item, variant, ticket = 0, dirty = 0, glide = null, last = 0;
const wake = () => { dirty = 3; };
function start() {
  stage = new Stage($('canvas'));
  controls = new OrbitControls(stage.camera, $('canvas'));
  Object.assign(controls, { enableDamping: true, dampingFactor: 0.07, zoomToCursor: true, minDistance: 0.03, maxDistance: 14, autoRotateSpeed: 1.6 });
  controls.addEventListener('change', wake); controls.addEventListener('start', () => { glide = null; });
  new ResizeObserver(size).observe($('canvas')); size();
  requestAnimationFrame(tick);
}
function size() {
  const w = $('canvas').clientWidth, h = $('canvas').clientHeight; if (!w || !h) return;
  stage.resize(w, h, Math.min(3, Math.max(1.5, devicePixelRatio * 1.25))); wake();
}
function tick(now) {
  requestAnimationFrame(tick); if ($('viewer').hidden) return;
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (glide) {
    glide.t = Math.min(1, glide.t + dt / 0.55); const k = 1 - (1 - glide.t) ** 3;
    stage.camera.position.lerpVectors(glide.from, glide.to, k); controls.target.lerpVectors(glide.at, glide.look, k);
    if (glide.t === 1) glide = null; wake();
  }
  controls.update(dt);
  const near = stage.camera.position.distanceTo(controls.target);
  stage.camera.near = Math.max(0.002, near * 0.02); stage.camera.updateProjectionMatrix();
  if (dirty > 0) { dirty--; stage.render(); }
}
function home() {
  const f = stage.fit(item.view?.[0] ?? 32, item.view?.[1] ?? 16);
  stage.camera.position.copy(f.dir).multiplyScalar(f.distance); controls.target.set(0, 0, 0); glide = null; controls.update(); wake();
}
async function open(id, v = 0) {
  item = items.find(i => i.id === id); if (!item) return close();
  $('wall').hidden = true; $('viewer').hidden = false; if (!stage) start();
  document.title = `${item.title} | Filthy Casuals object gallery`;
  $('title').textContent = item.title; $('origin').textContent = origin[item.made]; $('blurb').textContent = item.blurb;
  $('variantRow').hidden = item.variants.length < 2;
  $('variant').replaceChildren(...item.variants.map((x, n) => new Option(x.label || item.title, n)));
  await pick(v, true);
}
async function pick(n, reframe) {
  const mine = ++ticket; variant = item.variants[n]; $('variant').value = n; $('loading').textContent = 'Loading'; $('loading').classList.add('on');
  const cm = x => { const c = x * 1.428; return c >= 100 ? (c / 100).toFixed(c >= 1000 ? 0 : 1) + ' m' : c.toFixed(c < 10 ? 1 : 0) + ' cm'; };
  const facts = [['Triangles', count(variant.tris)], ['Vertices', count(variant.verts)], ['Parts', count(variant.parts)], ['Largest texture', variant.texmax ? variant.texmax + ' px' : 'None, plain colour']];
  if (item.units === 'game' && variant.size) facts.push(['Size in game', variant.size.map(cm).join(' × ')]);
  if (variant.note) facts.push(['Note', variant.note]);
  facts.push(['Source', variant.files.length > 1 ? `${variant.files[0].split('/').pop()} and ${variant.files.length - 1} more` : variant.files[0].split('/').pop()]);
  $('facts').replaceChildren(...facts.flatMap(([a, b]) => { const t = document.createElement('dt'), d = document.createElement('dd'); t.textContent = a; d.textContent = b; return [t, d]; }));
  try {
    const model = await stage.load(variant.url); if (mine !== ticket) return;
    stage.show(model); aim(); $('explode').value = 0; $('explodeRow').hidden = variant.parts < 2;
    stage.floor.visible = item.floor !== false; if (reframe) home(); wake(); $('loading').classList.remove('on');
  } catch (e) { if (mine === ticket) $('loading').textContent = 'This model could not be loaded. Rebuild the gallery and try again.'; console.error(e); }
}
function close() { $('viewer').hidden = true; $('wall').hidden = false; document.title = 'Filthy Casuals object gallery'; }
const route = () => { const id = decodeURIComponent(location.hash.slice(1)); id ? open(id) : close(); };
addEventListener('hashchange', route); route();
const step = d => { const list = order.length ? order : items, at = list.indexOf(item); location.hash = list[(at + d + list.length) % list.length].id; };
$('back').onclick = () => { location.hash = ''; }; $('prev').onclick = () => step(-1); $('next').onclick = () => step(1);
$('variant').onchange = e => pick(+e.target.value, item.reframe !== false);
$('modes').onclick = e => { const b = e.target.closest('button'); if (b) { press($('modes'), b); stage.setMode(b.dataset.mode); wake(); } };
$('drops').onclick = e => { const b = e.target.closest('button'); if (b) { press($('drops'), b); stage.setBackdrop(b.dataset.drop); wake(); } };
$('explode').oninput = e => { stage.explode(+e.target.value); wake(); };
const aim = () => stage.setLight((item.view?.[0] ?? 32) + +$('light').value);
$('light').oninput = () => { aim(); wake(); };
$('reset').onclick = home;
$('spin').onclick = () => { controls.autoRotate = !controls.autoRotate; $('spin').setAttribute('aria-pressed', controls.autoRotate); wake(); };
$('shot').onclick = () => {
  const w = $('canvas').clientWidth, h = $('canvas').clientHeight, ratio = 3840 / w;
  stage.resize(w, h, ratio); stage.render();
  $('canvas').toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `${item.id}.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); });
  size();
};
const ray = new THREE.Raycaster(), spot = new THREE.Vector2();
const hit = e => { const r = $('canvas').getBoundingClientRect(); spot.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); stage.camera.updateMatrixWorld(); stage.model?.updateWorldMatrix(true, true); ray.setFromCamera(spot, stage.camera); return stage.model && ray.intersectObject(stage.model, true)[0]; };
let hoverAt = 0;
$('canvas').addEventListener('pointermove', e => {
  if (e.buttons || performance.now() - hoverAt < 60) { if (e.buttons) $('part').style.opacity = 0; return; } hoverAt = performance.now();
  const h = hit(e), p = $('part'); p.style.opacity = h && h.object.name ? 1 : 0;
  if (h) { p.textContent = h.object.name.replace(/^FC\w{0,4}_/, '').replace(/_/g, ' '); p.style.left = e.clientX + 14 + 'px'; p.style.top = e.clientY + 14 + 'px'; }
});
$('canvas').addEventListener('pointerleave', () => { $('part').style.opacity = 0; });
$('canvas').addEventListener('dblclick', e => {
  const h = hit(e); if (!h) return;
  const dir = stage.camera.position.clone().sub(h.point), d = Math.max(0.12, dir.length() * 0.38);
  glide = { t: 0, from: stage.camera.position.clone(), to: h.point.clone().addScaledVector(dir.normalize(), d), at: controls.target.clone(), look: h.point.clone() };
});
addEventListener('keydown', e => {
  if ($('viewer').hidden || /INPUT|SELECT/.test(e.target.tagName)) return;
  if (e.key === 'ArrowLeft') step(-1); else if (e.key === 'ArrowRight') step(1); else if (e.key === 'Escape') location.hash = ''; else if (e.key === 'f') home();
});
