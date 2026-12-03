"""
Write out/manifest.json (every built faction) and viewer.html, which loads the
GLBs on demand. Serve the models3d folder over http to view, e.g.
    python -m http.server 8765        (then open http://localhost:8765/viewer.html)
Runs under any Python, including Blender's.
"""
import glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

AGES = {0: "Kit tests", 1: "I · Ancient Legends", 2: "II · Classical Empires", 3: "III · The Age of Legends",
        4: "IV · Medieval Warfare", 5: "V · Exploration and Gunpowder", 6: "VI · Revolution and Empire",
        7: "VII · The World Wars", 8: "VIII · Cold War and Modern", 9: "IX · The Far Future"}

factions = []
for p in glob.glob(os.path.join(OUT, "*", "_info.json")):
    with open(p) as fh:
        factions.append(json.load(fh))
factions.sort(key=lambda f: (f["level"] if f["age"] else 9999))
with open(os.path.join(OUT, "manifest.json"), "w") as fh:
    json.dump({"ages": AGES, "factions": factions}, fh, indent=1)

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Army Unit Viewer</title>
<style>
 html,body{margin:0;height:100%;background:#2a2420;color:#eee;font:14px system-ui,sans-serif;overflow:hidden}
 #ui{position:absolute;top:10px;left:10px;right:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
 select,button{background:#3b322b;color:#f1e6d2;border:1px solid #6b5848;border-radius:6px;padding:5px 9px;font:inherit;cursor:pointer}
 button.on{background:#b0281f;border-color:#e07a5f}
 button.boss{border-color:#f0c64a;color:#ffe08a}
 .sep{width:1px;height:24px;background:#6b5848;margin:0 4px}
 #info{position:absolute;bottom:10px;left:10px;opacity:.8}
</style>
<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.170.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.170.0/examples/jsm/"}}</script>
</head><body>
<div id="ui"><select id="fac"></select><span class="sep"></span><span id="units" style="display:contents"></span>
<span class="sep"></span><span id="clips" style="display:contents"></span><button id="spin">Spin</button></div>
<div id="info">Drag to orbit · scroll to zoom</div>
<script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
const M = await (await fetch('out/manifest.json', {cache: 'no-store'})).json();
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(devicePixelRatio); renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x2a2420);
const cam = new THREE.PerspectiveCamera(35, 1, 0.05, 200);
const ctl = new OrbitControls(cam, renderer.domElement); ctl.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x5a4636, 1.6));
const sun = new THREE.DirectionalLight(0xfff1dd, 2.4); sun.position.set(3, 6, 4); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, {left:-10, right:10, top:10, bottom:-10}); scene.add(sun);
const ground = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.MeshStandardMaterial({color:0x6b5a46, roughness:1}));
ground.rotation.x = -Math.PI/2; ground.receiveShadow = true; scene.add(ground);
const loader = new GLTFLoader(), cache = {}, stage = new THREE.Group(); scene.add(stage);
let mixers = [], spin = false, clip = 'Idle', current = null;
const facSel = document.getElementById('fac'), unitsEl = document.getElementById('units'), clipsEl = document.getElementById('clips');
for (const [age, label] of Object.entries(M.ages)) {
  const fs = M.factions.filter(f => String(f.age) === age); if (!fs.length) continue;
  const g = document.createElement('optgroup'); g.label = label;
  fs.forEach(f => g.appendChild(new Option(`L${f.level} ${f.name}`, f.id))); facSel.appendChild(g);
}
const fac = id => M.factions.find(f => f.id === id);
async function load(f, u){ const key = f+'/'+u; if(!cache[key]) cache[key] = loader.loadAsync(`out/${f}/${u}.glb`); return cache[key]; }
['Idle','Walk','Attack'].forEach(c => { const b = document.createElement('button'); b.textContent = c; b.dataset.c = c;
  b.onclick = () => { clip = c; play(); }; clipsEl.appendChild(b); });
function play(){ [...clipsEl.children].forEach(b => b.classList.toggle('on', b.dataset.c === clip));
  mixers.forEach(({mx, anims}) => { mx.stopAllAction(); const a = anims.find(a => a.name === clip); if (a) mx.clipAction(a).play(); }); }
document.getElementById('spin').onclick = e => { spin = !spin; e.target.classList.toggle('on', spin); };
async function show(fid, list){
  const token = current = fid + list.join();
  const gl = await Promise.all(list.map(u => load(fid, u))); if (token !== current) return;
  stage.clear(); stage.rotation.y = 0; mixers = [];
  const objs = gl.map(g => { const o = SkeletonUtils.clone(g.scene); o.traverse(m => { if (m.isMesh) m.castShadow = true; });
    mixers.push({mx: new THREE.AnimationMixer(o), anims: g.animations}); return o; });
  const w = objs.map(o => { const b = new THREE.Box3().setFromObject(o); return Math.max(0.6, b.max.x - b.min.x) + 0.3; });
  const total = w.reduce((a,b) => a+b, 0); let x = 0;
  objs.forEach((o,i) => { o.position.x = x + w[i]/2 - total/2; x += w[i]; stage.add(o); });
  const box = new THREE.Box3().setFromObject(stage), size = box.getSize(new THREE.Vector3());
  const r = Math.max(size.x, size.y, size.z) * 0.7 + 0.8; ctl.target.set(0, size.y*0.45, 0);
  cam.position.set(r*0.45, size.y*0.7 + r*0.3, r*1.35);
  [...unitsEl.children].forEach(b => b.classList.toggle('on', list.length===1 && b.dataset.u===list[0]));
  play();
}
function pick(fid){ const F = fac(fid); unitsEl.innerHTML = '';
  const all = document.createElement('button'); all.textContent = 'All'; all.onclick = () => show(fid, F.units.map(u => u.id)); unitsEl.appendChild(all);
  F.units.forEach(u => { const b = document.createElement('button'); b.textContent = u.name; b.dataset.u = u.id;
    b.title = `${u.role || u.type} · ${u.tris} tris`; if (u.boss) b.classList.add('boss');
    b.onclick = () => show(fid, [u.id]); unitsEl.appendChild(b); });
  show(fid, F.units.map(u => u.id)); }
facSel.onchange = () => pick(facSel.value);
pick(facSel.value);
function resize(){ renderer.setSize(innerWidth, innerHeight); cam.aspect = innerWidth/innerHeight; cam.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => { const dt = clock.getDelta(); mixers.forEach(m => m.mx.update(dt));
  if (spin) stage.rotation.y += 0.006; ctl.update(); renderer.render(scene, cam); });
</script></body></html>"""

with open(os.path.join(HERE, "viewer.html"), "w", encoding="utf-8") as fh:
    fh.write(HTML)
print("wrote viewer.html + manifest with", len(factions), "factions")
