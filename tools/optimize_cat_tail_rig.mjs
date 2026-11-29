import fs from 'node:fs';
import path from 'node:path';

const input = process.argv[2];
const output = process.argv[3];
if (!input || !output) throw new Error('Usage: node optimize_cat_tail_rig.mjs <input.glb> <output.glb>');

const COMPONENT = {
  5120: { size: 1, get: 'getInt8', set: 'setInt8' },
  5121: { size: 1, get: 'getUint8', set: 'setUint8' },
  5122: { size: 2, get: 'getInt16', set: 'setInt16' },
  5123: { size: 2, get: 'getUint16', set: 'setUint16' },
  5125: { size: 4, get: 'getUint32', set: 'setUint32' },
  5126: { size: 4, get: 'getFloat32', set: 'setFloat32' },
};
const DIMS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

function readGlb(file) {
  const data = fs.readFileSync(file);
  if (data.toString('utf8', 0, 4) !== 'glTF' || data.readUInt32LE(4) !== 2) throw new Error('Expected a glTF 2.0 GLB');
  const total = data.readUInt32LE(8);
  let offset = 12, json, bin;
  while (offset < total) {
    const length = data.readUInt32LE(offset);
    const type = data.readUInt32LE(offset + 4);
    const chunk = data.subarray(offset + 8, offset + 8 + length);
    if (type === 0x4e4f534a) json = JSON.parse(chunk.toString('utf8').replace(/\u0000+$/g, '').trim());
    if (type === 0x004e4942) bin = Buffer.from(chunk);
    offset += 8 + length;
  }
  if (!json || !bin) throw new Error('GLB must contain JSON and BIN chunks');
  return { json, bin };
}

function pad4(n) { return (n + 3) & ~3; }
function writeGlb(file, json, bin) {
  const jsonRaw = Buffer.from(JSON.stringify(json), 'utf8');
  const jsonPadded = Buffer.alloc(pad4(jsonRaw.length), 0x20);
  jsonRaw.copy(jsonPadded);
  const binPadded = Buffer.alloc(pad4(bin.length), 0);
  bin.copy(binPadded);
  json.buffers[0].byteLength = bin.length;

  const jsonFinalRaw = Buffer.from(JSON.stringify(json), 'utf8');
  const jsonFinal = Buffer.alloc(pad4(jsonFinalRaw.length), 0x20);
  jsonFinalRaw.copy(jsonFinal);
  const total = 12 + 8 + jsonFinal.length + 8 + binPadded.length;
  const header = Buffer.alloc(12);
  header.write('glTF', 0, 'ascii');
  header.writeUInt32LE(2, 4);
  header.writeUInt32LE(total, 8);
  const jh = Buffer.alloc(8); jh.writeUInt32LE(jsonFinal.length, 0); jh.writeUInt32LE(0x4e4f534a, 4);
  const bh = Buffer.alloc(8); bh.writeUInt32LE(binPadded.length, 0); bh.writeUInt32LE(0x004e4942, 4);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, Buffer.concat([header, jh, jsonFinal, bh, binPadded]));
}

function accessorIO(json, bin, index) {
  const a = json.accessors[index], bv = json.bufferViews[a.bufferView], c = COMPONENT[a.componentType], n = DIMS[a.type];
  if (!a || !bv || !c || !n) throw new Error(`Unsupported accessor ${index}`);
  const base = (bv.byteOffset ?? 0) + (a.byteOffset ?? 0), stride = bv.byteStride ?? c.size * n;
  const view = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  return {
    accessor: a, count: a.count, n,
    get(i) { const o = base + i * stride, r = []; for (let k = 0; k < n; k++) r.push(view[c.get](o + k * c.size, true)); return r; },
    set(i, values) { const o = base + i * stride; for (let k = 0; k < n; k++) view[c.set](o + k * c.size, values[k], true); },
  };
}

