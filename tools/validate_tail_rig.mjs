import fs from 'node:fs';
import crypto from 'node:crypto';

const originalPath=process.argv[2], optimizedPath=process.argv[3];
if(!originalPath||!optimizedPath)throw new Error('Usage: node validate_tail_rig.mjs <original.glb> <optimized.glb>');

function load(file){const data=fs.readFileSync(file);if(data.toString('ascii',0,4)!=='glTF')throw new Error(`${file}: bad magic`);if(data.readUInt32LE(8)!==data.length)throw new Error(`${file}: declared length mismatch`);let o=12,json,bin;while(o<data.length){const l=data.readUInt32LE(o),t=data.readUInt32LE(o+4),c=data.subarray(o+8,o+8+l);if(t===0x4e4f534a)json=JSON.parse(c.toString('utf8').trim());if(t===0x004e4942)bin=c;o+=8+l;}return{data,json,bin};}
const C={5121:[1,'getUint8'],5123:[2,'getUint16'],5125:[4,'getUint32'],5126:[4,'getFloat32']},D={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
function reader(g,i){const a=g.json.accessors[i],b=g.json.bufferViews[a.bufferView],[sz,get]=C[a.componentType],n=D[a.type],base=(b.byteOffset??0)+(a.byteOffset??0),stride=b.byteStride??sz*n,v=new DataView(g.bin.buffer,g.bin.byteOffset,g.bin.byteLength);return{a,b,count:a.count,get(i){const r=[];for(let k=0;k<n;k++)r.push(v[get](base+i*stride+k*sz,true));return r;},raw(){const end=base+(a.count-1)*stride+sz*n;return g.bin.subarray(base,end);}};}
function hash(b){return crypto.createHash('sha256').update(b).digest('hex');}
function reachable(json){const roots=json.scenes[json.scene??0].nodes??[],seen=new Set(),stack=[...roots];while(stack.length){const n=stack.pop();if(seen.has(n))continue;seen.add(n);for(const c of json.nodes[n].children??[])stack.push(c);}return seen;}

const a=load(originalPath),b=load(optimizedPath),primA=a.json.meshes[0].primitives[0],primB=b.json.meshes[0].primitives[0],skin=b.json.skins[0];
for(const [i,bv] of b.json.bufferViews.entries()){const end=(bv.byteOffset??0)+bv.byteLength;if(end>b.bin.length)throw new Error(`bufferView ${i} exceeds BIN`);}
for(const [i,ac] of b.json.accessors.entries()){const bv=b.json.bufferViews[ac.bufferView],[sz]=C[ac.componentType],n=D[ac.type],stride=bv.byteStride??sz*n,end=(ac.byteOffset??0)+(ac.count-1)*stride+sz*n;if(end>bv.byteLength)throw new Error(`accessor ${i} exceeds bufferView`);}
const positionHashOriginal=hash(reader(a,primA.attributes.POSITION).raw()),positionHashOptimized=hash(reader(b,primB.attributes.POSITION).raw());
const indexHashOriginal=hash(reader(a,primA.indices).raw()),indexHashOptimized=hash(reader(b,primB.indices).raw());
if(positionHashOriginal!==positionHashOptimized)throw new Error('Position data changed');
if(indexHashOriginal!==indexHashOptimized)throw new Error('Index data changed');
const jr=reader(b,primB.attributes.JOINTS_0),wr=reader(b,primB.attributes.WEIGHTS_0),usage=new Array(skin.joints.length).fill(0);let maxWeightError=0,maxJoint=-1;
for(let i=0;i<jr.count;i++){const js=jr.get(i),ws=wr.get(i);maxWeightError=Math.max(maxWeightError,Math.abs(ws.reduce((x,y)=>x+y,0)-1));for(let k=0;k<4;k++){if(js[k]>=skin.joints.length)throw new Error(`vertex ${i}: joint ${js[k]} out of range`);maxJoint=Math.max(maxJoint,js[k]);if(ws[k]>0)usage[js[k]]++;}}
const activeTailSlots=skin.extras?.activeTailSlots??[];
for(const s of activeTailSlots)if(!usage[s])throw new Error(`tail slot ${s} has no weighted vertices`);
const seen=reachable(b.json);for(const j of skin.joints)if(!seen.has(j))throw new Error(`joint node ${j} is not reachable from scene root`);
const tailNames=activeTailSlots.map(s=>b.json.nodes[skin.joints[s]].name);
const report={valid:true,originalPath,optimizedPath,optimizedBytes:b.data.length,meshCount:b.json.meshes.length,skinCount:b.json.skins.length,jointCount:skin.joints.length,activeTailSlots,tailNames,tailUsage:activeTailSlots.map(s=>usage[s]),maxJointIndex:maxJoint,maxWeightSumError:maxWeightError,positionHash:positionHashOptimized,indexHash:indexHashOptimized,geometryUnchanged:true,topologyUnchanged:true,allSkinJointsReachable:true};
console.log(JSON.stringify(report,null,2));
