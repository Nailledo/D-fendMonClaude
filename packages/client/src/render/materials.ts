import * as THREE from 'three';

/**
 * Rampe de lumière douce : l'ombre glisse vers la lumière sans marche visible (les trois paliers
 * d'avant dessinaient des bandes dures sur les volumes ronds).
 */
function gradientMap(): THREE.DataTexture {
  const n = 128, data = new Uint8Array(n * 4);
  for (let i = 0; i < n; i++) {
    const x = i / (n - 1), t = Math.min(1, Math.max(0, (x - 0.28) / 0.54));
    data.fill(Math.round(255 * (0.3 + 0.7 * t * t * (3 - 2 * t))), i * 4, i * 4 + 3);
    data[i * 4 + 3] = 255;
  }
  const t = new THREE.DataTexture(data, n, 1, THREE.RGBAFormat);
  t.minFilter = THREE.LinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  return t;
}

/** torches éclairant les modèles la nuit (au plus) */
export const LAMPS = 12;
export const uniforms = {
  uTime: { value: 0 },
  /** x : force de l'ombre des nuages, y : éclat des choses lumineuses (fenêtres, cristaux), z : force des torches */
  uAmb: { value: new THREE.Vector4(0.8, 1.15, 0, 0) },
  /** torches : x, z, hauteur de la flamme, rayon² (0 = éteinte) */
  uLamps: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) },
};

/** Ombre des nuages au point `p` (0..1) : grandes formes molles qui dérivent, les mêmes sur le sol et sur les modèles. */
export const CLOUD_GLSL = /* glsl */ `
float cloudShade(vec2 p, float t) {
  float c = sin(p.x * 0.105 - t * 0.085 + 1.6 * sin(p.y * 0.075 + 0.4)) + sin(p.y * 0.125 + t * 0.05 + 1.4 * sin(p.x * 0.085 - t * 0.03 + 2.0));
  return smoothstep(0.55, 1.35, c);
}
`;
/** Ce que l'ombre des nuages laisse passer : un peu plus froid que la lumière directe. */
export const CLOUD_TINT = 'vec3(0.70, 0.74, 0.86)';

const AMB_VERT = CLOUD_GLSL + /* glsl */ `
uniform vec4 uAmb; uniform vec4 uLamps[${LAMPS}];
varying vec2 vAmb;
/** x : ombre des nuages, y : lueur des torches proches */
vec2 ambiance(vec3 p, float t) {
  float lamp = 0.0;
  if (uAmb.z > 0.01) for (int i = 0; i < ${LAMPS}; i++) {
    vec4 l = uLamps[i];
    if (l.w <= 0.0) continue;
    vec3 d = p - vec3(l.x, l.z, l.y);
    lamp += pow(max(0.0, 1.0 - dot(d, d) / l.w), 2.0);
  }
  return vec2(cloudShade(p.xz, t) * uAmb.x, min(lamp, 1.3) * uAmb.z);
}
`;
const AMB_PROJECT = /* glsl */ `
#include <project_vertex>
{
  vec4 ambP = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
    ambP = instanceMatrix * ambP;
  #endif
  vAmb = ambiance((modelMatrix * ambP).xyz, uTime);
}`;
const AMB_FRAGMENT = /* glsl */ `
outgoingLight *= mix(vec3(1.0), ${CLOUD_TINT}, vAmb.x);
outgoingLight += diffuseColor.rgb * vec3(1.0, 0.60, 0.26) * vAmb.y;
`;

let grad: THREE.DataTexture | null = null;
export function toonGradient() {
  return (grad ??= gradientMap());
}

/** Matériau du décor statique. */
export function worldMaterial(): THREE.MeshToonMaterial {
  return new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: toonGradient() });
}

