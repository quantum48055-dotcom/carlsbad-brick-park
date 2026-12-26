// Zone lazy-load (P5, loop 39): splits the instanced park into web/assets/park.glb (ground, water, buildings, rides,
// people: what the first picture needs) and one file per zone (its bricks and props) plus planting.glb (scatterset_*) and
// rides.glb (the moving parts of the rides, web/fair.js).
// Each part is pruned and meshopt-packed on its own. The viewer loads the parts after its first frame (config.assets.zones).
// Usage: node scripts/split_zones.mjs in.glb web/assets
import { mkdirSync, statSync, rmSync } from 'node:fs';
import path from 'node:path';
import { Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { cloneDocument, meshopt, prune } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';

const partOf = (name) => {
  const z = /^(?:bricks|bricksfar|props|platestuds)_(z\d\d)/.exec(name);
  if (z) return z[1];
  return /^ridepart_/.test(name) ? 'rides' : (/^(scatterset_|massdetail|ridedetail)/.test(name) ? 'planting' : 'park');
};

// Remove a node with its children and their instance lists (prune leaves an unused instancing extension's data behind).
function drop(node) {
  node.listChildren().forEach(drop);
  const batch = node.getExtension('EXT_mesh_gpu_instancing');
  if (batch) { batch.listAttributes().forEach((a) => a.dispose()); batch.dispose(); }
  node.dispose();
}

async function main([input, outDir]) {
  await MeshoptEncoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
  const doc = (await io.read(input)).setLogger(new Logger(Logger.Verbosity.WARN));
  const parts = new Set(doc.getRoot().listScenes()[0].listChildren().map((n) => partOf(n.getName())));
  rmSync(path.join(outDir, 'zones'), { recursive: true, force: true });
  mkdirSync(path.join(outDir, 'zones'), { recursive: true });
  const sizes = {};
  for (const part of [...parts].sort()) {
    const copy = cloneDocument(doc).setLogger(doc.getLogger());
    for (const node of copy.getRoot().listScenes()[0].listChildren()) {
      if (partOf(node.getName()) !== part) drop(node);
    }
    // same settings as before the split: 16-bit positions and colours, 8-bit normals, no lossy filters
    await copy.transform(prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 8, quantizeColor: 16, quantizeTexcoord: 12 }));
    const file = part === 'park' ? path.join(outDir, 'park.glb') : path.join(outDir, 'zones', `${part}.glb`);
    await io.write(file, copy);
    sizes[part] = statSync(file).size;
  }
  console.log('[split_zones]', Object.entries(sizes).map(([k, v]) => `${k} ${(v / 1e6).toFixed(2)}`).join(', '), 'MB');
}

main(process.argv.slice(2)).catch((e) => { console.error(e); process.exit(1); });
