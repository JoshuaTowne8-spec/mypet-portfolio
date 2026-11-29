import fs from 'node:fs';

const file = process.argv[2];
if (!file) throw new Error('Usage: node analyze_tail.mjs <model.glb>');

function readGlb(path) {
  const data = fs.readFileSync(path);
  const length = data.readUInt32LE(8);
  let offset = 12, json, bin;
  while (offset < length) {
    const len = data.readUInt32LE(offset);
    const type = data.readUInt32LE(offset + 4);
    const chunk = data.subarray(offset + 8, offset + 8 + len);
    if (type === 0x4e4f534a) json = JSON.parse(chunk.toString('utf8').replace(/\u0000+$/g, '').trim());
    if (type === 0x004e4942) bin = chunk;
    offset += 8 + len;
  }
  return { json, bin };
}

function matIdentity() { return [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]; }
function matMul(a,b) {
  const out = new Array(16).fill(0);
  for (let c=0;c<4;c++) for (let r=0;r<4;r++) for (let k=0;k<4;k++) out[c*4+r] += a[k*4+r]*b[c*4+k];
  return out;
}
function quatMat([x,y,z,w]) {
  const x2=x+x,y2=y+y,z2=z+z,xx=x*x2,xy=x*y2,xz=x*z2,yy=y*y2,yz=y*z2,zz=z*z2,wx=w*x2,wy=w*y2,wz=w*z2;
  return [1-(yy+zz),xy+wz,xz-wy,0, xy-wz,1-(xx+zz),yz+wx,0, xz+wy,yz-wx,1-(xx+yy),0, 0,0,0,1];
}
function trs(node) {
  if (node.matrix) return node.matrix;
  const t=node.translation??[0,0,0], r=node.rotation??[0,0,0,1], s=node.scale??[1,1,1];
  const m=quatMat(r);
  for(let c=0;c<3;c++) for(let row=0;row<3;row++) m[c*4+row]*=s[c];
  m[12]=t[0];m[13]=t[1];m[14]=t[2];
  return m;
}
function transformPoint(m,p) {
  const x=p[0],y=p[1],z=p[2];
  return [m[0]*x+m[4]*y+m[8]*z+m[12], m[1]*x+m[5]*y+m[9]*z+m[13], m[2]*x+m[6]*y+m[10]*z+m[14]];
}
function matInv(a) {
  const out=new Array(16);
  const a00=a[0],a01=a[1],a02=a[2],a03=a[3],a10=a[4],a11=a[5],a12=a[6],a13=a[7],a20=a[8],a21=a[9],a22=a[10],a23=a[11],a30=a[12],a31=a[13],a32=a[14],a33=a[15];
  const b00=a00*a11-a01*a10,b01=a00*a12-a02*a10,b02=a00*a13-a03*a10,b03=a01*a12-a02*a11,b04=a01*a13-a03*a11,b05=a02*a13-a03*a12,b06=a20*a31-a21*a30,b07=a20*a32-a22*a30,b08=a20*a33-a23*a30,b09=a21*a32-a22*a31,b10=a21*a33-a23*a31,b11=a22*a33-a23*a32;
  let det=b00*b11-b01*b10+b02*b09+b03*b08-b04*b07+b05*b06;
  if(!det) throw new Error('Singular matrix'); det=1/det;
  out[0]=(a11*b11-a12*b10+a13*b09)*det;out[1]=(a02*b10-a01*b11-a03*b09)*det;out[2]=(a31*b05-a32*b04+a33*b03)*det;out[3]=(a22*b04-a21*b05-a23*b03)*det;
  out[4]=(a12*b08-a10*b11-a13*b07)*det;out[5]=(a00*b11-a02*b08+a03*b07)*det;out[6]=(a32*b02-a30*b05-a33*b01)*det;out[7]=(a20*b05-a22*b02+a23*b01)*det;
  out[8]=(a10*b10-a11*b08+a13*b06)*det;out[9]=(a01*b08-a00*b10-a03*b06)*det;out[10]=(a30*b04-a31*b02+a33*b00)*det;out[11]=(a21*b02-a20*b04-a23*b00)*det;
  out[12]=(a11*b07-a10*b09-a12*b06)*det;out[13]=(a00*b09-a01*b07+a02*b06)*det;out[14]=(a31*b01-a30*b03-a32*b00)*det;out[15]=(a20*b03-a21*b01+a22*b00)*det;
  return out;
}