const ANIM_HEAD = /* glsl */ `
attribute vec4 aAnim;
attribute float aWeight;
attribute vec4 iAnim;
attribute vec4 iTint;
attribute vec3 iTeam;
/** pose : x = geste ponctuel (0..1 : tir, sort), y = recul au coup (1 → 0), z = roulis (rad), w = vie (0 statique, 0..1 apparition, -1..0 mort) */
attribute vec4 iPose;
/** peau : sommets marqués (aSkin) × couleur de peau de l'instance (iSkin) */
attribute vec3 aSkin;
attribute vec3 iSkin;
uniform float uTime;
float easeBack(float p) { float q = p - 1.0; return 1.0 + 2.70158 * q * q * q + 1.70158 * q * q; }
/** cycle d'attaque : élan lent, frappe rapide, retour (0 = repos, < 0 armé, > 0 frappe) */
float strikeCurve(float ph) {
  float wind = smoothstep(0.0, 0.55, ph);
  float hit = smoothstep(0.55, 0.66, ph);
  float back = smoothstep(0.66, 1.0, ph);
  return mix(mix(-wind, 1.0, hit), 0.0, back);
}
vec3 rotX(vec3 p, float a) { float c = cos(a), s = sin(a); return vec3(p.x, c * p.y - s * p.z, s * p.y + c * p.z); }
vec3 rotZ(vec3 p, float a) { float c = cos(a), s = sin(a); return vec3(c * p.x - s * p.y, s * p.x + c * p.y, p.z); }
vec3 rotY(vec3 p, float a) { float c = cos(a), s = sin(a); return vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z); }
/** bras d'un héros : tangage (avant/arrière), écartement (roulis) puis rotation horizontale autour de l'épaule */
vec3 armMove(vec3 p, vec3 sh, vec3 a) { return rotY(rotZ(rotX(p - sh, a.x), a.y), a.z) + sh; }
/** pose d'une arme : angle du bras a et angle voulu de l'arme th (depuis la verticale, + vers l'avant) → poignet */
vec2 grip(float a, float th) { return vec2(a, th - a); }
`;

