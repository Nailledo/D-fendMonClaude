import * as THREE from 'three';
import { allege } from '../art/models';
import { TORCH_R, type Biome } from '@dfend/shared';
import { CLOUD_GLSL, CLOUD_TINT, LAMPS, uniforms } from './materials';

/**
 * Le sol : une herbe épaisse et bombée, un chemin creusé dedans avec un bord arrondi, des mares au fond d'une petite plage.
 *
 * Tout part de quatre champs calculés sur une grille fine (4 points par unité) et rangés dans une texture :
 *   R : distance au bord de l'herbe (positive sur l'herbe, négative sur la terre et le sable)
 *   G : distance à la rive des mares (négative dans l'eau)
 *   B : relief doux (collines, ondulations), sans le bord arrondi
 *   A : distance à l'emplacement de tour le plus proche
 * Le maillage, la hauteur des personnages et l'éclairage par pixel lisent les mêmes champs : ils ne peuvent pas se contredire.
 */

const RES = 4;
/**
 * Profondeur du chemin sous l'herbe, largeur du bord arrondi. La pente reste sous 45° : vu d'en haut, le bord ne se cache
 * jamais lui-même, donc son contour est dessiné au pixel près par le shader et pas par les facettes du maillage.
 */
const DEPTH = 0.17, LIP = 0.5;
/** distance entre la rive et l'herbe : la plage */
const BEACH = 0.5;
/** niveau de l'eau */
export const WATER_Y = -0.27;