function identity() { return [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]; }
function mul(a, b) {
  const out = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) out[c*4+r] += a[k*4+r] * b[c*4+k];
  return out;
}
function inv(a) {
  const out=new Array(16);
  const a00=a[0],a01=a[1],a02=a[2],a03=a[3],a10=a[4],a11=a[5],a12=a[6],a13=a[7],a20=a[8],a21=a[9],a22=a[10],a23=a[11],a30=a[12],a31=a[13],a32=a[14],a33=a[15];
  const b00=a00*a11-a01*a10,b01=a00*a12-a02*a10,b02=a00*a13-a03*a10,b03=a01*a12-a02*a11,b04=a01*a13-a03*a11,b05=a02*a13-a03*a12,b06=a20*a31-a21*a30,b07=a20*a32-a22*a30,b08=a20*a33-a23*a30,b09=a21*a32-a22*a31,b10=a21*a33-a23*a31,b11=a22*a33-a23*a32;
  let det=b00*b11-b01*b10+b02*b09+b03*b08-b04*b07+b05*b06;
  if (!det) throw new Error('Singular matrix'); det=1/det;
  out[0]=(a11*b11-a12*b10+a13*b09)*det;out[1]=(a02*b10-a01*b11-a03*b09)*det;out[2]=(a31*b05-a32*b04+a33*b03)*det;out[3]=(a22*b04-a21*b05-a23*b03)*det;
  out[4]=(a12*b08-a10*b11-a13*b07)*det;out[5]=(a00*b11-a02*b08+a03*b07)*det;out[6]=(a32*b02-a30*b05-a33*b01)*det;out[7]=(a20*b05-a22*b02+a23*b01)*det;
  out[8]=(a10*b10-a11*b08+a13*b06)*det;out[9]=(a01*b08-a00*b10-a03*b06)*det;out[10]=(a30*b04-a31*b02+a33*b00)*det;out[11]=(a21*b02-a20*b04-a23*b00)*det;
  out[12]=(a11*b07-a10*b09-a12*b06)*det;out[13]=(a00*b09-a01*b07+a02*b06)*det;out[14]=(a31*b01-a30*b03-a32*b00)*det;out[15]=(a20*b03-a21*b01+a22*b00)*det;
  return out;
}
function quatMat([x,y,z,w]) {
  const x2=x+x,y2=y+y,z2=z+z,xx=x*x2,xy=x*y2,xz=x*z2,yy=y*y2,yz=y*z2,zz=z*z2,wx=w*x2,wy=w*y2,wz=w*z2;
  return [1-(yy+zz),xy+wz,xz-wy,0, xy-wz,1-(xx+zz),yz+wx,0, xz+wy,yz-wx,1-(xx+yy),0, 0,0,0,1];
}
function localMatrix(node) {
  if (node.matrix) return node.matrix;
  const t=node.translation??[0,0,0], r=node.rotation??[0,0,0,1], s=node.scale??[1,1,1], m=quatMat(r);
  for(let c=0;c<3;c++) for(let row=0;row<3;row++) m[c*4+row]*=s[c];
  m[12]=t[0];m[13]=t[1];m[14]=t[2];return m;
}
function point(m,p){const [x,y,z]=p;return[m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]];}
function sub(a,b){return[a[0]-b[0],a[1]-b[1],a[2]-b[2]];}
function add(a,b){return[a[0]+b[0],a[1]+b[1],a[2]+b[2]];}
function scale(a,s){return[a[0]*s,a[1]*s,a[2]*s];}
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
function cross(a,b){return[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
function len(a){return Math.sqrt(dot(a,a));}
function norm(a){const l=len(a);return l>1e-12?scale(a,1/l):[0,1,0];}
function lerp(a,b,t){return add(a,scale(sub(b,a),t));}
function basisMatrix(position,tangent){
  const y=norm(tangent);
  let z=[0,0,1]; if(Math.abs(dot(y,z))>.95) z=[0,1,0];
  const x=norm(cross(y,z)); z=norm(cross(x,y));
  return [x[0],x[1],x[2],0, y[0],y[1],y[2],0, z[0],z[1],z[2],0, position[0],position[1],position[2],1];
}
function samplePolyline(points, count) {
  const lengths=[], cum=[0]; let total=0;
  for(let i=0;i<points.length-1;i++){const l=len(sub(points[i+1],points[i]));lengths.push(l);total+=l;cum.push(total);}
  const out=[];
  for(let k=0;k<count;k++){
    const d=total*k/(count-1); let seg=Math.min(lengths.length-1,cum.findIndex((v,i)=>i>0&&v>=d)-1); if(seg<0)seg=lengths.length-1;
    out.push(lerp(points[seg],points[seg+1],lengths[seg]?((d-cum[seg])/lengths[seg]):0));
  }
  return out;
}
function nearestPolylineParam(p, points) {
  let best={dist2:Infinity,s:0}, total=0, segLens=[];
  for(let i=0;i<points.length-1;i++){const l=len(sub(points[i+1],points[i]));segLens.push(l);total+=l;}
  let before=0;
  for(let i=0;i<points.length-1;i++){
    const a=points[i], ab=sub(points[i+1],a), ll=dot(ab,ab), t=ll?Math.max(0,Math.min(1,dot(sub(p,a),ab)/ll)):0, q=add(a,scale(ab,t)), d=sub(p,q), d2=dot(d,d);
    if(d2<best.dist2)best={dist2:d2,s:(before+segLens[i]*t)/total}; before+=segLens[i];
  }
  return best.s;
}
function matrixMaxIdentityError(m){let e=0;for(let i=0;i<16;i++)e=Math.max(e,Math.abs(m[i]-(i%5===0?1:0)));return e;}

const {json,bin:sourceBin}=readGlb(input);
const bin=Buffer.from(sourceBin);
if ((json.skins?.length??0)!==1 || (json.meshes?.length??0)!==1) throw new Error('This optimizer expects the inspected single-skin/single-mesh cat GLB');
const skin=json.skins[0], prim=json.meshes[0].primitives[0];
const originalSkinJoints=[...skin.joints];
const tailSlots=[2,3,4,5];
const expected=tailSlots.map(s=>json.nodes[skin.joints[s]]?.name);
if (expected[0]!=='bone_2' || expected[1]!=='bone_3' || expected[2]!=='tripo::Tail_0' || expected[3]!=='tripo::Tail_1') throw new Error(`Unexpected tail chain: ${expected.join(', ')}`);

const parents=new Array(json.nodes.length).fill(-1);
json.nodes.forEach((n,i)=>(n.children??[]).forEach(c=>parents[c]=i));
const worlds=new Array(json.nodes.length);
function world(i){if(worlds[i])return worlds[i];const l=localMatrix(json.nodes[i]);return worlds[i]=parents[i]<0?l:mul(world(parents[i]),l);}

const pos=accessorIO(json,bin,prim.attributes.POSITION), joints=accessorIO(json,bin,prim.attributes.JOINTS_0), weights=accessorIO(json,bin,prim.attributes.WEIGHTS_0), ibm=accessorIO(json,bin,skin.inverseBindMatrices);
const oldJointCount=skin.joints.length;
const baseNode=skin.joints[2], oldTailNodes=tailSlots.map(s=>skin.joints[s]);
const keyPoints=oldTailNodes.map(n=>{const m=world(n);return[m[12],m[13],m[14]];});

// Estimate the visual tip from vertices strongly controlled by the old terminal joint.
const terminal=[];
for(let i=0;i<pos.count;i++){
  const js=joints.get(i), ws=weights.get(i); let terminalWeight=0, tailWeight=0;
  for(let k=0;k<4;k++){if(js[k]===5)terminalWeight+=ws[k];if(tailSlots.includes(js[k]))tailWeight+=ws[k];}
  if(terminalWeight>.65 && tailWeight>.8) terminal.push(pos.get(i));
}
terminal.sort((a,b)=>a[0]-b[0]);
const sample=terminal.slice(0,Math.max(100,Math.floor(terminal.length*.02)));
if(!sample.length)throw new Error('Could not estimate tail tip');
const tip=sample.reduce((a,p)=>add(a,p),[0,0,0]).map(x=>x/sample.length);
keyPoints.push(tip);

const chainPoints=samplePolyline(keyPoints,8); // Tail_00 through Tail_07.
const chainWorld=[];
for(let i=0;i<chainPoints.length;i++){
  const tangent=i===0?sub(chainPoints[1],chainPoints[0]):i===chainPoints.length-1?sub(chainPoints.at(-1),chainPoints.at(-2)):sub(chainPoints[i+1],chainPoints[i-1]);
  chainWorld.push(basisMatrix(chainPoints[i],tangent));
}

json.nodes[baseNode].name='tripo::Tail_00';
json.nodes[oldTailNodes[1]].name='tripo::Tail_Legacy_01';
json.nodes[oldTailNodes[2]].name='tripo::Tail_Legacy_02';
json.nodes[oldTailNodes[3]].name='tripo::Tail_Legacy_03';
json.nodes[baseNode].extras={...(json.nodes[baseNode].extras??{}),tailRigRole:'deform-chain-root',tailRigVersion:2};
json.nodes[baseNode].children=(json.nodes[baseNode].children??[]).filter(n=>n!==oldTailNodes[1]);

const newNodeIndices=[];
let parentNode=baseNode, parentWorld=world(baseNode);
for(let i=1;i<8;i++){
  const local=mul(inv(parentWorld),chainWorld[i]);
  const nodeIndex=json.nodes.length;
  json.nodes.push({name:`tripo::Tail_${String(i).padStart(2,'0')}`,matrix:local,children:[],extras:{tailRigRole:'deform-chain',tailRigIndex:i,tailRigVersion:2}});
  json.nodes[parentNode].children=json.nodes[parentNode].children??[];
  json.nodes[parentNode].children.push(nodeIndex);
  newNodeIndices.push(nodeIndex);
  parentNode=nodeIndex; parentWorld=chainWorld[i];
}
delete json.nodes[parentNode].children;
const keptOldSlots=[0,1,2,...Array.from({length:oldJointCount-6},(_,i)=>i+6)];
const compactOldSlot=new Map(keptOldSlots.map((slot,i)=>[slot,i]));
const activeOldCount=keptOldSlots.length;
const newSlots=[2,...newNodeIndices.map((_,i)=>activeOldCount+i)];

// Transfer every old tail contribution to the new 8-joint chain, preserving non-tail influences.
const usage=new Array(8).fill(0), weightSums=new Array(8).fill(0); let changed=0, maxWeightError=0;
for(let i=0;i<pos.count;i++){
  const js=joints.get(i), ws=weights.get(i); let tailWeight=0; const others=[];
  for(let k=0;k<4;k++){
    if(tailSlots.includes(js[k])) tailWeight+=ws[k]; else if(ws[k]>0) others.push({j:compactOldSlot.get(js[k]),w:ws[k]});
  }
  if(tailWeight>1e-7){
    const s=nearestPolylineParam(pos.get(i),chainPoints), f=s*7, lo=Math.min(6,Math.floor(f)), hi=lo+1, t=f-lo;
    const merged=[...others,{j:newSlots[lo],w:tailWeight*(1-t)},{j:newSlots[hi],w:tailWeight*t}].filter(x=>x.w>1e-8).sort((a,b)=>b.w-a.w).slice(0,4);
    let sum=merged.reduce((a,x)=>a+x.w,0); if(!sum)sum=1;
    while(merged.length<4)merged.push({j:0,w:0});
    const outJ=merged.map(x=>x.j),outW=merged.map(x=>x.w/sum);
    joints.set(i,outJ);weights.set(i,outW);changed++;
    for(let k=0;k<4;k++){const ci=newSlots.indexOf(outJ[k]);if(ci>=0&&outW[k]>0){usage[ci]++;weightSums[ci]+=outW[k];}}
    maxWeightError=Math.max(maxWeightError,Math.abs(outW.reduce((a,x)=>a+x,0)-1));
  } else {
    joints.set(i,js.map(j=>compactOldSlot.get(j)??0));
  }
}

skin.joints=[...keptOldSlots.map(slot=>originalSkinJoints[slot]),...newNodeIndices];

// Append a replacement inverse-bind-matrix block for all joints.
const ibms=[]; for(const slot of keptOldSlots)ibms.push(ibm.get(slot)); for(let i=1;i<8;i++)ibms.push(inv(chainWorld[i]));
let newBin=bin; const aligned=pad4(newBin.length); if(aligned!==newBin.length)newBin=Buffer.concat([newBin,Buffer.alloc(aligned-newBin.length)]);
const ibmOffset=newBin.length, ibmBytes=Buffer.alloc(ibms.length*64), ibmView=new DataView(ibmBytes.buffer,ibmBytes.byteOffset,ibmBytes.byteLength);
ibms.forEach((m,i)=>m.forEach((v,k)=>ibmView.setFloat32(i*64+k*4,v,true)));
newBin=Buffer.concat([newBin,ibmBytes]);
const ibmBufferView=json.bufferViews.length;json.bufferViews.push({buffer:0,byteOffset:ibmOffset,byteLength:ibmBytes.length});
skin.inverseBindMatrices=json.accessors.length;
json.accessors.push({bufferView:ibmBufferView,byteOffset:0,componentType:5126,count:ibms.length,type:'MAT4'});

// Refresh accessor bounds and attach provenance/validation metadata.
const jointMin=[Infinity,Infinity,Infinity,Infinity],jointMax=[-Infinity,-Infinity,-Infinity,-Infinity],weightMin=[Infinity,Infinity,Infinity,Infinity],weightMax=[-Infinity,-Infinity,-Infinity,-Infinity];
for(let i=0;i<pos.count;i++){const js=joints.get(i),ws=weights.get(i);for(let k=0;k<4;k++){jointMin[k]=Math.min(jointMin[k],js[k]);jointMax[k]=Math.max(jointMax[k],js[k]);weightMin[k]=Math.min(weightMin[k],ws[k]);weightMax[k]=Math.max(weightMax[k],ws[k]);}}
json.accessors[prim.attributes.JOINTS_0].max=jointMax;
json.accessors[prim.attributes.JOINTS_0].min=jointMin;
json.accessors[prim.attributes.WEIGHTS_0].max=weightMax;
json.accessors[prim.attributes.WEIGHTS_0].min=weightMin;
json.asset.extras={...(json.asset.extras??{}),tailRigOptimization:{version:2,source:path.basename(input),oldTailJointCount:4,newTailJointCount:8,method:'eight-joint arc-length chain with four-influence smooth weight redistribution'}};
skin.extras={...(skin.extras??{}),tailRigVersion:2,activeTailSlots:newSlots,removedLegacyTailSlots:[3,4,5]};

let maxBindError=0;
for(let i=1;i<8;i++)maxBindError=Math.max(maxBindError,matrixMaxIdentityError(mul(chainWorld[i],ibms[activeOldCount+i-1])));
json.buffers[0].byteLength=newBin.length;
writeGlb(output,json,newBin);

const report={
  input,output,inputBytes:fs.statSync(input).size,outputBytes:fs.statSync(output).size,vertices:pos.count,
  oldJointCount,newJointCount:skin.joints.length,oldTailJointCount:4,newTailJointCount:8,
  oldTailNodes:expected,newTailNodes:['tripo::Tail_00',...newNodeIndices.map((_,i)=>`tripo::Tail_${String(i+1).padStart(2,'0')}`)],
  chainPoints,estimatedTip:tip,changedVertices:changed,tailJointVertexUsage:usage,tailJointWeightSums:weightSums,
  maxWeightSumError:maxWeightError,maxNewBindIdentityError:maxBindError,
  geometryChanged:false,materialChanged:false,textureChanged:false,animationCount:json.animations?.length??0,
};
fs.writeFileSync(output.replace(/\.glb$/i,'-report.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify(report,null,2));
