// Rand des Modells: Die Straße läuft links und rechts weiter und löst sich im Hintergrund auf, und was auf ihr fährt, mit ihr. Nichts wird mehr durchgeschnitten.
import * as THREE from 'three';
import { X0, X1, STRASSE } from './masse';

/** So weit jenseits der Kante ist alles verschwunden: auf der Straße, daneben (dort ist kein Boden mehr) */
export const AUS = 3.0, AUS_WIESE = 0.9;
const WELT = /* glsl */ `
  vec4 rw = vec4(transformed, 1.);
  #ifdef USE_INSTANCING
    rw = instanceMatrix * rw;
  #endif
  vRand = (modelMatrix * rw).xyz;`;
export const RAND_GLSL = /* glsl */ `
  float randSicht(vec3 p){
    float d = max(${X0.toFixed(1)} - p.x, p.x - ${X1.toFixed(1)});
    float weit = mix(${AUS_WIESE.toFixed(2)}, ${AUS.toFixed(2)}, smoothstep(${(STRASSE - 0.9).toFixed(2)}, ${(STRASSE - 0.2).toFixed(2)}, p.z));
    return 1. - smoothstep(weit * .3, weit, d);
  }`;
/** Deckende Farben mischen sich vormultipliziert über das schon gezeichnete Grundstück; Tiefe wird geschrieben, darum bleibt das Innere der Maschine verdeckt */
export const mischen = (m: THREE.Material) => { m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; return m; };
const ENDE = (durchsichtig: boolean) => (durchsichtig ? 'gl_FragColor.a *= randSicht(vRand);' : 'float rs = randSicht(vRand); if (rs < .004) discard; gl_FragColor = vec4(gl_FragColor.rgb * rs, rs);');

/** Schatten nur, wo auch die Maschine noch da ist */
const tiefe = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); tiefe.onBeforeCompile = (s) => {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRand;').replace('#include <project_vertex>', `#include <project_vertex>\n${WELT}`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vRand;\n${RAND_GLSL}`).replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (randSicht(vRand) < .8) discard;');
}; tiefe.customProgramCacheKey = () => 'randtiefe';
const neu = new Map<THREE.Material, THREE.Material>();
/** Maschinen und Leute blenden am Rand des Modells weich aus */
export const ausblenden = (g: THREE.Object3D) => g.traverse((o) => {
  const m = o as THREE.Mesh; if (!m.isMesh) return; const a = m.material as THREE.Material;
  if (!neu.has(a)) {
    const c = a.clone(), t = a.transparent; if (!t) mischen(c); c.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRand;').replace('#include <project_vertex>', `#include <project_vertex>\n${WELT}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vRand;\n${RAND_GLSL}`).replace('#include <dithering_fragment>', `#include <dithering_fragment>\n${ENDE(t)}`);
    };
    c.customProgramCacheKey = () => 'rand' + t; neu.set(a, c); neu.set(c, c);
  }
  m.material = neu.get(a)!; m.renderOrder = 2; if (m.castShadow) m.customDepthMaterial = tiefe;
});