const ANIM_BEGIN = /* glsl */ `
vec3 transformed = vec3(position);
{
  float part = aAnim.x;
  vec3 pivot = aAnim.yzw;
  // phase de marche cumulée côté CPU (stride.ts) : 0 = immobile
  float spd = iAnim.y;
  float t = spd;
  float mode = iAnim.w;
  float life = iPose.w;
  float alive = life != 0.0 ? 1.0 : 0.0;
  float walk = spd > 0.0 ? 1.0 : 0.0;
  // phase d'attaque propre à chaque instance
  float atk = fract(uTime * 1.25 + iAnim.x * 0.37);
  float strike = strikeCurve(atk);
  // style d'animation (0 générique, 1 épée, 2 arc, 3 marteau, 4 bâton, 5 bâton à crâne, 6 lance-fioles) codé avec le mode : w = combat + 2 × style
  float style = floor(iAnim.w * 0.5 + 0.01);
  mode -= style * 2.0;
  if (mode > 0.5 && mode < 1.5) walk = 0.25;
  // geste : 0..1 = tir, 1..2 = sort (héros)
  float fireP = iPose.x > 0.0 && iPose.x <= 1.0 && alive > 0.5 ? iPose.x : 0.0;
  float castP = iPose.x > 1.0 && alive > 0.5 ? iPose.x - 1.0 : 0.0;
  float gesture = style > 0.5 ? sin(3.14159 * castP) : (iPose.x > 0.0 && alive > 0.5 ? sin(3.14159 * clamp(iPose.x, 0.0, 1.0)) : 0.0);
  // ---- poses des héros armés : bras (tangage, écartement, rotation), poignets, torsion et inclinaison du corps
  vec3 armR = vec3(0.0), armL = vec3(0.0);
  float wristR = 0.0, wristL = 0.0, twist = 0.0, lean = 0.0;
  if (style > 0.5 && alive > 0.5) {
    float fight = mode > 0.5 && mode < 1.5 ? 1.0 : 0.0;
    float rate = style < 1.5 ? 1.0 : style < 2.5 ? 1.3 : style < 3.5 ? 0.85 : style < 5.5 ? 0.9 : 1.05;
    float ph = fract(uTime * rate + iAnim.x * 0.37);
    float sc = strikeCurve(ph);
    float wind = max(-sc, 0.0) * fight, hit = max(sc, 0.0) * fight;
    float sw = sin(t) * 0.4 * walk * (1.0 - fight);
    float spell = sin(3.14159 * castP);
    vec2 r, l;
    if (style < 1.5) {
      // épée : garde haute, armé au-dessus de la tête, taille en diagonale
      r = grip(-0.3 - sw, 0.6);
      vec2 guard = grip(-1.0, 0.3), up = grip(-2.5, -1.2), down = grip(-0.6, 2.0);
      r = mix(r, guard, fight);
      r += (up - guard) * wind + (down - guard) * hit;
      armR.y = -0.5 * wind + 0.35 * hit;
      twist = -0.35 * wind + 0.35 * hit;
      lean = -0.1 * wind + 0.22 * hit;
      l = vec2(mix(sw, -0.6, fight) - 0.3 * wind, 0.0);
      armL.y = 0.2 * fight;
      // sort : l'épée levée vers le ciel
      r = mix(r, grip(-2.9, -0.1), spell);
      l = mix(l, vec2(-0.5, 0.0), spell);
    } else if (style < 2.5) {
      // arc (main gauche) : visée de côté, corde tirée jusqu'à la joue, relâchée au tir
      l = grip(-0.25 + sw, 0.9);
      r = vec2(-0.2 - sw, 0.0);
      // coup d'arc au corps à corps
      l = mix(l, grip(-0.8, 0.4), fight);
      l += (grip(-1.9, -0.6) - grip(-0.8, 0.4)) * wind + (grip(-0.5, 1.6) - grip(-0.8, 0.4)) * hit;
      r.x = mix(r.x, -0.4, fight);
      float aim = fireP > 0.0 ? 1.0 - smoothstep(0.75, 1.0, fireP) : 0.0;
      float draw = smoothstep(0.12, 0.55, fireP);
      float snap = fireP > 0.0 ? 1.0 - smoothstep(0.0, 0.12, fireP) : 0.0;
      l = mix(l, grip(-1.5, 0.12), aim);
      armL.z = -0.45 * aim;
      // main droite : sur la corde contre l'arc, puis ramenée vers la poitrine (corde tirée le long de la flèche)
      r = mix(r, vec2(mix(-1.55, -1.67, draw), 0.0), aim);
      armR.z = mix(0.0, mix(0.95, 1.33, draw), aim);
      armR.y = -0.45 * snap * aim;
      twist = -0.5 * aim;
      lean = -0.05 * aim;
      // sort : tir vers le ciel
      l = mix(l, grip(-2.3, -0.8), spell);
      r = mix(r, vec2(-2.0, 0.0), spell);
      armR.z = mix(armR.z, 0.6, spell);
      armL.z = mix(armL.z, 0.3, spell);
      twist = mix(twist, -0.4, spell);
    } else if (style < 3.5) {
      // marteau : tenu droit à côté du corps, tête en haut (lisible sous tous les angles de caméra),
      // frappe à deux mains au-dessus de la tête jusqu'au sol
      r = grip(-0.35 - sw * 0.3, 0.12);
      vec2 guard = grip(-1.0, 0.2), up = grip(-2.7, -1.9), down = grip(-1.0, 1.85);
      float slam = strikeCurve(clamp(castP, 0.0, 1.0)) * step(0.001, castP);
      float wind2 = max(wind, max(-slam, 0.0)), hit2 = max(hit, max(slam, 0.0));
      float act = max(fight, step(0.001, castP));
      r = mix(r, guard, act);
      r += (up - guard) * wind2 + (down - guard) * hit2;
      // main gauche sur le manche
      l = mix(vec2(sw, 0.0), vec2(r.x + 0.15, 0.0), act);
      armL.y = 0.3 * act;
      armL.z = 0.4 * act;
      armR.z = 0.25 * act;
      lean = -0.15 * wind2 + 0.3 * hit2;
      twist = 0.0;
    } else if (style < 4.5) {
      // bâton : appui à la marche, pointé vers la cible au tir, levé au ciel pour les sorts
      r = grip(-0.25 - sw * 0.5, 0.15);
      vec2 guard = grip(-0.8, 0.6), back = grip(-0.3, -0.6), jab = grip(-1.4, 1.6);
      r = mix(r, guard, fight);
      r += (back - guard) * wind + (jab - guard) * hit;
      l = vec2(sw, 0.0);
      float thrust = fireP > 0.0 ? sin(3.14159 * min(fireP * 1.4, 1.0)) : 0.0;
      r = mix(r, grip(-1.35, 1.25), thrust);
      l = mix(l, vec2(-1.2, 0.0), thrust);
      armL.z = -0.25 * thrust;
      lean = 0.12 * thrust + 0.15 * hit;
      r = mix(r, grip(-2.6, -0.1), spell);
      l = mix(l, vec2(-2.4, 0.0), spell);
      armL.y = 0.3 * spell;
    } else if (style < 5.5) {
      // nécromancien : bâton à crâne tenu bas, fauche de côté au contact ; au tir, la main gauche
      // se tend vers la cible (drain) ; invocation : les deux bras écartés, levés vers le ciel
      r = grip(-0.15 - sw * 0.4, 0.05);
      vec2 guard = grip(-0.9, 0.2), back = grip(-1.9, -1.0), sweep = grip(-0.8, 1.9);
      r = mix(r, guard, fight);
      r += (back - guard) * wind + (sweep - guard) * hit;
      armR.z = 0.45 * wind - 0.55 * hit;
      twist = -0.55 * wind + 0.55 * hit;
      l = vec2(sw * 0.6 - 0.3, 0.0);
      float reach = fireP > 0.0 ? sin(3.14159 * min(fireP * 1.3, 1.0)) : 0.0;
      l = mix(l, vec2(-1.55, 0.0), reach);
      armL.z = -0.15 * reach;
      r = mix(r, grip(-0.5, 0.3), reach);
      lean = 0.12 * reach + 0.12 * hit;
      r = mix(r, grip(-2.4, 0.3), spell);
      l = mix(l, vec2(-2.4, 0.0), spell);
      armR.y = mix(armR.y, -0.6, spell);
      armL.y = mix(armL.y, -0.6, spell);
      lean = mix(lean, -0.18, spell);
    } else {
      // artificier : lance-fioles porté à deux mains devant le ventre ; au tir, armé derrière l'épaule
      // puis lancé par-dessus ; au contact, coup de crosse ; sort : brandi au-dessus de la tête
      r = grip(-0.75 - sw * 0.2, 0.75);
      l = vec2(-0.55 + sw * 0.3, 0.0);
      armL.y = 0.35;
      vec2 guard = grip(-0.9, 0.7), back = grip(-0.4, -0.4), jab = grip(-1.5, 1.4);
      r = mix(r, guard, fight);
      r += (back - guard) * wind + (jab - guard) * hit;
      float cock = fireP > 0.0 ? smoothstep(0.0, 0.3, fireP) * (1.0 - smoothstep(0.3, 0.5, fireP)) : 0.0;
      float rel = fireP > 0.0 ? smoothstep(0.3, 0.5, fireP) * (1.0 - smoothstep(0.75, 1.0, fireP)) : 0.0;
      r = mix(r, grip(-2.7, -1.3), cock);
      r = mix(r, grip(-1.25, 1.35), rel);
      l = mix(l, vec2(-1.35, 0.0), cock + rel * 0.6);
      armL.y = mix(armL.y, 0.0, min(1.0, cock + rel));
      twist = -0.45 * cock + 0.4 * rel - 0.2 * wind + 0.25 * hit;
      lean = -0.12 * cock + 0.2 * rel + 0.15 * hit;
      r = mix(r, grip(-2.7, 0.2), spell);
      l = mix(l, vec2(-2.3, 0.0), spell);
      armL.y = mix(armL.y, 0.25, spell);
    }
    armR.x = r.x; wristR = r.y;
    armL.x = l.x; wristL = l.y;
  }
  vec3 moved = transformed;
  // parties 10 et 11 : armes tenues ; 12 à 15 : machines de guerre (plus bas) ; 16 à 18 : mécanismes des bâtiments
  bool weapon = part > 9.5 && part < 11.5;
  if (style > 0.5 && (part > 2.5 && part < 4.5 || weapon)) {
    // bras et armes des héros (parties 10 et 11 : arme en main droite / gauche, pivot = la main, épaule au-dessus)
    bool right = part > 3.5 && part < 4.5 || weapon && part < 10.5;
    vec3 a = right ? armR : armL;
    a.y *= right ? 1.0 : -1.0;
    a.z *= right ? 1.0 : -1.0;
    vec3 p = transformed, sh = pivot;
    if (weapon) {
      sh = pivot + vec3(0.0, aWeight, 0.0);
      p = rotX(p - pivot, right ? wristR : wristL) + pivot;
    }
    moved = armMove(p, sh, a);
  } else if (weapon) {
    // arme hors style (repli) : suit simplement le corps
    moved = transformed;
  } else if (part > 15.5 && part < 16.5) {
    // roue, ailes de moulin : tournent autour de l'axe z du modèle
    moved = rotZ(transformed - pivot, -uTime * 1.6 - iAnim.x) + pivot;
  } else if (part > 16.5 && part < 17.5) {
    // wagonnet : sort de la galerie, attend chargé, y rentre (cycle de 7 s, décalé par bâtiment)
    float c = fract(uTime / 7.0 + iAnim.x * 0.13) * 7.0;
    float ex = smoothstep(0.0, 1.4, c) * (1.0 - smoothstep(4.2, 5.6, c));
    moved.z += (ex - 1.0) * 0.75;
    moved.y += abs(sin(c * 9.0)) * 0.015 * step(0.05, ex) * step(ex, 0.95);
    // caché au fond de la galerie : réduit à rien
    moved = mix(pivot, moved, smoothstep(0.0, 0.25, ex));
  } else if (part > 17.5 && part < 18.5) {
    // flamme : vacille autour de sa base
    float f = 1.0 + 0.22 * sin(uTime * 13.0 + iAnim.x * 5.0) + 0.12 * sin(uTime * 23.0 + iAnim.x);
    vec3 d = transformed - pivot;
    moved = pivot + vec3(d.x * (1.0 + 0.1 * sin(uTime * 17.0)), d.y * f, d.z * (1.0 + 0.1 * cos(uTime * 15.0)));
  } else if (part > 0.5 && part < 2.5) {
    float s = (part < 1.5 ? 1.0 : -1.0) * sin(t) * 0.6 * walk;
    // fente pendant la frappe : jambe avant en avant, jambe arrière en arrière
    if (mode > 0.5 && mode < 1.5) s += (part < 1.5 ? 0.35 : -0.25) * max(strike, 0.0);
    moved = rotX(transformed - pivot, s) + pivot;
  } else if (part > 2.5 && part < 4.5) {
    float s = (part < 3.5 ? -1.0 : 1.0) * sin(t) * 0.45 * walk;
    if (mode > 0.5 && mode < 1.5) {
      // bras droit : arme levée derrière la tête puis abattue ; bras gauche : garde
      s = part < 3.5 ? -0.55 - 0.25 * max(-strike, 0.0) : mix(-0.5, -2.7, max(-strike, 0.0)) + 2.2 * max(strike, 0.0);
    }
    // sort ou geste : les deux bras se lèvent
    s = mix(s, -2.6, gesture);
    moved = rotX(transformed - pivot, s) + pivot;
  } else if (part > 4.5 && part < 6.5) {
    // grands battements (≈ 55° de part et d'autre), descente puissante et remontée plus lente,
    // avec de courtes phases de vol plané (ailes tenues relevées)
    float flap = sin(uTime * 6.5 + iAnim.x * 3.1);
    flap = flap > 0.0 ? sqrt(flap) : flap * 0.8;
    float glide = smoothstep(0.6, 0.9, sin(uTime * 0.6 + iAnim.x * 1.7));
    float side = part < 5.5 ? 1.0 : -1.0;
    float s = side * (0.1 + flap * mix(0.95, 0.15, glide));
    // le bout de l'aile suit avec un temps de retard : l'aile se plie au lieu de rester une planche
    float reach = clamp(abs(transformed.x - pivot.x) * 1.2, 0.0, 1.5);
    s += side * reach * 0.35 * cos(uTime * 6.5 + iAnim.x * 3.1) * (1.0 - glide);
    moved = rotZ(transformed - pivot, s) + pivot;
  } else if (part > 7.5 && part < 8.5) {
    moved.x += sin(uTime * 1.7 + iAnim.x + position.x) * 0.07 * max(position.y, 0.0);
    moved.z += cos(uTime * 1.3 + iAnim.x) * 0.04 * max(position.y, 0.0);
  } else if (part > 8.5 && part < 9.5) {
    moved = rotY(transformed - pivot, uTime * 1.5 + iAnim.x) + pivot;
    moved.y += sin(uTime * 2.0 + iAnim.x) * 0.12;
  }
  // fondu aux articulations (modèles importés : aWeight < 1 près des jointures)
  transformed = mix(transformed, moved, part > 9.5 ? 1.0 : aWeight);
  if (walk > 0.5 && (part < 7.5 || weapon)) transformed.y += abs(sin(t)) * 0.07;

  if (alive > 0.5) {
    // respiration au repos, écrasement-étirement à chaque pas
    if (spd == 0.0) transformed.y *= 1.0 + sin(uTime * 2.3 + iAnim.x) * 0.022;
    else if (walk > 0.5) { float st = cos(2.0 * t) * 0.035; transformed.y *= 1.0 + st; transformed.xz *= 1.0 - st * 0.5; }
    // tout le corps accompagne la frappe : recul à l'élan, plongée à l'impact
    if (style > 0.5) transformed = rotX(rotY(transformed, twist), lean);
    else if (mode > 0.5 && mode < 1.5) transformed = rotX(transformed, strike * 0.22);
    // recul quand on est touché : bascule en arrière et écrasement
    float hit = iPose.y;
    if (hit > 0.0) {
      transformed = rotX(transformed, -hit * 0.32);
      transformed.y *= 1.0 - hit * 0.12;
      transformed.xz *= 1.0 + hit * 0.08;
    }
    // sort : petit bond
    transformed.y += gesture * 0.18;
    // roulis dans les virages
    transformed = rotZ(transformed, iPose.z);
    if (life > 0.0 && life < 1.0) {
      // apparition : jaillit du sol avec un léger dépassement
      float e = easeBack(life);
      transformed *= max(e, 0.0);
      transformed.y -= (1.0 - life) * 0.6;
    } else if (life < 0.0) {
      // mort : bascule en arrière, rebond, puis s'enfonce dans le sol
      float p = -life;
      float fall = clamp(p / 0.45, 0.0, 1.0);
      float ang = fall * fall * 1.45 - sin(clamp((p - 0.45) / 0.2, 0.0, 1.0) * 3.14159) * 0.12;
      transformed = rotX(transformed, -ang);
      transformed.y -= smoothstep(0.55, 1.0, p) * 1.1;
      transformed *= 1.0 - smoothstep(0.7, 1.0, p) * 0.4;
    }
  } else {
    // machines (tours, tourelle ; voir art/machines.ts) : y = canon qui tire (0 tous, 1 droit, 2 gauche), z = angle du bras
    if (part > 12.5 && part < 14.5 && iPose.x > 0.0 && (iPose.y < 0.5 || abs(iPose.y - (part < 13.5 ? 1.0 : 2.0)) < 0.5)) {
      // recul sec du canon, puis il revient lentement en place
      float p = clamp(iPose.x, 0.0, 1.0);
      transformed.z -= (p < 0.08 ? p / 0.08 : 1.0 - smoothstep(0.08, 1.0, p)) * 0.16;
    } else if (part > 14.5 && part < 15.5) {
      // bras de catapulte : bascule autour de son moyeu (angle > 0 : le godet monte et passe vers l'avant)
      transformed = rotX(transformed - pivot, iPose.z) + pivot;
    } else if (part > 18.5 && part < 19.5) {
      // porte de caserne : elle s'ouvre vers l'extérieur quand un soldat sort
      transformed = rotY(transformed - pivot, -iPose.z) + pivot;
    }
    if (iPose.x > 0.0 && part < 11.5) {
      // objets statiques (tours) : recul au tir, écrasement puis rebond (pas les têtes des machines, qui suivent le socle)
      float p = clamp(iPose.x, 0.0, 1.0);
      float k = sin(p * 3.14159) * (1.0 - p);
      transformed.y *= 1.0 - k * 0.16;
      transformed.xz *= 1.0 + k * 0.1;
    }
  }
}
`;

