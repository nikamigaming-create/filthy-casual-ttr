// Shared renderer for the gallery and the montage.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export { THREE };
export const BACKDROPS = {
  dusk: { top: '#87949a', low: '#454e51', floor: '#2c3133' },
  day: { top: '#e9e7e0', low: '#bdbab0', floor: '#cfccc2' },
  black: { top: '#2b2f30', low: '#1a1c1c', floor: '#0b0c0c' },
};

function studio(renderer) {
  // Softboxes in a dim room: broad reflections without a downloaded HDR.
  const room = new THREE.Scene();
  room.background = new THREE.Color(0.17, 0.18, 0.19);
  const box = (x, y, z, w, h, power, tint = 0xffffff) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(tint).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m);
  };
  box(0, 9, 1, 9, 7, 6); box(-8, 3, 5, 4, 9, 7, 0xfff0dc); box(9, 2, 2, 3, 9, 4.5, 0xdcebff);
  box(3, 3, -9, 10, 3, 5, 0xe6f0ff); box(0, -8, 0, 16, 16, 0.35, 0xc9b79a); box(1, 1, 10, 12, 1.2, 2.4);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const map = pmrem.fromScene(room, 0.02).texture;
  pmrem.dispose();
  return map;
}

export class Stage {
  constructor(canvas, { preserve = false } = {}) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: preserve });
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1.2;
    this.scene = new THREE.Scene();
    this.scene.environment = studio(r); this.scene.environmentIntensity = 1.75;
    this.camera = new THREE.PerspectiveCamera(30, 1, 0.01, 60);
    this.key = new THREE.DirectionalLight(0xfff1df, 3.4); this.key.castShadow = true;
    this.key.shadow.mapSize.set(4096, 4096); this.key.shadow.radius = 5; this.key.shadow.normalBias = 0.006; this.key.shadow.bias = -0.0002;
    Object.assign(this.key.shadow.camera, { left: -1.5, right: 1.5, top: 1.5, bottom: -1.5, near: 0.5, far: 9 });
    this.rim = new THREE.DirectionalLight(0xcfe2ff, 1.9);
    this.scene.add(this.key, this.key.target, this.rim);
    this.setLight(-38);
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(30, 48, 32), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, toneMapped: false,
      uniforms: { top: { value: new THREE.Color() }, low: { value: new THREE.Color() } },
      vertexShader: 'varying vec3 p; void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'uniform vec3 top,low;varying vec3 p;void main(){float k=smoothstep(-.35,.55,p.y);float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)/255.;gl_FragColor=vec4(mix(low,top,k)+n,1.);}' }));
    this.sky.frustumCulled = false;
    this.floor = new THREE.Mesh(new THREE.CircleGeometry(9, 96), new THREE.ShadowMaterial({ opacity: 0.42 }));
    this.floor.rotation.x = -Math.PI / 2; this.floor.receiveShadow = true;
    this.scene.add(this.sky, this.floor);
    this.setBackdrop('dusk');
    this.holder = new THREE.Group(); this.scene.add(this.holder);
    const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: Math.min(8, r.capabilities.maxSamples) });
    this.composer = new EffectComposer(r, target);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.ao = new GTAOPass(this.scene, this.camera, 4, 4);
    this.ao.updateGtaoMaterial({ radius: 0.09, distanceExponent: 1.4, thickness: 0.6, scale: 1.15, samples: 16, distanceFallOff: 1, screenSpaceRadius: false });
    this.ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 4, radiusExponent: 1, rings: 2, samples: 16 });
    // The backdrop and shadow floor are not surfaces: leave them out of the contact shading.
    const hide = this.ao.overrideVisibility.bind(this.ao), restore = this.ao.restoreVisibility.bind(this.ao); let floor;
    this.ao.overrideVisibility = () => { hide(); floor = this.floor.visible; this.floor.visible = this.sky.visible = false; };
    this.ao.restoreVisibility = () => { restore(); this.floor.visible = floor; this.sky.visible = true; };
    this.composer.addPass(this.ao);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.14, 0.45, 2.6);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.loader = new GLTFLoader();
    this.cache = new Map(); this.mode = 'finished';
  }

  setBackdrop(name) {
    const b = BACKDROPS[name]; this.backdrop = name;
    // The sky bypasses scene tone mapping, so undo it here to land near the chosen colour.
    this.sky.material.uniforms.top.value.set(b.top); this.sky.material.uniforms.low.value.set(b.low);
    this.floor.material.opacity = name === 'day' ? 0.3 : name === 'black' ? 0.7 : 0.45;
  }

  setLight(degrees) {
    const a = THREE.MathUtils.degToRad(degrees); this.lightAngle = degrees;
    this.key.position.set(Math.sin(a) * 3, 3.4, Math.cos(a) * 3);
    this.rim.position.set(-Math.sin(a) * 4, 2.2, -Math.cos(a) * 4);
  }

  resize(w, h, ratio) {
    this.renderer.setPixelRatio(ratio); this.renderer.setSize(w, h, false);
    this.composer.setPixelRatio(ratio); this.composer.setSize(w, h);
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }

  async load(url) {
    if (this.cache.has(url)) return this.cache.get(url);
    const promise = this.loader.loadAsync(url).then(g => this.prepare(g.scene));
    this.cache.set(url, promise);
    while (this.cache.size > 14) {
      const old = this.cache.keys().next().value;
      const model = this.cache.get(old); this.cache.delete(old);
      model.then(m => { if (m !== this.model && !m.keep) this.dispose(m); }).catch(() => {});
    }
    promise.catch(() => this.cache.delete(url));
    return promise;
  }

  dispose(model) {
    model.traverse(o => {
      if (!o.isMesh) return;
      o.geometry.dispose();
      const m = o.userData.finished;
      for (const v of Object.values(m)) if (v?.isTexture) v.dispose();
      m.dispose();
    });
  }

  prepare(source) {
    source.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(source, true);
    const centre = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
    const k = 1 / (size.length() / 2 || 1), root = new THREE.Group(), meshes = [];
    source.traverse(o => { if (o.isMesh) meshes.push(o); });
    const fit = new THREE.Matrix4().makeScale(k, k, k).multiply(new THREE.Matrix4().makeTranslation(-centre.x, -centre.y, -centre.z));
    const max = this.renderer.capabilities.getMaxAnisotropy();
    for (const o of meshes) {
      const world = fit.clone().multiply(o.matrixWorld);
      o.removeFromParent(); world.decompose(o.position, o.quaternion, o.scale);
      const m = o.material; o.userData.finished = m; o.userData.home = o.position.clone();
      for (const v of Object.values(m)) if (v?.isTexture) v.anisotropy = max;
      if (m.isMeshStandardMaterial) m.envMapIntensity = 1;
      if (m.transparent) m.depthWrite = false;
      if (m.userData.additive) m.blending = THREE.AdditiveBlending;
      o.castShadow = !m.transparent && !m.isMeshBasicMaterial; o.receiveShadow = !m.isMeshBasicMaterial;
      o.geometry.computeBoundingBox();
      if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
      o.userData.out = o.geometry.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(world);
      root.add(o);
    }
    root.userData = { size: size.multiplyScalar(k), meshes };
    return root;
  }

  show(model) {
    this.holder.clear(); this.model = model; this.holder.add(model); this.holder.rotation.set(0, 0, 0);
    this.floor.position.y = -model.userData.size.y / 2 - 0.004;
    this.setMode(this.mode); this.explode(0);
  }

  explode(amount) {
    if (!this.model) return;
    for (const o of this.model.userData.meshes) o.position.copy(o.userData.home).addScaledVector(o.userData.out, amount);
  }

  setMode(mode) {
    this.mode = mode; if (!this.model) return;
    for (const o of this.model.userData.meshes) {
      const f = o.userData.finished;
      for (const c of [...o.children]) if (c.userData.wire) { o.remove(c); c.geometry.dispose(); c.material.dispose(); }
      if (o.userData.temp) { o.userData.temp.dispose(); o.userData.temp = null; }
      if (mode === 'finished') { o.material = f; continue; }
      let m;
      if (mode === 'clay' || mode === 'wire') m = new THREE.MeshStandardMaterial({ color: mode === 'clay' ? 0xb9afa0 : 0x59605f, roughness: 0.72, normalMap: mode === 'clay' ? f.normalMap : null, side: f.side });
      if (mode === 'paint') m = new THREE.MeshBasicMaterial({ map: f.map, color: f.color, vertexColors: f.vertexColors, side: f.side, transparent: f.transparent, alphaTest: f.alphaTest, opacity: f.opacity, toneMapped: false });
      if (mode === 'normals') m = new THREE.MeshNormalMaterial({ normalMap: f.normalMap, side: f.side });
      if (mode === 'wire') {
        const lines = new THREE.LineSegments(new THREE.WireframeGeometry(o.geometry), new THREE.LineBasicMaterial({ color: 0xbfe6df, transparent: true, opacity: 0.55 }));
        lines.userData.wire = true; lines.raycast = () => {}; o.add(lines);
        m.polygonOffset = true; m.polygonOffsetFactor = 1; m.polygonOffsetUnits = 1;
      }
      o.material = o.userData.temp = m;
    }
  }

  // Distance that frames the whole object from a direction, with padding.
  fit(azimuth, elevation, pad = 1.12) {
    const s = this.model.userData.size, a = THREE.MathUtils.degToRad(azimuth), e = THREE.MathUtils.degToRad(elevation);
    const dir = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
    const right = new THREE.Vector3(Math.cos(a), 0, -Math.sin(a)), up = new THREE.Vector3().crossVectors(dir, right);
    const tan = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)); let d = 0;
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) {
      const p = new THREE.Vector3(x * s.x / 2, y * s.y / 2, z * s.z / 2);
      const near = p.dot(dir);
      d = Math.max(d, near + Math.abs(p.dot(right)) * pad / (tan * this.camera.aspect), near + Math.abs(p.dot(up)) * pad / tan);
    }
    return { dir, distance: Math.max(d, 0.4) };
  }

  render() { this.composer.render(); }
}
