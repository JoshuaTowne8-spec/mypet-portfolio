import fs from 'node:fs';

const file = process.argv[2];
if (!file) throw new Error('Usage: node inspect_glb.mjs <model.glb>');
const data = fs.readFileSync(file);
if (data.toString('utf8', 0, 4) !== 'glTF') throw new Error('Not a GLB file');
const version = data.readUInt32LE(4);
const length = data.readUInt32LE(8);
let offset = 12;
let json;
const chunks = [];
while (offset < length) {
  const chunkLength = data.readUInt32LE(offset);
  const chunkType = data.readUInt32LE(offset + 4);
  const chunkData = data.subarray(offset + 8, offset + 8 + chunkLength);
  chunks.push({ chunkLength, chunkType });
  if (chunkType === 0x4e4f534a) json = JSON.parse(chunkData.toString('utf8').replace(/\u0000+$/g, '').trim());
  offset += 8 + chunkLength;
}
if (!json) throw new Error('Missing JSON chunk');

const parent = new Array(json.nodes?.length ?? 0).fill(-1);
for (let i = 0; i < parent.length; i++) {
  for (const child of json.nodes[i].children ?? []) parent[child] = i;
}

const skins = (json.skins ?? []).map((skin, i) => ({
  index: i,
  name: skin.name,
  skeleton: skin.skeleton,
  skeletonName: json.nodes?.[skin.skeleton]?.name,
  jointCount: skin.joints?.length,
  joints: (skin.joints ?? []).map((j, slot) => ({
    slot,
    node: j,
    name: json.nodes[j]?.name,
    parent: parent[j],
    parentName: parent[j] >= 0 ? json.nodes[parent[j]]?.name : null,
    translation: json.nodes[j]?.translation,
    rotation: json.nodes[j]?.rotation,
    scale: json.nodes[j]?.scale,
    children: (json.nodes[j]?.children ?? []).map(c => ({ node: c, name: json.nodes[c]?.name })),
    matrix: json.nodes[j]?.matrix,
  })),
}));

const report = {
  file,
  byteLength: data.length,
  version,
  declaredLength: length,
  chunks,
  asset: json.asset,
  sceneCount: json.scenes?.length ?? 0,
  nodeCount: json.nodes?.length ?? 0,
  meshCount: json.meshes?.length ?? 0,
  materialCount: json.materials?.length ?? 0,
  imageCount: json.images?.length ?? 0,
  textureCount: json.textures?.length ?? 0,
  animationCount: json.animations?.length ?? 0,
  skins,
  skinnedNodes: (json.nodes ?? []).map((n, i) => n.skin !== undefined ? ({node:i,name:n.name,mesh:n.mesh,skin:n.skin}) : null).filter(Boolean),
  meshes: (json.meshes ?? []).map((m, i) => ({
    index: i,
    name: m.name,
    primitiveCount: m.primitives?.length ?? 0,
    primitives: (m.primitives ?? []).map((p, j) => ({index:j, attributes:p.attributes, indices:p.indices, material:p.material, mode:p.mode})),
  })),
  accessors: (json.accessors ?? []).map((a, i) => ({index:i, ...a})),
  bufferViews: (json.bufferViews ?? []).map((b, i) => ({index:i, ...b})),
};

process.stdout.write(JSON.stringify(report, null, 2));