const COLOR_PATCH = /* glsl */ `
#include <color_vertex>
vColor.rgb *= mix(vec3(1.0), iSkin, aSkin.x);
vLook = aSkin.yz;
// couleur du joueur ; sur un modèle sculpté, l'ombrage peint du tissu est conservé
if (aAnim.x > 6.5 && aAnim.x < 7.5) vColor.rgb = aSkin.y > 0.0 ? vColor.rgb * pow(iTeam, vec3(1.9)) * 1.15 : iTeam;
vColor.rgb = mix(vColor.rgb, iTint.rgb, abs(iTint.a));
// teinte d'opacité négative : modèle tramé (à moitié transparent : ennemi camouflé)
vDither = iTint.a < 0.0 ? 1.0 : 0.0;
vColor.rgb = mix(vColor.rgb, vec3(1.6, 1.5, 1.4), iAnim.z);
// mort : la couleur s'assombrit ; sort : lueur
if (iPose.w < 0.0) vColor.rgb *= 1.0 - (-iPose.w) * 0.55;
if (iPose.x > 0.0 && iPose.w != 0.0) vColor.rgb += vec3(0.35, 0.3, 0.15) * sin(3.14159 * clamp(iPose.x > 1.0 ? iPose.x - 1.0 : iPose.x, 0.0, 1.0)) * (iAnim.w > 1.5 && iPose.x <= 1.0 ? 0.0 : 1.0);
`;

