import * as THREE from 'three';
import type { Biome } from '@dfend/shared';
import { tuning } from '../settings';
import { uniforms } from './materials';

/**
 * Ce qui fait respirer le décor : faisceaux de lumière entre les arbres et poussières en suspension
 * (pollen le jour, lucioles la nuit, braises sur la lave). Deux appels de dessin, tout bouge sur la carte graphique.
 */
const LOOKS: Record<Biome, { ray: number; rayForce: number; day: number; night: number; dayForce: number; nightForce: number; rise: number; size: number }> = {
  vallee: { ray: 0xffe9a8, rayForce: 0.3, day: 0xfff0a0, night: 0xd8ff5a, dayForce: 0.75, nightForce: 1.9, rise: 0.05, size: 0.055 },
  marais: { ray: 0xcfe8b0, rayForce: 0.25, day: 0xb8f07a, night: 0x9dff6a, dayForce: 1.1, nightForce: 2.1, rise: 0.03, size: 0.065 },
  cendre: { ray: 0xff9a5a, rayForce: 0.22, day: 0xff8a2a, night: 0xff7a1e, dayForce: 1.7, nightForce: 2.2, rise: 0.75, size: 0.06 },
};

const COUNT = 220;
const BOX = [46, 7, 46];

export class Ambiance {
  readonly group = new THREE.Group();
  private motes: THREE.Mesh;
  private rays: THREE.InstancedMesh | null = null;
  private center = { value: new THREE.Vector3() };
  private power = { value: 1 };
  private tint = { value: new THREE.Color() };
  private rayPower = { value: 1 };
  private a: THREE.Color;
  private b: THREE.Color;
  private look: (typeof LOOKS)[Biome];

  constructor(biome: Biome, spots: { x: number; y: number; z: number }[]) {
    const L = (this.look = LOOKS[biome]);
    this.a = new THREE.Color().setHex(L.day, THREE.LinearSRGBColorSpace);
    this.b = new THREE.Color().setHex(L.night, THREE.LinearSRGBColorSpace);

    // ---- poussières : un carré par grain, réparti dans une boîte qui suit la vue et se referme sur elle-même
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const n = Math.round(COUNT * tuning().fx), seed = new Float32Array(n * 4);
    for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
    g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 4));
    g.instanceCount = n;
    this.motes = new THREE.Mesh(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: uniforms.uTime, uCenter: this.center, uPower: this.power, uTint: this.tint, uRise: { value: L.rise }, uSize: { value: L.size }, uBox: { value: new THREE.Vector3(...BOX) } },
      vertexShader: /* glsl */ `
        attribute vec4 aSeed; uniform float uTime, uRise, uSize; uniform vec3 uCenter, uBox;
        varying vec2 vP; varying float vK;
        void main() {
          vP = position.xy;
          float t = uTime * (0.6 + 0.8 * aSeed.w), ph = aSeed.w * 40.0;
          vec3 p = aSeed.xyz * uBox + vec3(sin(t * 0.31 + ph) * 1.4 + uTime * 0.16, uRise * t + sin(t * 0.7 + ph) * 0.35, cos(t * 0.27 + ph * 1.7) * 1.4);
          vec3 o = vec3(uCenter.x - uBox.x * 0.5, 0.25, uCenter.z - uBox.z * 0.5);
          p = mod(p - o, uBox) + o;
          // apparaît et s'éteint doucement au ras du sol et en haut de la boîte ; chacun clignote à son rythme
          float h = (p.y - 0.25) / uBox.y;
          vK = smoothstep(0.0, 0.08, h) * (1.0 - smoothstep(0.55, 1.0, h)) * (0.35 + 0.65 * pow(0.5 + 0.5 * sin(t * 1.7 + ph), 2.0));
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          mv.xy += position.xy * uSize * (0.6 + 0.9 * aSeed.w) * max(1.0, -mv.z * 0.032) * min(1.0, -mv.z / 3.0);
          vK *= smoothstep(0.4, 1.6, -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: /* glsl */ `
        uniform vec3 uTint; uniform float uPower; varying vec2 vP; varying float vK;
        void main() {
          float r = length(vP);
          if (r > 1.0) discard;
          float core = 1.0 - smoothstep(0.12, 0.42, r), halo = pow(1.0 - r, 2.0) * 0.45;
          gl_FragColor = vec4(uTint * (core + halo) * vK * uPower, 1.0);
        }`,
    }));
    this.motes.frustumCulled = false;
    this.motes.renderOrder = 6;
    this.group.add(this.motes);

    // ---- faisceaux : bandes inclinées, tournées vers la caméra autour de leur axe
    const picks: typeof spots = [];
    for (const s of spots) if (picks.length < 18 && picks.every((p) => (p.x - s.x) ** 2 + (p.z - s.z) ** 2 > 42)) picks.push(s);
    if (!picks.length) return;
    const q = new THREE.PlaneGeometry(1, 1);
    q.translate(0, 0.5, 0);
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uTime: uniforms.uTime, uTint: { value: new THREE.Color().setHex(L.ray, THREE.LinearSRGBColorSpace) }, uPower: this.rayPower },
      vertexShader: /* glsl */ `
        uniform float uTime; varying vec2 vUv; varying float vK;
        void main() {
          vUv = uv;
          vec3 base = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          float w = instanceMatrix[0].x, h = instanceMatrix[1].y, id = base.x * 1.7 + base.z * 2.3;
          vec3 axis = normalize(vec3(-0.46, 1.0, -0.12));
          vec3 side = normalize(cross(axis, cameraPosition - base));
          vK = 0.55 + 0.45 * sin(uTime * 0.35 + id) * sin(uTime * 0.21 + id * 1.9);
          vec3 p = base + axis * position.y * h + side * position.x * w * (0.7 + 0.5 * position.y);
          gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uTime, uPower; uniform vec3 uTint; varying vec2 vUv; varying float vK;
        void main() {
          float x = abs(vUv.x - 0.5) * 2.0;
          float strands = 0.62 + 0.38 * sin(vUv.x * 17.0 + uTime * 0.23) * sin(vUv.x * 7.0 - uTime * 0.17);
          float a = pow(1.0 - x, 1.6) * strands * smoothstep(0.0, 0.22, vUv.y) * (1.0 - smoothstep(0.35, 1.0, vUv.y));
          gl_FragColor = vec4(uTint * a * vK * uPower, 1.0);
        }`,
    });
    const m = new THREE.Matrix4();
    this.rays = new THREE.InstancedMesh(q, mat, picks.length);
    picks.forEach((s, i) => this.rays!.setMatrixAt(i, m.makeScale(2.4 + (i % 4) * 0.9, 8.5 + (i % 3) * 1.8, 1).setPosition(s.x + 1.6, s.y, s.z + 0.8)));
    this.rays.frustumCulled = false;
    this.rays.renderOrder = 7;
    this.group.add(this.rays);
  }

  update(x: number, z: number, rain: number, night: number) {
    const L = this.look;
    this.center.value.set(x, 0, z);
    this.power.value = (L.dayForce + (L.nightForce - L.dayForce) * night) * (1 - 0.85 * rain);
    this.tint.value.copy(this.a).lerp(this.b, night);
    this.rayPower.value = L.rayForce * (1 - rain) * (1 - 0.72 * night);
    if (this.rays) this.rays.visible = this.rayPower.value > 0.01;
  }

  dispose() {
    this.motes.geometry.dispose();
    (this.motes.material as THREE.Material).dispose();
    if (this.rays) { this.rays.geometry.dispose(); (this.rays.material as THREE.Material).dispose(); this.rays.dispose(); }
  }
}
