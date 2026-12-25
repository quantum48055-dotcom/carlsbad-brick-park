// Brick instancing (P2): the Blender build exports one stand-in node inst__<root>__<mesh> per brick shape and zone
// (bricks_zNN) or plant species (scatterset_*), and lists every copy in out/park_raw_instances.json: {root: {mesh:
// {trs: [[x, y, z, qy, qw], ...] in glTF axes, rgb: [[r, g, b], ...] linear}}}. This step turns each stand-in into one
// EXT_mesh_gpu_instancing node with TRANSLATION, ROTATION, SCALE and a per-instance _COLOR_0, which three.js GLTFLoader
// reads as an InstancedMesh with instanceColor. Usage: node scripts/instance_bricks.mjs in.glb out.glb [report.json]
import { readFileSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshGPUInstancing } from '@gltf-transform/extensions';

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
  const table = JSON.parse(readFileSync(inPath.replace(/\.glb$/, '_instances.json'), 'utf8'));
  const ext = doc.createExtension(EXTMeshGPUInstancing);
  const buffer = doc.getRoot().listBuffers()[0];
  const report = { holders: [], instances: 0 };
  for (const node of doc.getRoot().listNodes()) {
    const m = /^inst__(.+)__(.+)$/.exec(node.getName());
    if (!m) continue;
    const { trs, rgb } = table[m[1]][m[2]];
    const batch = ext.createInstancedMesh()
      .setAttribute('TRANSLATION', accessor(doc, buffer, 'VEC3', trs.map((t) => t.slice(0, 3))))
      .setAttribute('ROTATION', accessor(doc, buffer, 'VEC4', trs.map((t) => [0, t[3], 0, t[4]])))
      .setAttribute('SCALE', accessor(doc, buffer, 'VEC3', trs.map(() => [1, 1, 1])))
      .setAttribute('_COLOR_0', accessor(doc, buffer, 'VEC3', rgb));
    node.setName(`${m[1]}_${m[2]}`).setTranslation([0, 0, 0]).setRotation([0, 0, 0, 1]).setScale([1, 1, 1])
      .setExtension('EXT_mesh_gpu_instancing', batch);
    whiteBase(node.getMesh());
    report.holders.push({ zone: m[1].replace('bricks_', ''), shape: m[2], count: trs.length });
    report.instances += trs.length;
  }
  const want = Object.values(table).reduce((n, g) => n + Object.values(g).reduce((k, v) => k + v.trs.length, 0), 0);
  if (want !== report.instances) throw new Error(`instances: ${report.instances} placed, ${want} listed`);
  await io.write(outPath, doc);
  if (reportPath) writeFileSync(reportPath, JSON.stringify(report, null, 2));
  console.log(`[instance_bricks] ${report.holders.length} instanced nodes, ${report.instances} instances`);
}

main(process.argv.slice(2)).catch((e) => { console.error(e); process.exit(1); });