/**
 * Première personne : un arbre, une tour ou un ennemi collé aux yeux s'efface en trame au lieu de boucher la vue.
 * Les mains, dessinées tout devant (profondeur sous 0,04, voir Hands), ne sont pas concernées.
 */
const NEAR_FADE = /* glsl */ `
if (gl_FragCoord.z > 0.041) {
  float nearD = dot(vViewPosition, vViewPosition);
  if (nearD < 0.8 && smoothstep(0.12, 0.8, nearD) <= fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;
}`;

/**
 * Matières des modèles sculptés (vLook = brillance, lumière propre) : reflet du soleil et du ciel sur le métal poli,
 * liseré clair qui détache la silhouette du sol, lueur des fenêtres et des cristaux.
 */
const LOOK_FRAGMENT = /* glsl */ `
{
  vec3 lookV = normalize(vViewPosition);
  float lookF = 1.0 - clamp(dot(normal, lookV), 0.0, 1.0);
  vec3 lookUp = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
  float lookSky = 0.5 + 0.5 * dot(normal, lookUp);
  outgoingLight += diffuseColor.rgb * (0.36 * lookF * lookF * lookF * lookSky) + vec3(0.03, 0.04, 0.06) * lookF * lookF * lookSky;
  #if NUM_DIR_LIGHTS > 0
  if (vLook.x > 0.02) {
    vec3 lookL = directionalLights[0].direction;
    float g = vLook.x * vLook.x;
    float spec = pow(max(dot(normal, normalize(lookL + lookV)), 0.0), mix(10.0, 70.0, vLook.x));
    float refl = smoothstep(0.15, 0.95, dot(reflect(-lookV, normal), lookUp));
    outgoingLight += directionalLights[0].color * spec * g * 0.26;
    outgoingLight = mix(outgoingLight, outgoingLight * (0.80 + 0.50 * refl), g);
  }
  #endif
  outgoingLight = mix(outgoingLight, diffuseColor.rgb * LUEUR, vLook.y);
}
#include <opaque_fragment>`;

