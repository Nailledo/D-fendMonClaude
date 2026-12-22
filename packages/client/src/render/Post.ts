import * as THREE from 'three';

/**
 * Image finale : halo des choses qui brillent, étalonnage des couleurs, lissage des bords.
 *
 * La scène est rendue dans une texture au lieu de l'écran, dans le même espace de couleurs que l'écran
 * (sinon toutes les transparences et tous les effets additifs changeraient d'aspect), mais en virgule flottante :
 * ce qui dépasse 1 (cristaux, lave, torches, sorts) est gardé, et c'est cela seul qui rayonne.
 */

const QUAD_VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

/** Premier niveau : ne garde que ce qui dépasse le blanc, avec une épaule douce (pas de scintillement). */
const BRIGHT_FRAG = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tIn; uniform vec2 uPx; uniform float uKnee;
vec3 pickUp(vec2 o) {
  vec3 c = min(texture2D(tIn, vUv + o * uPx).rgb, vec3(4.0));
  float m = max(c.r, max(c.g, c.b));
  return c * smoothstep(uKnee, uKnee + 0.55, m);
}
void main() {
  vec3 c = pickUp(vec2(-1.0, -1.0)) + pickUp(vec2(1.0, -1.0)) + pickUp(vec2(-1.0, 1.0)) + pickUp(vec2(1.0, 1.0));
  gl_FragColor = vec4(c * 0.25, 1.0);
}`;

const DOWN_FRAG = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tIn; uniform vec2 uPx;
void main() {
  vec3 c = texture2D(tIn, vUv).rgb * 4.0;
  c += texture2D(tIn, vUv + vec2(-1.0, -1.0) * uPx).rgb + texture2D(tIn, vUv + vec2(1.0, -1.0) * uPx).rgb;
  c += texture2D(tIn, vUv + vec2(-1.0, 1.0) * uPx).rgb + texture2D(tIn, vUv + vec2(1.0, 1.0) * uPx).rgb;
  gl_FragColor = vec4(c * 0.125, 1.0);
}`;

/** Remontée : flou en tente, ajouté au niveau supérieur. */
const UP_FRAG = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tIn; uniform vec2 uPx;
void main() {
  vec3 c = vec3(0.0);
  c += texture2D(tIn, vUv + vec2(-2.0, 0.0) * uPx).rgb + texture2D(tIn, vUv + vec2(2.0, 0.0) * uPx).rgb;
  c += texture2D(tIn, vUv + vec2(0.0, -2.0) * uPx).rgb + texture2D(tIn, vUv + vec2(0.0, 2.0) * uPx).rgb;
  c += (texture2D(tIn, vUv + vec2(-1.0, 1.0) * uPx).rgb + texture2D(tIn, vUv + vec2(1.0, 1.0) * uPx).rgb) * 2.0;
  c += (texture2D(tIn, vUv + vec2(-1.0, -1.0) * uPx).rgb + texture2D(tIn, vUv + vec2(1.0, -1.0) * uPx).rgb) * 2.0;
  gl_FragColor = vec4(c / 12.0, 1.0);
}`;

const FINAL_FRAG = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tIn, tGlow; uniform vec2 uPx;
uniform vec3 uShadow, uLight, uGrade; // uGrade : halo, saturation, vignette
float luma(vec3 c) { return dot(min(c, vec3(1.0)), vec3(0.299, 0.587, 0.114)); }
vec3 scene(vec2 uv) {
#ifdef LISSE
  // lissage des bords (FXAA), quand la carte graphique ne lisse pas elle-même
  vec3 rgbM = texture2D(tIn, uv).rgb;
  float nw = luma(texture2D(tIn, uv + vec2(-1.0, -1.0) * uPx).rgb), ne = luma(texture2D(tIn, uv + vec2(1.0, -1.0) * uPx).rgb);
  float sw = luma(texture2D(tIn, uv + vec2(-1.0, 1.0) * uPx).rgb), se = luma(texture2D(tIn, uv + vec2(1.0, 1.0) * uPx).rgb), m = luma(rgbM);
  float lo = min(m, min(min(nw, ne), min(sw, se))), hi = max(m, max(max(nw, ne), max(sw, se)));
  if (hi - lo < max(0.05, hi * 0.12)) return rgbM;
  vec2 dir = vec2(-((nw + ne) - (sw + se)), (nw + sw) - (ne + se));
  float red = max((nw + ne + sw + se) * 0.03125, 0.0078125);
  dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + red), -8.0, 8.0) * uPx;
  vec3 a = 0.5 * (texture2D(tIn, uv + dir * (1.0 / 3.0 - 0.5)).rgb + texture2D(tIn, uv + dir * (2.0 / 3.0 - 0.5)).rgb);
  vec3 b = a * 0.5 + 0.25 * (texture2D(tIn, uv - dir * 0.5).rgb + texture2D(tIn, uv + dir * 0.5).rgb);
  float lb = luma(b);
  return lb < lo || lb > hi ? a : b;
#else
  return texture2D(tIn, uv).rgb;
#endif
}
void main() {
  vec3 c = scene(vUv);
  c += texture2D(tGlow, vUv).rgb * uGrade.x;
  // épaule : les hautes lumières se tassent au lieu de brûler en aplat blanc
  c = mix(c, 1.0 - 0.18 * exp(-(c - 0.82) / 0.18), step(0.82, c));
  float l = dot(c, vec3(0.299, 0.587, 0.114));
  c = mix(vec3(l), c, uGrade.y);
  c *= mix(uShadow, uLight, smoothstep(0.05, 0.85, l));
  vec2 v = vUv - 0.5;
  c *= 1.0 - uGrade.z * smoothstep(0.16, 0.56, dot(v, v));
  // grain imperceptible : évite les paliers dans les dégradés
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  gl_FragColor = vec4(c, 1.0);
}`;

