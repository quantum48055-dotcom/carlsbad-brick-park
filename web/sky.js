// Sky dome with the same gradient as the Cycles world (render/preview.py): horizon → zenith by view elevation **
// exponent, evaluated per pixel (per-vertex colours band near the horizon, where the exponent is steep). Below the horizon
// it shows the horizon colour like the Cycles world, or `below` (the lawn bounce) when it is used as the environment light.
import * as THREE from 'three';
import { asin, atan, fract, max, min, mix, normalize, positionGeometry, pow, texture, uniform, varying, vec2 } from 'three/tsl';

const tone = (c, key) => (c ? new THREE.Color(c[key]).multiplyScalar(c.strength) : new THREE.Color());

export function skyDome(sky, below = null) {
  const lit = (hex, k) => new THREE.Color(hex).multiplyScalar(k);
  const horizon = uniform(lit(sky.horizon, sky.strength)), zenith = uniform(lit(sky.zenith, sky.strength)), exponent = uniform(sky.exponent);
  const under = uniform(below ? below.clone() : lit(sky.horizon, sky.strength));
  const shade = uniform(tone(sky.clouds, 'shade')), light = uniform(tone(sky.clouds, 'color'));
  const dir = normalize(varying(positionGeometry)), up = dir.y;
  let colour = mix(horizon, zenith, pow(max(up, 0), exponent));
  if (sky.clouds?.map) {
    const top = THREE.MathUtils.degToRad(sky.clouds.top_deg ?? 90);
    const at = vec2(fract(atan(dir.z.negate(), dir.x).div(Math.PI * 2)), min(asin(min(max(up, 0), 1)).div(top), 1));
    const cloud = texture(sky.clouds.map, at).level(0);
    colour = mix(colour, mix(shade, light, cloud.g), cloud.r);
  }
  const mat = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, depthWrite: false, fog: false });
  mat.name = 'sky';
  mat.colorNode = up.lessThan(0).select(under, colour);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(15000, 48, 24), mat);
  dome.userData.setSky = (q) => {
    horizon.value.copy(lit(q.horizon, q.strength));
    zenith.value.copy(lit(q.zenith, q.strength));
    if (!below) under.value.copy(horizon.value);
    exponent.value = q.exponent;
    shade.value.copy(tone(q.clouds, 'shade'));
    light.value.copy(tone(q.clouds, 'color'));
  };
  dome.name = 'sky_dome';
  dome.renderOrder = -1;
  dome.frustumCulled = false;
  return dome;
}