/** Matériau d'un modèle posé seul (portraits, icônes) : mêmes matières, sans animation. */
export function portraitMaterial(map: THREE.Texture | null = null, team = 0x2f6fe4): THREE.MeshToonMaterial {
  const m = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: toonGradient(), ...(map ? { map } : {}) });
  const c = new THREE.Color(team);
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = 'varying vec2 vLook;\nattribute vec3 aSkin;\nattribute vec4 aAnim;\n' + shader.vertexShader.replace('#include <color_vertex>', `#include <color_vertex>
vLook = aSkin.yz;
if (aSkin.y > 0.0 && aAnim.x > 6.5 && aAnim.x < 7.5) vColor.rgb *= vec3(${c.r.toFixed(3)}, ${c.g.toFixed(3)}, ${c.b.toFixed(3)});`);
    shader.fragmentShader = '#define LUEUR 1.15\nvarying vec2 vLook;\n' + shader.fragmentShader.replace('#include <opaque_fragment>', LOOK_FRAGMENT);
  };
  if (map?.userData.cutout) { m.alphaTest = 0.5; m.side = THREE.DoubleSide; }
  m.customProgramCacheKey = () => `portrait-${team}-${map ? 1 : 0}`;
  return m;
}

/**
 * Matériau des entités instanciées : animation procédurale dans le vertex shader.
 * Avec `map` (modèles importés), la texture est multipliée par les couleurs de sommets
 * (occlusion cuite, teinte, flash) ; sans, les couleurs de sommets font tout.
 */