/** Lumière du soleil qui déborde dans l'image, ondoyante : très douce, elle est calculée au quart de l'image, avec le halo. */
const SUN_FRAG = /* glsl */ `
varying vec2 vUv;
uniform vec3 uSunCol; uniform vec2 uSun; uniform float uTime;
void main() {
  vec2 q = vUv - uSun;
  float a = atan(q.y, q.x), r = length(q);
  float rays = 0.72 + 0.16 * sin(a * 9.0 + uTime * 0.11) + 0.12 * sin(a * 23.0 - uTime * 0.17);
  gl_FragColor = vec4(uSunCol * pow(max(0.0, 1.0 - r * 0.72), 2.6) * rays, 1.0);
}`;

export interface Grade {
  /** intensité du halo, saturation, vignettage, débord du soleil */
  halo: number; sat: number; vig: number; sun: number;
  shadow: THREE.Color; light: THREE.Color; sunCol: THREE.Color;
}

export class Post {
  readonly grade: Grade = { halo: 0.8, sat: 1.05, vig: 0.25, sun: 0.1, shadow: new THREE.Color(1, 1, 1), light: new THREE.Color(1, 1, 1), sunCol: new THREE.Color(1, 0.9, 0.7) };
  private rt!: THREE.WebGLRenderTarget;
  private levels: THREE.WebGLRenderTarget[] = [];
  private w = 0;
  private h = 0;
  private type: THREE.TextureDataType;
  private quad: THREE.Mesh;
  private stage = new THREE.Scene();
  private cam = new THREE.Camera();
  private bright: THREE.ShaderMaterial;
  private down: THREE.ShaderMaterial;
  private up: THREE.ShaderMaterial;
  private final: THREE.ShaderMaterial;
  private sun: THREE.ShaderMaterial;