export function hash(x: number, z: number) {
  const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453;
  return s - Math.floor(s);
}
export function noise(x: number, z: number) {
  const ix = Math.floor(x), iz = Math.floor(z);
  const fx = x - ix, fz = z - iz;
  const u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
  const a = hash(ix, iz), b = hash(ix + 1, iz), c = hash(ix, iz + 1), d = hash(ix + 1, iz + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function smooth(a: number, b: number, x: number) {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}
/** minimum à raccord arrondi : deux chemins qui se rejoignent se fondent */
function smin(a: number, b: number, k: number) {
  const h = Math.max(k - Math.abs(a - b), 0) / k;
  return Math.min(a, b) - h * h * k * 0.25;
}

/** Profil du bord : creux à 0, arrondi, léger bourrelet d'herbe, puis plat. */
function lip(e: number) {
  if (e <= 0) return -DEPTH;
  const t = Math.min(1, e / LIP), q = 1 - t;
  return DEPTH * (1 - q * q * q) - DEPTH + 0.045 * smooth(0, 0.45, e) * (1 - smooth(0.45, 1.5, e));
}
/** fond des mares */
const bowl = (p: number) => 0.16 * smooth(0.34, 0.06, p) + 0.55 * smooth(0.0, -1.8, p);

export interface GroundInput {
  w: number;
  h: number;
  /** largeur du chemin / 2 */
  half: number;
  paths: { xs: ArrayLike<number>; zs: ArrayLike<number>; from: number; count: number }[];
  pools: [number, number, number][];
  slots: { x: number; z: number }[];
  /** relief doux en (x, z), `dp` : distance au chemin, `ds` : distance à l'emplacement le plus proche */
  relief: (x: number, z: number, dp: number, ds: number) => number;
  /** 1 : le chemin est creusé ; 0 : il affleure (pont-levis, galerie) */
  carve: (x: number, z: number) => number;
  /** taille des plus petites mailles au bord du chemin */
  fine: number;
}

export class Ground {
  readonly nx: number;
  readonly nz: number;
  /** champs R, G, B, A entrelacés */
  private f: Float32Array;
  private amp: Float32Array;
  readonly mask: THREE.DataTexture;
  readonly relief: THREE.DataTexture;

  constructor(private o: GroundInput) {
    const nx = (this.nx = o.w * RES + 1), nz = (this.nz = o.h * RES + 1), N = nx * nz;
    const f = (this.f = new Float32Array(N * 4));
    const amp = (this.amp = new Float32Array(N));
    const FAR = 6;
    // distance au chemin : chaque point du tracé peint un disque autour de lui (bien plus rapide que de tout comparer)
    const dp = new Float32Array(N).fill(FAR), one = new Float32Array(N);
    const splat = (out: Float32Array, x: number, z: number, r: number) => {
      const cx = (x + o.w / 2) * RES, cz = (z + o.h / 2) * RES, R = r * RES;
      const i0 = Math.max(0, Math.ceil(cx - R)), i1 = Math.min(nx - 1, Math.floor(cx + R));
      const j0 = Math.max(0, Math.ceil(cz - R)), j1 = Math.min(nz - 1, Math.floor(cz + R));
      for (let j = j0; j <= j1; j++) {
        const dz2 = (j - cz) * (j - cz);
        for (let i = i0; i <= i1; i++) {
          const d = (i - cx) * (i - cx) + dz2, k = j * nx + i;
          if (d < out[k]) out[k] = d;
        }
      }
    };
    o.paths.forEach((p, k) => {
      one.fill(FAR * FAR * RES * RES);
      for (let i = p.from; i < p.count; i++) splat(one, p.xs[i], p.zs[i], FAR);
      for (let i = 0; i < N; i++) { const d = Math.sqrt(one[i]) / RES; dp[i] = k ? smin(dp[i], d, 0.7) : d; }
    });
    const ds = one.fill(9 * RES * RES);
    for (const s of o.slots) splat(ds, s.x, s.z, 3);
    // rives : cercles déformés par quelques grandes bosses
    const lobes = o.pools.map(([x, z, r]) => ({ x, z, r, a: hash(x, z) * 6.28, b: hash(z, x) * 6.28 }));
    const shore = (x: number, z: number) => {
      let best = FAR;
      for (const l of lobes) {
        const dx = x - l.x, dz = z - l.z, d = Math.hypot(dx, dz);
        if (d > l.r + 7) continue;
        const a = Math.atan2(dz, dx);
        best = Math.min(best, d - l.r * (0.98 + 0.075 * Math.sin(2 * a + l.a) + 0.05 * Math.sin(3 * a + l.b) + 0.02 * Math.sin(5 * a + l.a)));
      }
      return best;
    };
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i, x = i / RES - o.w / 2, z = j / RES - o.h / 2;
      const slot = Math.sqrt(ds[k]) / RES, d = dp[k];
      const p = shore(x, z);
      let e = FAR;
      if (d < 4) {
        const w = smooth(1.3, 2.6, slot);
        e = d - o.half - ((noise(x * 0.42, z * 0.42) - 0.5) * 0.4 + (noise(x * 0.95 + 5, z * 0.95) - 0.5) * 0.16) * (0.3 + 0.7 * w);
      }
      e = smin(e, p - BEACH, 0.8);
      // un emplacement repose toujours sur l'herbe
      if (slot < 2.6) e = -smin(-e, slot - 1.5, 0.35);
      f[k * 4] = e;
      f[k * 4 + 1] = p;
      f[k * 4 + 2] = o.relief(x, z, d, slot) * smooth(0.4, 2.8, p);
      f[k * 4 + 3] = slot;
      amp[k] = e < 3 ? o.carve(x, z) : 1;
    }
    const half = new Uint16Array(N * 4), top = new Uint16Array(N), H = THREE.DataUtils.toHalfFloat;
    for (let i = 0; i < N * 4; i++) half[i] = H(f[i]);
    for (let i = 0; i < N; i++) top[i] = H(f[i * 4 + 2] + amp[i] * lip(f[i * 4]) - bowl(f[i * 4 + 1]));
    this.mask = new THREE.DataTexture(half, nx, nz, THREE.RGBAFormat, THREE.HalfFloatType);
    this.relief = new THREE.DataTexture(top, nx, nz, THREE.RedFormat, THREE.HalfFloatType);
    for (const t of [this.mask, this.relief]) { t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; }
  }

  /** Hauteur du sol, bord du chemin et fond des mares compris. */
  heightAt = (x: number, z: number) => {
    const nx = this.nx, f = this.f, a = this.amp;
    const fx = Math.max(0, Math.min(nx - 1.001, (x + this.o.w / 2) * RES)), fz = Math.max(0, Math.min(this.nz - 1.001, (z + this.o.h / 2) * RES));
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, k = j * nx + i;
    const w0 = (1 - u) * (1 - v), w1 = u * (1 - v), w2 = (1 - u) * v, w3 = u * v;
    const at = (c: number) => f[k * 4 + c] * w0 + f[k * 4 + 4 + c] * w1 + f[(k + nx) * 4 + c] * w2 + f[(k + nx) * 4 + 4 + c] * w3;
    return at(2) + (a[k] * w0 + a[k + 1] * w1 + a[k + nx] * w2 + a[k + nx + 1] * w3) * lip(at(0)) - bowl(at(1));
  };

  private sample(x: number, z: number, c: number) {
    const nx = this.nx, f = this.f;
    const fx = Math.max(0, Math.min(nx - 1.001, (x + this.o.w / 2) * RES)), fz = Math.max(0, Math.min(this.nz - 1.001, (z + this.o.h / 2) * RES));
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, k = (j * nx + i) * 4 + c;
    return (f[k] * (1 - u) + f[k + 4] * u) * (1 - v) + (f[k + nx * 4] * (1 - u) + f[k + nx * 4 + 4] * u) * v;
  }

  /** Distance au bord de l'herbe (positive sur l'herbe). */
  grassAt(x: number, z: number) {
    const i = Math.max(0, Math.min(this.nx - 1, Math.round((x + this.o.w / 2) * RES))), j = Math.max(0, Math.min(this.nz - 1, Math.round((z + this.o.h / 2) * RES)));
    return this.f[(j * this.nx + i) * 4];
  }

  /** Distance à la rive la plus proche (négative dans l'eau). */
  shoreAt(x: number, z: number) { return this.sample(x, z, 1); }

  /**
   * Maillage en carrés de tailles variées : grands sur le plat, petits là où le sol tourne.
   * Deux carrés voisins n'ont jamais plus d'un cran d'écart, et le plus grand reprend les milieux du plus petit : aucun trou.
   */
  mesh(): THREE.BufferGeometry {
    const { w, h, fine } = this.o, ROOT = 4, DEEP = Math.round(Math.log2(ROOT / fine));
    const unit = 1 << DEEP, X = (w / ROOT) * unit, Z = (h / ROOT) * unit, step = ROOT / unit;
    const H = this.heightAt;
    const px = (i: number) => i * step - w / 2, pz = (j: number) => j * step - h / 2;
    const id = (l: number, i: number, j: number) => (l * 4096 + i) * 4096 + j;
    const leaves = new Map<number, [number, number, number]>();
    const wants = (l: number, i: number, j: number) => {
      if (l >= DEEP) return false;
      const s = unit >> l, x0 = px(i * s), z0 = pz(j * s), S = s * step, cx = x0 + S / 2, cz = z0 + S / 2;
      if (S > 2) return true;
      const e = this.grassAt(cx, cz);
      if (S > 0.25 ? e > -S * 0.65 && e < S * 0.65 + LIP * 0.8 : e > -0.12 && e < LIP + 0.08) return true;
      const a = H(x0, z0), b = H(x0 + S, z0), c = H(x0, z0 + S), d = H(x0 + S, z0 + S);
      const tol = Math.abs(cx) > 30 || Math.abs(cz) > 22 ? 0.12 : 0.045;
      return S > 0.25 && (Math.abs(H(cx, cz) - (a + b + c + d) / 4) > tol || Math.abs(H(cx, z0) - (a + b) / 2) > tol || Math.abs(H(x0, cz) - (a + c) / 2) > tol);
    };
    const todo: [number, number, number][] = [];
    for (let i = 0; i < w / ROOT; i++) for (let j = 0; j < h / ROOT; j++) todo.push([0, i, j]);
    const kids = (l: number, i: number, j: number) => { for (let q = 0; q < 4; q++) todo.push([l + 1, i * 2 + (q & 1), j * 2 + (q >> 1)]); };
    while (todo.length) {
      const [l, i, j] = todo.pop()!;
      if (wants(l, i, j)) kids(l, i, j);
      else leaves.set(id(l, i, j), [l, i, j]);
    }
    // équilibrage : on découpe les voisins trop grands
    const SIDES = [[1, 0], [-1, 0], [0, 1], [0, -1]] as const;
    const queue = [...leaves.values()];
    while (queue.length) {
      const [l, i, j] = queue.pop()!;
      if (!leaves.has(id(l, i, j))) continue;
      for (const [di, dj] of SIDES) {
        const ni = i + di, nj = j + dj;
        if (ni < 0 || nj < 0 || ni >= (w / ROOT) << l || nj >= (h / ROOT) << l) continue;
        for (let m = l - 2; m >= 0; m--) {
          const a = ni >> (l - m), b = nj >> (l - m), key = id(m, a, b);
          if (!leaves.has(key)) continue;
          leaves.delete(key);
          for (let q = 0; q < 4; q++) { const n: [number, number, number] = [m + 1, a * 2 + (q & 1), b * 2 + (q >> 1)]; leaves.set(id(...n), n); queue.push(n); }
          queue.push([l, i, j]);
          break;
        }
      }
    }
    const index = new Int32Array((X + 1) * (Z + 1)).fill(-1), pos: number[] = [], idx: number[] = [];
    const vert = (i: number, j: number) => {
      const k = j * (X + 1) + i;
      if (index[k] >= 0) return index[k];
      index[k] = pos.length / 3;
      let x = px(i), z = pz(j);
      const e = this.sample(x, z, 0);
      if (e > -LIP / 4 && e < LIP * 1.25) {
        // bord arrondi : chaque sommet glisse sur une des trois lignes du profil, le contour devient lisse
        const gx = (this.sample(x + 0.2, z, 0) - this.sample(x - 0.2, z, 0)) / 0.4, gz = (this.sample(x, z + 0.2, 0) - this.sample(x, z - 0.2, 0)) / 0.4;
        const l = gx * gx + gz * gz, to = (Math.round(e / (LIP / 2)) * LIP) / 2;
        if (l > 0.3) { x += (gx * (to - e)) / l; z += (gz * (to - e)) / l; }
      }
      pos.push(x, H(x, z), z);
      return index[k];
    };
    for (const [l, i, j] of leaves.values()) {
      const s = unit >> l, a = i * s, b = j * s, m = s / 2;
      const finer = (di: number, dj: number) => l < DEEP && leaves.has(id(l + 1, (i + di) * 2 + (di < 0 ? 1 : 0), (j + dj) * 2 + (dj < 0 ? 1 : 0)));
      // tour du carré, dans le sens qui regarde vers le haut
      const ring = [vert(a, b)];
      if (finer(-1, 0)) ring.push(vert(a, b + m));
      ring.push(vert(a, b + s));
      if (finer(0, 1)) ring.push(vert(a + m, b + s));
      ring.push(vert(a + s, b + s));
      if (finer(1, 0)) ring.push(vert(a + s, b + m));
      ring.push(vert(a + s, b));
      if (finer(0, -1)) ring.push(vert(a + m, b));
      if (ring.length === 4) {
        // diagonale qui suit le mieux le relief
        const y = (k: number) => pos[ring[k] * 3 + 1];
        if (Math.abs(y(0) - y(2)) < Math.abs(y(1) - y(3))) idx.push(ring[0], ring[1], ring[2], ring[0], ring[2], ring[3]);
        else idx.push(ring[1], ring[2], ring[3], ring[1], ring[3], ring[0]);
      } else {
        const c = vert(a + m, b + m);
        for (let k = 0; k < ring.length; k++) idx.push(c, ring[k], ring[(k + 1) % ring.length]);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    const up = new Float32Array(pos.length);
    for (let i = 1; i < up.length; i += 3) up[i] = 1;
    g.setAttribute('normal', new THREE.BufferAttribute(up, 3));
    g.setIndex(idx);
    g.computeBoundingSphere();
    return g;
  }

  get bounds(): [number, number, number, number] { return [-this.o.w / 2, -this.o.h / 2, this.o.w, this.o.h]; }
}

// ------------------------------------------------------------------------------------------------ shaders

const NOISE = /* glsl */ `
float tHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 tHash2(vec2 p) { return vec2(tHash(p), tHash(p + 41.7)); }
float tNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(tHash(i), tHash(i + vec2(1.0, 0.0)), f.x), mix(tHash(i + vec2(0.0, 1.0)), tHash(i + vec2(1.0, 1.0)), f.x), f.y);
}
/** grandes taches de peinture, sans grain */
float tBlob(vec2 p) { return tNoise(p) * 0.68 + tNoise(p * 2.17 + 17.0) * 0.32; }
/** pavage de cellules rondes : x = distance au bord entre deux cellules, y = distance au centre, zw = identité */
vec4 tCells(vec2 p, float t) {
  vec2 c = floor(p), f = fract(p);
  float a = 9.0, b = 9.0; vec2 who = c;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(float(i), float(j)), h = tHash2(c + g);
    vec2 o = g + 0.5 + 0.36 * sin(t + 6.2831 * h) - f;
    float d = length(o);
    if (d < a) { b = a; a = d; who = c + g; } else if (d < b) b = d;
  }
  return vec4(b - a, a, who);
}
/** galets : un au plus par cellule. xy = décalage depuis le centre (en rayons), z = présence, w = identité */
vec4 tPebble(vec2 p, float density, float rMin, float rMax) {
  vec2 c = floor(p), f = fract(p);
  float h = tHash(c + 2.3);
  if (h > density) return vec4(0.0);
  float r = mix(rMin, rMax, tHash(c + 5.3)), an = tHash(c + 8.9) * 3.14159;
  vec2 o = f - (vec2(tHash(c + 3.7), tHash(c + 9.1)) * (1.0 - 2.6 * r) + 1.3 * r);
  float d = length(vec2(o.x * cos(an) + o.y * sin(an), (o.y * cos(an) - o.x * sin(an)) * 1.35)) / r;
  return vec4(o / r, 1.0 - smoothstep(0.86, 1.0, d), h);
}
`;

interface Look {
  /** herbe : ton moyen, clair, sombre, touches de lumière */
  grass: [number, number, number, number];
  dirt: [number, number, number];
  stone: number;
  sand: number;
  rock: [number, number];
  flowers: [number, number, number];
}

/** Teintes peintes du sol de chaque biome. */
const LOOKS: Record<Biome, Look> = {
  vallee: {
    grass: [0x7dbc47, 0x95cb55, 0x5ea140, 0xbbdc6c], dirt: [0xe0b878, 0xf0d199, 0xb98650], stone: 0xd9ccb4, sand: 0xf2dba4,
    rock: [0x8c84a0, 0xc9c2cf], flowers: [0xffffff, 0xffd84d, 0xff9cc0],
  },
  marais: {
    grass: [0x5f8f52, 0x7aa860, 0x43704a, 0x9cc070], dirt: [0x9c8560, 0xb59e74, 0x6b5745], stone: 0x9aa08c, sand: 0x7a6a4e,
    rock: [0x5c6672, 0x8f9a94], flowers: [0xbfe3ff, 0xe8f2b0, 0xb9a2f0],
  },
  cendre: {
    grass: [0x5c4d50, 0x71605f, 0x43383f, 0x8a7570], dirt: [0xa5836c, 0xbd9a80, 0x6d5148], stone: 0x8d8086, sand: 0x3c2f35,
    rock: [0x3d343f, 0x6e6068], flowers: [0xff9a4a, 0xffc45a, 0xff6a3a],
  },
};

/** Distance horizontale parcourue par l'ombre d'un bord d'herbe (soleil fixe du jeu, un peu exagérée). */
const SHADE = [-0.33, 0.29];

/** ce que le sol montre de sa couleur, de son relief et de ce qui bouge (braises, flaques) */
const paint = (biome: Biome) => (/* glsl */ `
vec4 gField(vec2 wp) { return textureLod(uMask, ((wp - uBounds.xy) / uBounds.zw * (1.0 - uTexel)) + 0.5 * uTexel, 0.0); }
/** touffes peintes : trois brins en éventail, x = présence, y = du pied (0) à la pointe (1) */
vec2 gTuft(vec2 p, float density) {
  vec2 c = floor(p), f = fract(p);
  if (tHash(c + 1.7) > density) return vec2(0.0);
  vec2 q = f - vec2(0.3 + 0.4 * tHash(c + 4.1), 0.72 + 0.16 * tHash(c + 6.3));
  q.y = -q.y;
  float best = 0.0;
  for (int k = -1; k <= 1; k++) {
    float fk = float(k), len = 0.42 - 0.10 * abs(fk), y = q.y / len;
    if (y < 0.0 || y > 1.0) continue;
    float x = q.x - fk * (0.05 + 0.20 * y * y);
    best = max(best, 1.0 - smoothstep(0.55, 1.0, abs(x) / (0.055 * (1.0 - y) + 0.006)));
  }
  return vec2(best, clamp(q.y / 0.42, 0.0, 1.0));
}
/** col : couleur ; slope : pente (relief et pierres) ; live : ce qui bouge avec le temps (braises, flaques) */
void tPaint(vec2 wp, float wy, out vec3 col, out vec2 slope, out vec2 live) {
  live = vec2(0.0);
  vec4 fd = gField(wp);
  // pentes lues dans les champs : le modelé ne dépend pas de la finesse du maillage
  const float hs = 0.25;
  vec4 fx = (gField(wp + vec2(hs, 0.0)) - gField(wp - vec2(hs, 0.0))) / (2.0 * hs);
  vec4 fz = (gField(wp + vec2(0.0, hs)) - gField(wp - vec2(0.0, hs))) / (2.0 * hs);
  float e = fd.r + (tNoise(wp * 3.1) - 0.5) * 0.05, pool = fd.g;
  float lt = clamp(e / ${LIP.toFixed(2)}, 0.0, 1.0), lq = 1.0 - lt;
  float lipSlope = e > 0.0 ? ${(4.4 * DEPTH / LIP).toFixed(3)} * lq * lq : 0.0;
  // le bourrelet redescend doucement vers l'intérieur
  lipSlope -= 0.075 * smoothstep(0.4, 0.8, e) * (1.0 - smoothstep(0.9, 1.6, e));
  // sous l'eau et sur la plage, le sol descend
  float bowlSlope = 0.55 * (1.0 - smoothstep(-0.5, 0.35, pool)) * step(e, 0.05);
  vec2 slope2 = vec2(fx.b, fz.b) + vec2(fx.r, fz.r) * lipSlope + vec2(fx.g, fz.g) * bowlSlope;
  float steep = 1.0 - 1.0 / sqrt(1.0 + fx.b * fx.b + fz.b * fz.b);
  // ================ herbe : nappes peintes, touffes, fleurettes
  float g1 = tBlob(wp * 0.13), g2 = tBlob(wp * 0.31 + 9.0);
  vec3 grass = mix(uG2, uG0, smoothstep(0.24, 0.50, g1));
  grass = mix(grass, uG1, smoothstep(0.46, 0.68, g2) * 0.65);
  grass = mix(grass, uG2, smoothstep(0.54, 0.74, tBlob(wp * 0.42 + 31.0)) * 0.40);
  float calm = smoothstep(0.35, 0.8, e) * (1.0 - smoothstep(0.16, 0.30, steep)) * smoothstep(1.35, 1.6, fd.a);
  vec2 tf = gTuft(wp * 0.95, 0.30), tg = gTuft(wp * 1.25 + 20.5, 0.24);
  grass = mix(grass, mix(uG2, uG0, tf.y * 0.4) * 0.92, tf.x * 0.55 * calm);
  grass = mix(grass, mix(uG1, uG3, tg.y), tg.x * 0.75 * calm);
  {
    // fleurettes à cinq pétales
    vec2 cell = floor(wp * 0.9), q = fract(wp * 0.9) - 0.5 - (tHash2(cell + 3.0) - 0.5) * 0.6;
    float who = tHash(cell + 11.0);
    if (who < FLOWERS && calm > 0.5) {
      float r = length(q) / 0.105, an = atan(q.y, q.x) + who * 90.0;
      float petal = 1.0 - smoothstep(0.86, 1.0, r / (0.72 + 0.28 * abs(cos(an * 2.5))));
      grass = mix(grass, grass * 0.72, (1.0 - smoothstep(0.7, 1.25, length(q + vec2(-0.02, -0.03)) / 0.105)) * 0.6);
      vec3 fc = who < FLOWERS * 0.5 ? uF0 : who < FLOWERS * 0.78 ? uF1 : uF2;
      grass = mix(grass, fc * (0.86 + 0.14 * smoothstep(0.2, 0.9, r)), petal);
      grass = mix(grass, who < FLOWERS * 0.5 ? uF1 : uF1 * 1.08, 1.0 - smoothstep(0.26, 0.36, r));
    }
  }
  // herbe foulée autour des emplacements
  grass = mix(grass, mix(uG1, uD1, 0.45), (1.0 - smoothstep(1.10, 1.55, fd.a + (tNoise(wp * 2.0) - 0.5) * 0.4)) * 0.38);
  // bord : pied sombre, crête éclairée
  grass = mix(grass, uG3, smoothstep(0.10, 0.28, e) * (1.0 - smoothstep(0.34, 0.72, e)) * 0.42);
  grass = mix(uG2 * 0.62, grass, smoothstep(-0.02, 0.17, e));

  // ================ collines : même herbe, plus dense vers le haut ; roche peinte sur les pentes raides
  grass = mix(grass, mix(uG2, uG0, 0.35 + 0.3 * g2), smoothstep(0.8, 4.0, wy) * 0.6);
  float cliff = smoothstep(0.52, 0.60, steep + (tNoise(wp * 0.9) - 0.5) * 0.10);
  if (cliff > 0.0) {
    // gros blocs ronds empilés : creux violets, dessus éclairé, mousse sur les épaules
    float u = abs(fx.b) > abs(fz.b) ? wp.y : wp.x;
    vec4 rk = tCells(vec2(u * 0.62, wy * 0.80 + u * 0.10), 0.0);
    vec3 rock = mix(uR0, uR1, clamp(0.30 + 0.45 * tHash(rk.zw) + 0.35 * (1.0 - smoothstep(0.0, 0.55, rk.y)), 0.0, 1.0));
    rock *= mix(0.62, 1.0, smoothstep(0.0, 0.16, rk.x));
    grass = mix(grass, rock, cliff);
  }

  // ================ terre : large, douce, plus claire au milieu, traces de roues et pierres plates
  float deep = -e;
  vec3 dirt = mix(uD0, uD1, smoothstep(0.35, 1.05, deep) * 0.75);
  dirt = mix(dirt, uD0 * 0.93, smoothstep(0.50, 0.62, tBlob(wp * 0.55 + 13.0)) * 0.55);
  dirt = mix(dirt, uD1 * 1.03, smoothstep(0.60, 0.70, tBlob(wp * 0.8 + 47.0)) * 0.55);
  float track = 1.0 - smoothstep(0.07, 0.20, abs(deep - 0.72 - (tNoise(wp * 0.7) - 0.5) * 0.18));
  dirt = mix(dirt, uD2, track * 0.20 * smoothstep(0.2, 0.55, tNoise(wp * 0.9 + 70.0)));
  float sandy = 1.0 - smoothstep(${(BEACH - 0.1).toFixed(2)}, ${(BEACH + 0.55).toFixed(2)}, pool);
  vec2 bump = vec2(0.0);
  if (e < 0.0) {
    vec4 st = tPebble(wp * 0.78 + 3.3, 0.34 * (1.0 - sandy), 0.15, 0.27), sh = tPebble((wp + vec2(${SHADE[0]}, ${SHADE[1]}) * 0.22) * 0.78 + 3.3, 0.34 * (1.0 - sandy), 0.15, 0.27);
    float room = smoothstep(0.12, 0.40, deep);
    dirt *= 1.0 - 0.32 * sh.z * (1.0 - st.z) * room;
    dirt = mix(dirt, mix(uStone, uD1, 0.15 + 0.30 * st.w), st.z * room);
    bump -= st.xy * st.z * room * 0.62;
    vec4 gr = tPebble(wp * 2.3 + 7.7, 0.13, 0.14, 0.24), gs = tPebble((wp + vec2(${SHADE[0]}, ${SHADE[1]}) * 0.12) * 2.3 + 7.7, 0.13, 0.14, 0.24);
    room = smoothstep(0.05, 0.2, deep) * (1.0 - st.z);
    dirt *= 1.0 - 0.28 * gs.z * (1.0 - gr.z) * room;
    dirt = mix(dirt, mix(uStone * 1.05, uD2, gr.w * 0.6), gr.z * room);
    bump -= gr.xy * gr.z * room * 0.7;
  }
  // plage : sable clair, mouillé près de l'eau
  vec3 sand = mix(uSand, uSand * 0.90, smoothstep(0.45, 0.60, tBlob(wp * 0.9 + 5.0)));
  sand = mix(sand, uSand * vec3(0.66, 0.60, 0.60), 1.0 - smoothstep(-0.02, 0.16, pool + (tNoise(wp * 2.4) - 0.5) * 0.10));
  dirt = mix(dirt, sand, sandy);
  // l'herbe porte son ombre sur la terre (violette, jamais grise)
  float over = gField(wp + vec2(${SHADE[0]}, ${SHADE[1]})).r;
  float shade = max(smoothstep(-0.05, 0.16, over) * 0.62, smoothstep(-0.42, 0.0, e) * 0.50);
  dirt *= mix(vec3(1.0), vec3(0.62, 0.52, 0.66), shade);

  float onGrass = smoothstep(-0.03, 0.03, e);
  col = mix(dirt, grass, onGrass);
  BIOME_PAINT
  slope = slope2 + bump;
}
`).replace('BIOME_PAINT', PAINT[biome]).replace(/FLOWERS/g, biome === 'vallee' ? '0.20' : biome === 'marais' ? '0.09' : '0.0').replace('calm);\n  grass', biome === 'cendre' ? 'calm * 0.0);\n  grass' : 'calm);\n  grass');

const PAINT_UNIFORMS = 'uniform sampler2D uMask; uniform vec4 uBounds; uniform vec2 uTexel;\nuniform vec3 uG0, uG1, uG2, uG3, uD0, uD1, uD2, uStone, uSand, uR0, uR1, uF0, uF1, uF2;';

function paintUniforms(biome: Biome, ground: Ground): Record<string, THREE.IUniform> {
  const c = (h: number) => ({ value: new THREE.Color(h) });
  const L = LOOKS[biome];
  return {
    uMask: { value: ground.mask }, uBounds: { value: new THREE.Vector4(...ground.bounds) }, uTexel: { value: new THREE.Vector2(1 / ground.nx, 1 / ground.nz) },
    uG0: c(L.grass[0]), uG1: c(L.grass[1]), uG2: c(L.grass[2]), uG3: c(L.grass[3]),
    uD0: c(L.dirt[0]), uD1: c(L.dirt[1]), uD2: c(L.dirt[2]), uStone: c(L.stone), uSand: c(L.sand),
    uR0: c(L.rock[0]), uR1: c(L.rock[1]), uF0: c(L.flowers[0]), uF1: c(L.flowers[1]), uF2: c(L.flowers[2]),
  };
}

/**
 * Sol peint une fois pour toutes : la peinture (herbe, touffes, fleurs, pierres, falaises) coûtait à elle seule 40 % de chaque
 * image alors qu'elle ne bouge jamais. Elle est rendue au chargement dans deux textures couvrant la zone de jeu :
 *   couleur (rVB) et premier canal animé (A) ; pente (RV) et second canal animé (B), à demi-résolution.
 * Le shader du sol les lit, et ne repeint par pixel que ce que l'on regarde de plus près que la texture ne le permet.
 */
class BakedGround {
  private col: THREE.WebGLRenderTarget;
  private rel: THREE.WebGLRenderTarget;
  private fresh = true;
  /** x, z du coin, et 1 / taille */
  readonly box: THREE.Vector4;
  /** points de texture par unité de monde */
  readonly density: number;
  private lost = () => { this.fresh = true; };
  private canvas: HTMLCanvasElement | null = null;

  constructor(private biome: Biome, private ground: Ground, hw: number, hh: number, width: number) {
    const w = hw * 2, h = hh * 2, height = Math.round((width * h) / w / 4) * 4;
    this.box = new THREE.Vector4(-hw, -hh, 1 / w, 1 / h);
    this.density = width / w;
    const t = (k: number, srgb: boolean) => new THREE.WebGLRenderTarget(width / k, height / k, {
      depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, anisotropy: 4,
      colorSpace: srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace,
    });
    this.col = t(1, true);
    this.rel = t(2, false);
  }

  get maps() { return [this.col.texture, this.rel.texture]; }

  /** Peint les deux textures si elles ne le sont pas encore (ou plus : carte graphique réinitialisée). */
  render(gl: THREE.WebGLRenderer) {
    if (!this.fresh) return;
    this.fresh = false;
    if (!this.canvas) { this.canvas = gl.domElement; this.canvas.addEventListener('webglcontextrestored', this.lost); }
    const mat = new THREE.ShaderMaterial({
      depthTest: false, depthWrite: false, toneMapped: false, name: 'sol-peint-' + this.biome,
      uniforms: { ...paintUniforms(this.biome, this.ground), uRelief: { value: this.ground.relief }, uBox: { value: this.box }, uOut: { value: 0 } },
      vertexShader: 'varying vec2 vUv;\nvoid main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `varying vec2 vUv;
uniform sampler2D uRelief; uniform vec4 uBox; uniform float uOut;
${PAINT_UNIFORMS}
${NOISE}${paint(this.biome)}
void main() {
  vec2 wp = uBox.xy + vUv / uBox.zw, slope, live;
  vec3 col;
  float wy = textureLod(uRelief, ((wp - uBounds.xy) / uBounds.zw * (1.0 - uTexel)) + 0.5 * uTexel, 0.0).r;
  tPaint(wp, wy, col, slope, live);
  gl_FragColor = uOut < 0.5 ? vec4(col, live.x) : vec4(slope / (1.0 + abs(slope)) * 0.5 + 0.5, live.y, 1.0);
}`,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat), stage = new THREE.Scene(), cam = new THREE.Camera();
    quad.frustumCulled = false;
    stage.add(quad);
    const target = gl.getRenderTarget(), auto = gl.shadowMap.autoUpdate, clear = gl.autoClear;
    gl.shadowMap.autoUpdate = false;
    gl.autoClear = false;
    [this.col, this.rel].forEach((t, i) => {
      mat.uniforms.uOut.value = i;
      gl.setRenderTarget(t);
      gl.render(stage, cam);
    });
    gl.setRenderTarget(target);
    gl.shadowMap.autoUpdate = auto;
    gl.autoClear = clear;
    quad.geometry.dispose();
    mat.dispose();
  }

  dispose() {
    this.canvas?.removeEventListener('webglcontextrestored', this.lost);
    this.col.dispose();
    this.rel.dispose();
  }
}

/** Largeur de la texture du sol peint selon la qualité ; en ultra, tout reste peint par pixel (écrans très denses). */
const BAKED_WIDTH = { bas: 2048, moyen: 3072, haut: 4096, ultra: 0 } as const;

/** Sol : maillage peint à partir des champs de `Ground`. `hw`, `hh` : demi-étendue de la zone de jeu. */
export function groundMesh(fog: number, biome: Biome, ground: Ground, hw: number, hh: number, quality: keyof typeof BAKED_WIDTH) {
  const width = BAKED_WIDTH[quality];
  const baked = width ? new BakedGround(biome, ground, hw + 10, hh + 10, width) : null;
  // l'ombrage est calculé point par point (voir `paint`) : le maillage ne porte que la hauteur, un centimètre d'écart ne se voit pas
  const mesh = new THREE.Mesh(allege(ground.mesh(), 0.01), terrainMaterial(fog, biome, ground, baked));
  if (baked) mesh.onBeforeRender = (gl) => baked.render(gl);
  mesh.userData.dispose = () => { baked?.dispose(); ground.mask.dispose(); ground.relief.dispose(); };
  return mesh;
}

function terrainMaterial(fog: number, biome: Biome, ground: Ground, baked: BakedGround | null): THREE.MeshLambertMaterial {
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, paintUniforms(biome, ground), {
      uTime: uniforms.uTime, uAmb: uniforms.uAmb, uLamps: uniforms.uLamps, uEdge: { value: new THREE.Color(fog).multiplyScalar(0.9) },
    }, baked ? { uCol: { value: baked.maps[0] }, uRel: { value: baked.maps[1] }, uBox: { value: baked.box }, uNet: { value: 1 / baked.density } } : {});
    shader.vertexShader = 'varying vec3 vWorldP;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvWorldP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = `varying vec3 vWorldP;
uniform float uTime; uniform vec4 uAmb; uniform vec4 uLamps[${LAMPS}]; uniform vec3 uEdge;
${PAINT_UNIFORMS}
${baked ? 'uniform sampler2D uCol, uRel; uniform vec4 uBox; uniform float uNet;' : ''}
${CLOUD_GLSL}${NOISE}${paint(biome)}` + shader.fragmentShader.replace('#include <color_fragment>', /* glsl */ `
  vec2 wp = vWorldP.xz;
  vec3 col, emit = vec3(0.0);
  vec2 slope, live;
  ${baked ? /* glsl */ `
  vec2 bu = (wp - uBox.xy) * uBox.zw;
  vec4 b0 = texture2D(uCol, bu), b1 = texture2D(uRel, bu);
  // 0 : la texture suffit ; 1 : trop près, ou hors de la zone peinte
  float px = min(length(dFdx(wp)), length(dFdy(wp))) / uNet;
  vec2 rim = abs(bu - 0.5);
  float fine = max(1.0 - smoothstep(0.62, 0.78, px), smoothstep(0.488, 0.498, max(rim.x, rim.y)));
  if (fine > 0.0) tPaint(wp, vWorldP.y, col, slope, live);
  if (fine < 1.0) {
    vec2 s = b1.xy * 2.0 - 1.0;
    s /= max(vec2(0.02), 1.0 - abs(s));
    if (fine > 0.0) { col = mix(b0.rgb, col, fine); slope = mix(s, slope, fine); live = mix(vec2(b0.a, b1.b), live, fine); }
    else { col = b0.rgb; slope = s; live = vec2(b0.a, b1.b); }
  }` : 'tPaint(wp, vWorldP.y, col, slope, live);'}
  ${LIVE[biome]}
  // grands nuages qui glissent au-dessus de la carte
  col *= mix(vec3(1.0), ${CLOUD_TINT}, cloudShade(wp + (tNoise(wp * 0.6) - 0.5) * 1.6, uTime) * uAmb.x);
  // torches, la nuit : lumière chaude au pied, contour net là où s'arrête la zone éclairée (portée des archers)
  if (uAmb.z > 0.01) {
    float lamp = 0.0, near = 99.0;
    for (int i = 0; i < ${LAMPS}; i++) {
      if (uLamps[i].w <= 0.0) continue;
      float ld = distance(wp, uLamps[i].xy);
      lamp += pow(max(0.0, 1.0 - ld / ${TORCH_R.toFixed(2)}), 1.5);
      near = min(near, ld);
    }
    float inside = 1.0 - smoothstep(${(TORCH_R - 0.06).toFixed(2)}, ${TORCH_R.toFixed(2)}, near), brim = inside * smoothstep(${(TORCH_R - 0.22).toFixed(2)}, ${(TORCH_R - 0.08).toFixed(2)}, near);
    lamp = 1.0 - exp(-lamp * 1.5);
    // la flamme dore l'herbe : une part de la teinte du sol s'efface
    emit += mix(col, vec3(dot(col, vec3(0.34, 0.48, 0.18))) * vec3(1.25, 0.95, 0.62), 0.6) * (vec3(2.45, 1.25, 0.46) * lamp + vec3(0.26, 0.15, 0.06) * inside + vec3(0.42, 0.26, 0.10) * brim) * uAmb.z;
  }
  // les bords de la carte se fondent dans la brume
  vec2 e2 = abs(wp) / vec2(56.0, 42.0);
  col = mix(col, uEdge, smoothstep(0.62, 1.0, max(e2.x, e2.y)) * 0.55);
  diffuseColor.rgb *= col;
  vec3 gNormal = normalize(vec3(-slope.x, 1.0, -slope.y));
`)
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(gNormal, 0.0)).xyz);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += emit;');
  };
  m.customProgramCacheKey = () => 'terrain-' + biome + (baked ? '-peint' : '');
  return m;
}

/** Ce que chaque biome ajoute au sol commun. */
const PAINT: Record<Biome, string> = {
  vallee: '',
  // flaques sombres et mousse humide
  marais: /* glsl */ `
  {
    float w = tBlob(wp * 0.36 + 60.0), k = smoothstep(0.745, 0.765, w) * smoothstep(0.9, 1.2, e) * smoothstep(1.8, 2.1, fd.a) * (1.0 - smoothstep(0.03, 0.08, steep));
    float rim = smoothstep(0.70, 0.75, w) * smoothstep(0.9, 1.2, e) * smoothstep(1.8, 2.1, fd.a) * (1.0 - smoothstep(0.03, 0.08, steep));
    col = mix(col, uG2 * 0.62, rim * 0.8);
    live.x = k * 0.9;
  }`,
  // croûte fendue : des braises couvent sous la cendre
  cendre: /* glsl */ `
  {
    float zone = smoothstep(0.60, 0.74, tBlob(wp * 0.16 + 80.0)) * smoothstep(0.5, 1.2, e) * smoothstep(1.7, 2.2, fd.a);
    zone = max(zone, (1.0 - smoothstep(0.5, 1.9, pool)) * smoothstep(0.1, 0.5, e) * 0.8);
    if (zone > 0.01) {
      float cr = tCells(wp * 0.75 + (tNoise(wp * 1.7) - 0.5) * 0.35, 0.0).x;
      float line = 1.0 - smoothstep(0.0, 0.05, cr), glow = 1.0 - smoothstep(0.0, 0.30, cr);
      col = mix(col, col * 0.55, glow * zone * 0.8);
      live = vec2(line, glow) * zone;
    }
  }`,
};

/** La part animée, calculée à chaque image à partir de `live`. */
const LIVE: Record<Biome, string> = {
  vallee: '',
  marais: /* glsl */ `if (live.x > 0.004) col = mix(col, mix(vec3(0.05, 0.12, 0.12), vec3(0.24, 0.40, 0.38), smoothstep(0.3, 0.8, tNoise(wp * 0.8 + uTime * 0.05))), live.x);`,
  cendre: /* glsl */ `if (live.x + live.y > 0.004) emit += (vec3(1.0, 0.42, 0.08) * live.x * 1.1 + vec3(0.55, 0.10, 0.02) * live.y * 0.45) * (0.65 + 0.35 * sin(uTime * 0.9 + tNoise(wp * 0.4) * 9.0));`,
};

/**
 * Mares : eau claire (haut-fond turquoise, reflets en filet, écume, poissons), lave (plaques sombres sur un cœur
 * incandescent) ou vase (eau trouble, lentilles d'eau, bulles). Éclairées et ombrées comme le reste du décor.
 */
export function liquidMaterial(kind: 'eau' | 'lave' | 'vase', ground: Ground): THREE.MeshLambertMaterial {
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, {
      uTime: uniforms.uTime, uAmb: uniforms.uAmb, uMask: { value: ground.mask }, uBounds: { value: new THREE.Vector4(...ground.bounds) },
      uTexel: { value: new THREE.Vector2(1 / ground.nx, 1 / ground.nz) },
    });
    shader.vertexShader = 'varying vec2 vP;\nvarying vec3 vL;\nattribute float aR;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvP = (modelMatrix * vec4(transformed, 1.0)).xz;\nvL = vec3(position.xz, aR);');
    shader.fragmentShader = `varying vec2 vP;
varying vec3 vL;
uniform vec4 uAmb; ${CLOUD_GLSL}
uniform float uTime; uniform sampler2D uMask; uniform vec4 uBounds; uniform vec2 uTexel;
${NOISE}
` + shader.fragmentShader.replace('#include <color_fragment>', /* glsl */ `
  vec2 p = vP;
  float t = uTime;
  float s = texture2D(uMask, ((p - uBounds.xy) / uBounds.zw * (1.0 - uTexel)) + 0.5 * uTexel).g;
  s += (tNoise(p * 2.6) - 0.5) * 0.05;
  float cut = 1.0 - smoothstep(-0.7, 0.7, s / max(fwidth(s), 0.004));
  if (cut <= 0.0) discard;
  diffuseColor.a = cut;
  float d = -s; // distance à la rive, vers le large
  vec3 col, emit = vec3(0.0);
  float w1 = tNoise(p * 0.8 + vec2(t * 0.20, t * 0.13)), w2 = tNoise(p * 1.7 - vec2(t * 0.24, -t * 0.16));
  vec2 bump = vec2(tNoise(p * 1.3 + vec2(t * 0.35, 3.0)) - 0.5, tNoise(p * 1.3 + vec2(7.0, -t * 0.31)) - 0.5) * 0.28;
  float shine = 0.0;
  ${LIQUID[kind]}
  diffuseColor.rgb *= col * mix(vec3(1.0), ${CLOUD_TINT}, cloudShade(p, t) * uAmb.x * ${kind === 'lave' ? '0.0' : '1.0'});
`).replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(normalize(vec3(bump.x, 1.0, bump.y)), 0.0)).xyz);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += emit;')
      .replace('#include <opaque_fragment>', /* glsl */ `
  #if NUM_DIR_LIGHTS > 0
    vec3 hv = normalize(directionalLights[0].direction + normalize(vViewPosition));
    outgoingLight += directionalLights[0].color * pow(max(dot(normal, hv), 0.0), 90.0) * shine;
  #endif
  #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'liquide-' + kind;
  return m;
}

const LIQUID: Record<'eau' | 'lave' | 'vase', string> = {
  eau: /* glsl */ `
  float wob = (w1 - 0.5) * 0.5 + (w2 - 0.5) * 0.25;
  // trois tons francs, fondus doucement : sable vu à travers l'eau, turquoise, bleu profond
  col = mix(vec3(0.62, 0.93, 0.84), vec3(0.16, 0.72, 0.84), smoothstep(0.0, 0.75, d + wob * 0.5));
  col = mix(col, vec3(0.05, 0.42, 0.74), smoothstep(0.7, 2.0, d + wob));
  // des poissons tournent lentement sous la surface
  for (int k = 0; k < 3; k++) {
    float fk = float(k), dir = k == 1 ? -1.0 : 1.0;
    float a = dir * (t * (0.30 + 0.06 * fk)) + fk * 2.1 + vL.z;
    float R = vL.z * (0.36 + 0.13 * fk);
    vec2 c = vec2(cos(a), sin(a)) * R, f = vec2(-sin(a), cos(a)) * dir;
    vec2 q = vL.xy - c;
    float x = dot(q, f), y = dot(q, vec2(-f.y, f.x)) + sin(t * 7.0 + x * 9.0 + fk) * 0.035 * (1.0 - smoothstep(-0.35, 0.12, x));
    float ax = x / 0.27, belly = 0.105 * sqrt(max(1.0 - ax * ax, 0.0)) * (0.78 + 0.30 * ax);
    float body = step(abs(ax), 1.0) * (1.0 - smoothstep(-0.012, 0.012, abs(y) - belly));
    float tx = -0.20 - x, tail = step(0.0, tx) * step(tx, 0.17) * (1.0 - smoothstep(-0.012, 0.012, abs(y) - (0.018 + tx * 0.62) * (1.0 - 0.35 * step(0.12, tx) * (1.0 - abs(y) * 9.0))));
    float fin = step(abs(x - 0.06), 0.06) * (1.0 - smoothstep(-0.012, 0.012, abs(y) - 0.15 + abs(x - 0.03) * 0.9));
    float fish = max(body, max(tail, fin * 0.8));
    vec2 so = q + vec2(-0.10, -0.12);
    col *= 1.0 - 0.32 * (1.0 - smoothstep(0.3, 1.0, length(vec2(dot(so, f) / 0.32, dot(so, vec2(-f.y, f.x)) / 0.15))));
    vec3 a0 = k == 1 ? vec3(1.0, 0.90, 0.74) : vec3(1.0, 0.36, 0.08), b0 = k == 1 ? vec3(1.0, 0.34, 0.08) : vec3(1.0, 0.92, 0.80);
    vec3 koi = mix(a0, b0, smoothstep(0.03, 0.05, x) * (1.0 - smoothstep(0.12, 0.14, x)));
    koi = mix(koi, b0, smoothstep(0.09, 0.12, tx));
    koi *= 0.80 + 0.30 * (1.0 - smoothstep(0.0, 0.10, abs(y)));
    col = mix(col, mix(koi, col, 0.12), fish);
  }
  // reflets en filet, larges et doux
  float net = tCells(p * 0.95 + vec2(w2, w1) * 0.7, t * 0.55).x;
  float line = 1.0 - smoothstep(0.02, 0.13, net);
  col += vec3(0.75, 0.95, 0.95) * line * 0.26 * smoothstep(0.15, 0.6, d);
  // nappe claire portée par la houle
  col = mix(col, vec3(0.45, 0.88, 0.95), smoothstep(0.60, 0.70, tBlob(p * 0.45 + vec2(t * 0.05, -t * 0.04))) * 0.30);
  // écume : un ourlet qui respire, puis un anneau fin qui s'éloigne de la rive
  float hem = 0.13 + 0.05 * sin(t * 1.3 + w1 * 6.0) + (w2 - 0.5) * 0.12;
  float foam = 1.0 - smoothstep(hem, hem + 0.05, d);
  float run = fract(t * 0.16), at = 0.22 + run * 0.85 + (w1 - 0.5) * 0.30;
  float ringW = 0.045 * (1.0 - run);
  foam = max(foam, (1.0 - smoothstep(ringW, ringW + 0.04, abs(d - at))) * smoothstep(0.38, 0.55, w2) * (1.0 - run) * 0.9);
  col = mix(col, vec3(0.97, 1.0, 1.0), foam);
  shine = 0.55 * (1.0 - foam);
  emit += col * 0.10;`,
  lave: /* glsl */ `
  vec4 pl = tCells(p * 0.72 + vec2(w1 - 0.5, w2 - 0.5) * 0.35, t * 0.16);
  float flow = tNoise(p * 1.3 + vec2(t * 0.25, -t * 0.18));
  // cœur incandescent, plus clair au large
  vec3 hot = mix(vec3(1.0, 0.30, 0.04), vec3(1.0, 0.74, 0.20), smoothstep(0.30, 0.80, flow * 0.7 + 0.3 * smoothstep(0.0, 0.12, 0.12 - pl.x)));
  // plaques de croûte rondes, bombées, au bord rougi
  float big = step(0.32, tHash(pl.zw + 0.5));
  float plate = smoothstep(0.13, 0.20, pl.x) * big * smoothstep(0.20, 0.45, d);
  vec3 crust = mix(vec3(0.20, 0.10, 0.13), vec3(0.36, 0.22, 0.24), (1.0 - smoothstep(0.05, 0.55, pl.y)));
  float warm = 1.0 - smoothstep(0.18, 0.36, pl.x);
  // ourlet sombre refroidi contre la rive
  float cool = 1.0 - smoothstep(0.06, 0.18, d + (w2 - 0.5) * 0.12);
  col = mix(vec3(0.0), crust, max(plate, cool));
  float beat = 0.92 + 0.10 * sin(t * 1.7 + p.x * 0.6 + p.y * 0.4);
  emit = mix(hot * beat, vec3(0.75, 0.14, 0.02) * warm * 0.7, plate) * (1.0 - cool);
  // bulles qui gonflent et crèvent
  vec2 cell = floor(p * 1.1), q = fract(p * 1.1) - 0.5 - (tHash2(cell) - 0.5) * 0.4;
  float life = fract(t * 0.30 + tHash(cell + 2.0)), rad = 0.05 + 0.17 * life, on = step(0.72, tHash(cell + 5.0)) * (1.0 - plate) * (1.0 - cool);
  float ball = 1.0 - smoothstep(rad - 0.03, rad, length(q));
  emit = mix(emit, vec3(1.0, 0.86, 0.40), ball * on * (1.0 - smoothstep(0.8, 1.0, life)));
  bump *= 0.4;`,
  vase: /* glsl */ `
  float wob = (w1 - 0.5) * 0.7;
  col = mix(vec3(0.46, 0.52, 0.27), vec3(0.24, 0.42, 0.28), smoothstep(0.0, 0.7, d + wob * 0.4));
  col = mix(col, vec3(0.09, 0.24, 0.24), smoothstep(0.7, 2.0, d + wob));
  // traînées claires qui tournent lentement
  float sw = tBlob(p * 0.5 + vec2(w2, w1) * 1.3 + t * 0.03);
  col = mix(col, vec3(0.42, 0.60, 0.34), smoothstep(0.52, 0.60, sw) * (1.0 - smoothstep(0.66, 0.74, sw)) * 0.45);
  // tapis de lentilles d'eau : petites feuilles rondes serrées
  float mat = smoothstep(0.50, 0.62, tBlob(p * 0.55 + 22.0)) * smoothstep(0.05, 0.3, d);
  vec4 lf = tCells(p * 3.4 + vec2(t * 0.02, 0.0), 0.0);
  float who = tHash(lf.zw), leaf = 1.0 - smoothstep(0.30 + 0.12 * who - 0.05, 0.30 + 0.12 * who, lf.y);
  leaf *= step(0.02, lf.x) * smoothstep(who * 0.7, who * 0.7 + 0.1, mat);
  col = mix(col, col * 0.75, (1.0 - smoothstep(0.30, 0.55, lf.y)) * mat * 0.6);
  col = mix(col, mix(vec3(0.42, 0.66, 0.22), vec3(0.66, 0.84, 0.36), who) * (1.08 - 0.9 * lf.y * lf.y), leaf);
  // bulles rondes, avec leur éclat
  vec2 cell = floor(p * 1.3), q = fract(p * 1.3) - 0.5 - (tHash2(cell + 3.0) - 0.5) * 0.5;
  float life = fract(t * 0.22 + tHash(cell)), rad = 0.04 + 0.13 * life, on = step(0.74, tHash(cell + 9.0)) * smoothstep(0.2, 0.5, d) * (1.0 - smoothstep(0.88, 0.95, life));
  float r = length(q) / rad;
  col = mix(col, mix(vec3(0.62, 0.78, 0.46), vec3(0.34, 0.52, 0.32), smoothstep(0.2, 1.0, r)), (1.0 - smoothstep(0.9, 1.0, r)) * on);
  col = mix(col, vec3(0.92, 1.0, 0.82), (1.0 - smoothstep(0.18, 0.28, length(q / rad + vec2(0.35, 0.35)))) * on);
  // écume jaunâtre contre la rive
  float hem = 1.0 - smoothstep(0.08, 0.15, d + (w2 - 0.5) * 0.14);
  col = mix(col, vec3(0.66, 0.70, 0.42), hem * 0.75);
  bump *= 0.6; shine = 0.35;`,
};

/** Surface d'une mare : un disque un peu plus large que la rive, le shader coupe ce qui dépasse. */
export function poolGeometry(r: number): THREE.BufferGeometry {
  const g = new THREE.CircleGeometry(r * 1.2 + 0.6, 48);
  g.rotateX(-Math.PI / 2);
  g.setAttribute('aR', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(r), 1));
  return g;
}