export function animMaterial(map: THREE.Texture | null = null): THREE.MeshToonMaterial {
  const m = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: toonGradient(), ...(map ? { map } : {}) });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uTime: uniforms.uTime, uAmb: uniforms.uAmb, uLamps: uniforms.uLamps });
    shader.vertexShader = 'varying float vDither;\nvarying vec2 vLook;\n' + ANIM_HEAD + AMB_VERT + shader.vertexShader.replace('#include <project_vertex>', AMB_PROJECT).replace('#include <begin_vertex>', ANIM_BEGIN).replace('#include <color_vertex>', COLOR_PATCH);
    shader.fragmentShader = '#define LUEUR uAmb.y\nuniform vec4 uAmb;\nvarying vec2 vAmb;\nvarying float vDither;\nvarying vec2 vLook;\n' + shader.fragmentShader.replace('#include <opaque_fragment>', LOOK_FRAGMENT.replace('{\n', AMB_FRAGMENT + '{\n')).replace(
      '#include <clipping_planes_fragment>',
      '#include <clipping_planes_fragment>\nif (vDither > 0.5 && mod(floor(gl_FragCoord.x) + floor(gl_FragCoord.y), 2.0) < 1.0) discard;\n' + NEAR_FADE,
    );
  };
  // feuillages et herbes importés : plans texturés découpés au seuil alpha, visibles des deux côtés
  const cutout = !!map?.userData.cutout;
  if (cutout) { m.alphaTest = 0.5; m.side = THREE.DoubleSide; }
  m.customProgramCacheKey = () => (map ? (cutout ? 'anim-toon-map-cutout' : 'anim-toon-map') : 'anim-toon');
  return m;
}

/** Matériau de profondeur (ombres) animé, pour que les ombres bougent avec les modèles. */
export function animDepthMaterial(): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = uniforms.uTime;
    shader.vertexShader = ANIM_HEAD + shader.vertexShader.replace('#include <begin_vertex>', ANIM_BEGIN);
  };
  m.customProgramCacheKey = () => 'anim-depth';
  return m;
}

/** os par personnage d'équipage (3 texels chacun) */
export const CREW_BONES = 12;
/** poses de tous les équipages : une ligne par personnage, trois texels par os (lignes d'une matrice 3 × 4) */
export const crewBones = { value: null as THREE.DataTexture | null };

