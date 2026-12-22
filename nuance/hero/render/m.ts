import * as THREE from 'three';
import {mergeVertices} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
export const LOOP_FRAMES = 450; // 15 s at 30 fps, seamless loop

type BlobSpec = {
  color: string;
  pos: [number, number, number];
  radius: number;
  drift: [number, number, number]; // integer cycles per loop => seamless
  phase: number;
  wobble: number;
  seed: number;
  spin: number; // whole turns per loop (sign = direction)
};

// Soft, salon-like pigments: peach, rose, lilac, honey, sage, cream
const COLORS = ['#ee8f72', '#d2699a', '#9d83de', '#e6b04f', '#86bb9c', '#f2b5a6'];

// Deterministic RNG so every render is identical
const rng = (seed: number) => () => {
  seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

// Visible area at z=0 is about 14.7 x 8.3 units (see camera below).
// A jittered 6 x 3 grid fills the whole background evenly.
const COLS = 6;
const ROWS = 3;
const W = 15.4;
const H = 8.8;
const BLOBS: BlobSpec[] = (() => {
  const r = rng(7);
  const out: BlobSpec[] = [];
  for (let cy = 0; cy < ROWS; cy++) {
    for (let cx = 0; cx < COLS; cx++) {
      const i = cy * COLS + cx;
      const depth = r(); // 0 = far, 1 = near
      out.push({
        color: COLORS[(i * 5 + cy) % COLORS.length],
        pos: [
          -W / 2 + ((cx + 0.15 + r() * 0.7) / COLS) * W,
          H / 2 - ((cy + 0.15 + r() * 0.7) / ROWS) * H,
          -2 + depth * 3,
        ],
        radius: 0.45 + depth * 0.85 + r() * 0.25,
        drift: [1, 1, 1],
        phase: r() * Math.PI * 2,
        wobble: 0.14 + r() * 0.12,
        seed: i + 1,
        spin: (r() < 0.5 ? -1 : 1),
      });
    }
  }
  return out;
})();


const q=new URLSearchParams(location.search);const w=+(q.get('w')||1920),h=+(q.get('h')||1080);
const gl=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});gl.setSize(w,h,false);
gl.toneMapping=THREE.ACESFilmicToneMapping;gl.setClearColor(new THREE.Color('#faf6f1'),1);
document.body.style.margin='0';document.body.append(gl.domElement);
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(38,w/h,.1,1000);cam.position.z=12;
scene.environment=new THREE.PMREMGenerator(gl).fromScene(new RoomEnvironment(),.04).texture;
scene.add(new THREE.AmbientLight('#fff',.55));const dl=new THREE.DirectionalLight('#fff',1.1);dl.position.set(4,6,6);scene.add(dl);
const raw=new THREE.IcosahedronGeometry(1,24);raw.deleteAttribute('normal');raw.deleteAttribute('uv');const G=mergeVertices(raw);const base=Float32Array.from(G.attributes.position.array as any);
const ms=BLOBS.map(s=>{const m=new THREE.Mesh(G.clone(),new THREE.MeshPhysicalMaterial({color:s.color,roughness:.12,clearcoat:1,clearcoatRoughness:.05,sheen:.15,sheenColor:new THREE.Color('#fff'),iridescence:.15,iridescenceIOR:1.3,envMapIntensity:.5}));scene.add(m);return m});
(window as any).draw=(frame:number)=>{const th=frame/LOOP_FRAMES*Math.PI*2;
BLOBS.forEach((sp,k)=>{const m=ms[k],p=m.geometry.attributes.position as any,s=sp.seed;
for(let i=0;i<p.count;i++){const x=base[i*3],y=base[i*3+1],z=base[i*3+2];
const d=Math.sin(x*2.1+s+th)*.5+Math.sin(y*2.7+s*2-th)*.35+Math.sin(z*3.3+s*3+th)*.3+Math.sin((x+y+z)*1.7+th)*.2;const f=1+sp.wobble*d;p.setXYZ(i,x*f,y*f,z*f)}
p.needsUpdate=true;m.geometry.computeVertexNormals();
m.position.set(sp.pos[0]+Math.sin(th+sp.phase)*.55,sp.pos[1]+Math.sin(th+sp.phase*1.3)*.45,sp.pos[2]+Math.sin(th+sp.phase*.7)*.3);
m.scale.setScalar(sp.radius);m.rotation.set(sp.phase+Math.sin(th+sp.phase)*.35,th*sp.spin,sp.phase)});
gl.render(scene,cam);return gl.domElement.toDataURL('image/jpeg',.95)};