  constructor(private gl: THREE.WebGLRenderer, private samples: number) {
    // virgule flottante si le GPU sait dessiner dedans, sinon 8 bits (le halo se limite alors au blanc pur)
    this.type = gl.extensions.has('EXT_color_buffer_float') || gl.extensions.has('EXT_color_buffer_half_float') ? THREE.HalfFloatType : THREE.UnsignedByteType;
    const mat = (fragmentShader: string, uniforms: Record<string, THREE.IUniform>, more: Partial<THREE.ShaderMaterialParameters> = {}) =>
      new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, fragmentShader, uniforms: { tIn: { value: null }, uPx: { value: new THREE.Vector2() }, ...uniforms }, depthTest: false, depthWrite: false, toneMapped: false, ...more });
    this.bright = mat(BRIGHT_FRAG, { uKnee: { value: this.type === THREE.HalfFloatType ? 1.0 : 0.9 } });
    this.down = mat(DOWN_FRAG, {});
    this.up = mat(UP_FRAG, {}, { blending: THREE.AdditiveBlending, transparent: true });
    const g = this.grade;
    this.final = mat(FINAL_FRAG, {
      tGlow: { value: null }, uShadow: { value: g.shadow }, uLight: { value: g.light }, uGrade: { value: new THREE.Vector3() },
    }, samples > 0 ? {} : { defines: { LISSE: 1 } });
    this.sun = mat(SUN_FRAG, { uSunCol: { value: new THREE.Color() }, uSun: { value: new THREE.Vector2(-0.06, 1.12) }, uTime: { value: 0 } }, { blending: THREE.AdditiveBlending, transparent: true });
    this.quad = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)), this.final);
    this.quad.frustumCulled = false;
    this.stage.add(this.quad);
  }

  private target(w: number, h: number, samples: number, depth: boolean) {
    const t = new THREE.WebGLRenderTarget(w, h, { type: this.type, samples, depthBuffer: depth, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false });
    if (depth) {
      // couleurs écrites comme sur l'écran (sRVB) : three.js ne le fait que pour les cibles marquées ainsi
      (t as THREE.WebGLRenderTarget & { isXRRenderTarget?: boolean }).isXRRenderTarget = true;
      t.texture.colorSpace = THREE.SRGBColorSpace;
      t.texture.internalFormat = this.type === THREE.HalfFloatType ? 'RGBA16F' : 'RGBA8';
    }
    return t;
  }

  private resize() {
    const s = this.gl.getDrawingBufferSize(new THREE.Vector2());
    if (s.x === this.w && s.y === this.h) return;
    this.w = s.x;
    this.h = s.y;
    this.release();
    this.rt = this.target(s.x, s.y, this.samples, true);
    // le halo n'a pas besoin de détail : il part du quart de l'image, puis se divise par deux
    let w = s.x >> 2, h = s.y >> 2;
    for (let i = 0; i < 5 && Math.min(w, h) >= 8; i++, w >>= 1, h >>= 1) this.levels.push(this.target(w, h, 0, false));
  }

  private pass(m: THREE.ShaderMaterial, input: THREE.WebGLRenderTarget, out: THREE.WebGLRenderTarget | null) {
    this.quad.material = m;
    m.uniforms.tIn.value = input.texture;
    (m.uniforms.uPx.value as THREE.Vector2).set(1 / input.width, 1 / input.height);
    this.gl.setRenderTarget(out);
    this.gl.render(this.stage, this.cam);
  }

  render(scene: THREE.Scene, camera: THREE.Camera, time: number) {
    this.resize();
    const gl = this.gl, L = this.levels, g = this.grade;
    gl.setRenderTarget(this.rt);
    gl.render(scene, camera);
    const clear = gl.autoClear;
    gl.autoClear = false;
    if (L.length) {
      this.pass(this.bright, this.rt, L[0]);
      for (let i = 1; i < L.length; i++) this.pass(this.down, L[i - 1], L[i]);
      for (let i = L.length - 1; i > 0; i--) this.pass(this.up, L[i], L[i - 1]);
      if (g.sun > 0.004) {
        // la dernière passe multiplie tout ce calque par l'intensité du halo
        (this.sun.uniforms.uSunCol.value as THREE.Color).copy(g.sunCol).multiplyScalar(g.sun / Math.max(0.05, g.halo));
        this.sun.uniforms.uTime.value = time;
        this.pass(this.sun, L[1] ?? L[0], L[0]);
      }
      this.final.uniforms.tGlow.value = L[0].texture;
    }
    (this.final.uniforms.uGrade.value as THREE.Vector3).set(g.halo, g.sat, g.vig);
    this.pass(this.final, this.rt, null);
    gl.autoClear = clear;
  }

  private release() {
    this.rt?.dispose();
    for (const l of this.levels) l.dispose();
    this.levels = [];
  }

  dispose() {
    this.release();
    this.w = this.h = 0;
  }
}
