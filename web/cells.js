// Phone tier (loop 40): cuts one big merged mesh (visitors, lamps and benches) into square cells that share its vertex
// data, so the renderer can skip the cells that are out of view or too far away to read.
import * as THREE from 'three';

export function cutIntoCells(mesh, cell = 60) {
  const pos = mesh.geometry.getAttribute('position'), idx = mesh.geometry.index;
  if (!idx) return [];
  mesh.updateWorldMatrix(true, false);
  const v = new THREE.Vector3(), groups = new Map();
  for (let t = 0; t < idx.count; t += 3) {
    v.fromBufferAttribute(pos, idx.getX(t)).applyMatrix4(mesh.matrixWorld);
    const key = `${Math.floor(v.x / cell)}_${Math.floor(v.z / cell)}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(idx.getX(t), idx.getX(t + 1), idx.getX(t + 2));
  }
  const cells = [];
  for (const [key, list] of groups) {
    const g = new THREE.BufferGeometry();
    for (const name of Object.keys(mesh.geometry.attributes)) g.setAttribute(name, mesh.geometry.getAttribute(name));
    g.setIndex(list);
    const box = new THREE.Box3();
    for (const i of list) box.expandByPoint(v.fromBufferAttribute(pos, i));
    g.boundingBox = box;
    g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());   // of this cell only, not of the shared vertices
    const part = new THREE.Mesh(g, mesh.material);
    part.name = `${mesh.name}_${key}`;
    part.castShadow = part.receiveShadow = false;
    mesh.parent.add(part);
    part.position.copy(mesh.position); part.quaternion.copy(mesh.quaternion); part.scale.copy(mesh.scale);
    part.updateWorldMatrix(true, false);
    cells.push({ mesh: part, centre: g.boundingSphere.center.clone().applyMatrix4(part.matrixWorld), r: g.boundingSphere.radius * part.matrixWorld.getMaxScaleOnAxis() });
  }
  mesh.visible = false;
  return cells;
}
