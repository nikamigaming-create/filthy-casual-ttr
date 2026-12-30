// Authoring page: writes wall thumbnails through the local server started with --author.
import { Stage } from './stage.js';
const { items } = await (await fetch('catalog.json')).json();
const only = new URLSearchParams(location.search).get('only')?.split(',');
const canvas = document.getElementById('canvas'), stage = new Stage(canvas, { preserve: true });
stage.resize(720, 540, 1);
const failed = []; let done = 0;
for (const i of items) {
  if (only && !only.includes(i.id)) continue;
  try {
    stage.show(await stage.load(i.variants[i.cover ?? 0].url)); stage.floor.visible = i.floor !== false;
    stage.setLight((i.view?.[0] ?? 32) - 52);
    const f = stage.fit(i.view?.[0] ?? 32, i.view?.[1] ?? 16, 1.14);
    stage.camera.position.copy(f.dir).multiplyScalar(f.distance); stage.camera.lookAt(0, 0, 0); stage.render(); stage.render();
    const blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', 0.92));
    const ok = await fetch(`thumb/${i.id}`, { method: 'POST', headers: { 'X-Gallery': '1' }, body: blob }); if (!ok.ok) throw Error(ok.status);
  } catch (e) { failed.push(`${i.id}: ${e.message}`); }
  document.title = `${++done} captured`;
}
window.captured = { done, failed }; document.title = 'captured';