/** Squelette lu dans `uBones` ; `iAnim.x` = ligne du personnage, `aAnim.x` = os. */
const CREW_HEAD = /* glsl */ `
attribute vec4 aAnim;
attribute vec4 iAnim;
attribute vec4 iTint;
attribute vec3 iTeam;
attribute vec3 aSkin;
attribute vec3 iSkin;
uniform highp sampler2D uBones;
uniform float uTime;
void crewBone(out vec4 a, out vec4 b, out vec4 c) {
  int k = int(aAnim.x + 0.5) * 3, r = int(iAnim.x + 0.5);
  a = texelFetch(uBones, ivec2(k, r), 0); b = texelFetch(uBones, ivec2(k + 1, r), 0); c = texelFetch(uBones, ivec2(k + 2, r), 0);
}
`;
const CREW_BEGIN = /* glsl */ `
vec3 transformed;
{ vec4 ba, bb, bc; crewBone(ba, bb, bc); vec4 bp = vec4(position, 1.0); transformed = vec3(dot(ba, bp), dot(bb, bp), dot(bc, bp)); }
`;
const CREW_NORMAL = /* glsl */ `
#include <beginnormal_vertex>
{ vec4 ba, bb, bc; crewBone(ba, bb, bc); objectNormal = normalize(vec3(dot(ba.xyz, objectNormal), dot(bb.xyz, objectNormal), dot(bc.xyz, objectNormal)) + vec3(0.0, 1e-5, 0.0)); }
`;
const CREW_COLOR = /* glsl */ `
#include <color_vertex>
// tissu : 1 = teinte du personnage, 0,5 = couleur du joueur
vColor.rgb *= aSkin.x > 0.75 ? iSkin : aSkin.x > 0.25 ? pow(iTeam, vec3(1.9)) * 1.15 : vec3(1.0);
vLook = aSkin.yz;
vColor.rgb = mix(vColor.rgb, iTint.rgb, abs(iTint.a));
vDither = 0.0;
`;

/** Matériau des équipages : mêmes matières que les autres modèles, animés par de vrais os. */
export function crewMaterial(): THREE.MeshToonMaterial {
  const m = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: toonGradient() });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uTime: uniforms.uTime, uAmb: uniforms.uAmb, uLamps: uniforms.uLamps, uBones: crewBones });
    shader.vertexShader = 'varying float vDither;\nvarying vec2 vLook;\n' + CREW_HEAD + AMB_VERT + shader.vertexShader.replace('#include <project_vertex>', AMB_PROJECT).replace('#include <beginnormal_vertex>', CREW_NORMAL).replace('#include <begin_vertex>', CREW_BEGIN).replace('#include <color_vertex>', CREW_COLOR);
    shader.fragmentShader = '#define LUEUR uAmb.y\nuniform vec4 uAmb;\nvarying vec2 vAmb;\nvarying float vDither;\nvarying vec2 vLook;\n' + shader.fragmentShader.replace('#include <opaque_fragment>', LOOK_FRAGMENT.replace('{\n', AMB_FRAGMENT + '{\n')).replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + NEAR_FADE);
  };
  m.customProgramCacheKey = () => 'crew-toon';
  return m;
}

/** Ombre des équipages : la même pose. */
export function crewDepthMaterial(): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uTime: uniforms.uTime, uBones: crewBones });
    shader.vertexShader = CREW_HEAD + shader.vertexShader.replace('#include <begin_vertex>', CREW_BEGIN);
  };
  m.customProgramCacheKey = () => 'crew-depth';
  return m;
}

/** Barres de vie : quads instanciés orientés vers la caméra. */
export function hpBarMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    transparent: true,
    uniforms: {},
    vertexShader: /* glsl */ `
      attribute vec2 iHp; // fraction, largeur
      varying vec2 vP;
      varying float vHp, vW;
      void main() {
        vHp = iHp.x;
        vW = iHp.y;
        vP = position.xy * vec2(iHp.y, 0.13);
        vec4 center = modelViewMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
        // vue du héros : de près, la barre garde sa taille à l'écran
        center.xy += vP * min(1.0, -center.z / 5.0);
        gl_Position = projectionMatrix * center;
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vP;
      varying float vHp, vW;
      void main() {
        const float R = 0.065, BORD = 0.02;
        float d = length(vec2(max(abs(vP.x) - vW * 0.5 + R, 0.0), vP.y)) - R;
        if (d > 0.0) discard;
        if (d > -BORD) { gl_FragColor = vec4(0.15, 0.08, 0.035, 0.95); return; }
        float u = (vP.x + vW * 0.5 - BORD) / (vW - 2.0 * BORD);
        vec3 c = u <= vHp ? mix(vec3(0.85, 0.16, 0.1), vec3(0.35, 0.85, 0.2), smoothstep(0.25, 0.6, vHp)) : vec3(0.3, 0.13, 0.08);
        c *= vP.y > 0.012 ? 1.18 : 1.0;
        gl_FragColor = vec4(c, 0.95);
      }`,
  });
}
