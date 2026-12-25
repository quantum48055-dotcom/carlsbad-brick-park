// Brick instancing (P2): the Blender build exports every brick and stud as a node under a per-zone empty
// (bricks_zNN) that shares one mesh per brick shape, with its colour in extras.brick_rgb (linear RGB).
// This step folds each (zone, shape) group into one EXT_mesh_gpu_instancing node with TRANSLATION,
// ROTATION, SCALE and a per-instance _COLOR_0, which three.js GLTFLoader turns into an InstancedMesh
// with instanceColor. Usage: node scripts/instance_bricks.mjs in.glb out.glb [report.json]
import { writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshGPUInstancing } from '@gltf-transform/extensions';

function groupByMesh(parent) {
  const groups = new Map();
  for (const child of parent.listChildren()) {
    const mesh = child.getMesh();
    if (!mesh || child.listChildren().length || !Array.isArray(child.getExtras().brick_rgb)) continue;
    if (!groups.has(mesh)) groups.set(mesh, []);
    groups.get(mesh).push(child);
  }
  return groups;
}

function accessor(doc, buffer, type, rows) {
  return doc.createAccessor().setType(type).setArray(new Float32Array(rows.flat())).setBuffer(buffer);
}

function whiteBase(mesh) {
  // instance colour multiplies the material colour, so the shared brick material stays white
  for (const prim of mesh.listPrimitives()) {
    const mat = prim.getMaterial();
    if (mat) mat.setBaseColorFactor([1, 1, 1, mat.getAlpha()]).setBaseColorTexture(null);   // alpha: see-through bricks
  }
}

async function main([inPath, outPath, reportPath]) {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
  const doc = await io.read(inPath);
  const ext = doc.createExtension(EXTMeshGPUInstancing);
  const buffer = doc.getRoot().listBuffers()[0];
  const report = { holders: [], instances: 0 };
  const parents = doc.getRoot().listNodes().filter((n) => /^bricks_z\d\d$/.test(n.getName()));
  for (const parent of parents) {
    for (const [mesh, nodes] of groupByMesh(parent)) {
      const batch = ext.createInstancedMesh()
        .setAttribute('TRANSLATION', accessor(doc, buffer, 'VEC3', nodes.map((n) => n.getTranslation())))
        .setAttribute('ROTATION', accessor(doc, buffer, 'VEC4', nodes.map((n) => n.getRotation())))
        .setAttribute('SCALE', accessor(doc, buffer, 'VEC3', nodes.map((n) => n.getScale())))
        .setAttribute('_COLOR_0', accessor(doc, buffer, 'VEC3', nodes.map((n) => n.getExtras().brick_rgb)));
      const holder = doc.createNode(`${parent.getName()}_${mesh.getName()}`).setMesh(mesh)
        .setExtension('EXT_mesh_gpu_instancing', batch);
      parent.addChild(holder);
      whiteBase(mesh);
      for (const n of nodes) n.dispose();
      report.holders.push({ zone: parent.getName().slice(7), shape: mesh.getName(), count: nodes.length });
      report.instances += nodes.length;
    }
  }
  await io.write(outPath, doc);
  if (reportPath) writeFileSync(reportPath, JSON.stringify(report, null, 2));
  console.log(`[instance_bricks] ${report.holders.length} instanced nodes, ${report.instances} instances`);
}

main(process.argv.slice(2)).catch((e) => { console.error(e); process.exit(1); });