const components = {5120:{size:1,get:'getInt8'},5121:{size:1,get:'getUint8'},5122:{size:2,get:'getInt16'},5123:{size:2,get:'getUint16'},5125:{size:4,get:'getUint32'},5126:{size:4,get:'getFloat32'}};
const dims = {SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
function accessorReader(json, bin, index) {
  const a=json.accessors[index], bv=json.bufferViews[a.bufferView], c=components[a.componentType], n=dims[a.type];
  const base=(bv.byteOffset??0)+(a.byteOffset??0), stride=bv.byteStride??c.size*n;
  const view=new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  return {
    count:a.count, n, componentType:a.componentType,
    get(i){const o=base+i*stride, out=[]; for(let k=0;k<n;k++) out.push(view[c.get](o+k*c.size,true)); return out;}
  };
}

const {json,bin}=readGlb(file);
const parents=new Array(json.nodes.length).fill(-1);
json.nodes.forEach((n,i)=>(n.children??[]).forEach(c=>parents[c]=i));
const world=new Array(json.nodes.length);
function getWorld(i){if(world[i])return world[i]; const local=trs(json.nodes[i]); return world[i]=parents[i]<0?local:matMul(getWorld(parents[i]),local);}

const skin=json.skins[0], prim=json.meshes[0].primitives[0];
const pos=accessorReader(json,bin,prim.attributes.POSITION);
const joints=accessorReader(json,bin,prim.attributes.JOINTS_0);
const weights=accessorReader(json,bin,prim.attributes.WEIGHTS_0);
const meshNode=json.nodes.findIndex(n=>n.mesh===0);
const meshWorld=getWorld(meshNode);
const tailSlots=[2,3,4,5];
const ibm=accessorReader(json,bin,skin.inverseBindMatrices);
const stats=new Map(tailSlots.map(s=>[s,{slot:s,name:json.nodes[skin.joints[s]].name,count:0,weightSum:0,min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity],weighted:[0,0,0],maxWeight:0}]));
let influenced=0;
for(let i=0;i<pos.count;i++){
  const p=transformPoint(meshWorld,pos.get(i));
  const js=joints.get(i), ws=weights.get(i);
  let any=false;
  for(let k=0;k<4;k++){
    const st=stats.get(js[k]); if(!st||ws[k]<=0)continue;
    any=true;st.count++;st.weightSum+=ws[k];st.maxWeight=Math.max(st.maxWeight,ws[k]);
    for(let q=0;q<3;q++){st.min[q]=Math.min(st.min[q],p[q]);st.max[q]=Math.max(st.max[q],p[q]);st.weighted[q]+=p[q]*ws[k];}
  }
  if(any) influenced++;
}
for(const st of stats.values()) st.centroid=st.weightSum?st.weighted.map(x=>x/st.weightSum):null;

const chain=tailSlots.map(slot=>{const node=skin.joints[slot],m=getWorld(node),bind=matInv(ibm.get(slot));return {slot,node,name:json.nodes[node].name,parent:parents[node],position:[m[12],m[13],m[14]],bindPosition:[bind[12],bind[13],bind[14]],localMatrix:trs(json.nodes[node])};});
console.log(JSON.stringify({file,meshNode,meshNodeName:json.nodes[meshNode].name,vertexCount:pos.count,tailInfluencedVertices:influenced,chain,stats:[...stats.values()]},null,2));
