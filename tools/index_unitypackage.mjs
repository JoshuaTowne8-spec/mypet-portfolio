import fs from 'node:fs';
import zlib from 'node:zlib';

const file=process.argv[2];
if(!file)throw new Error('Usage: node index_unitypackage.mjs <package.unitypackage>');

function text(buf,start,end){return buf.subarray(start,end).toString('utf8').replace(/\0.*$/s,'').trim();}
function octal(buf,start,end){const s=text(buf,start,end).replace(/[^0-7].*$/,'');return s?parseInt(s,8):0;}

const stream=fs.createReadStream(file).pipe(zlib.createGunzip());
let buffer=Buffer.alloc(0),phase='header',entry=null,remaining=0,padding=0,capture=[];
const entries=new Map();

function finishEntry(){
  const guid=entry.name.split('/')[0];
  const rec=entries.get(guid)??{guid};
  if(entry.name.endsWith('/pathname'))rec.pathname=Buffer.concat(capture).toString('utf8').replace(/\0+$/,'').replace(/\r?\n00$/,'').trim();
  if(entry.name.endsWith('/asset'))rec.assetBytes=entry.size;
  if(entry.name.endsWith('/asset.meta'))rec.metaBytes=entry.size;
  entries.set(guid,rec);capture=[];
}

for await(const chunk of stream){
  buffer=buffer.length?Buffer.concat([buffer,chunk]):chunk;
  while(true){
    if(phase==='header'){
      if(buffer.length<512)break;
      const h=buffer.subarray(0,512);buffer=buffer.subarray(512);
      if(h.every(x=>x===0)){phase='done';break;}
      const name=text(h,0,100),size=octal(h,124,136);
      entry={name,size};remaining=size;padding=(512-(size%512))%512;capture=[];phase='data';
    }else if(phase==='data'){
      if(!remaining){finishEntry();phase='padding';continue;}
      if(!buffer.length)break;
      const n=Math.min(remaining,buffer.length),part=buffer.subarray(0,n);buffer=buffer.subarray(n);remaining-=n;
      if(entry.name.endsWith('/pathname'))capture.push(Buffer.from(part));
    }else if(phase==='padding'){
      if(buffer.length<padding)break;
      buffer=buffer.subarray(padding);padding=0;phase='header';
    }else break;
  }
  if(phase==='done')break;
}

const list=[...entries.values()].filter(x=>x.pathname).sort((a,b)=>a.pathname.localeCompare(b.pathname));
const rootMotion=list.filter(x=>/^Assets\/Animalia\/Cat\/Animations\/[^/]+\.FBX$/i.test(x.pathname));
const inPlace=list.filter(x=>/^Assets\/Animalia\/Cat\/Animations\/InPlace\/[^/]+\.FBX$/i.test(x.pathname));
const meshes=list.filter(x=>/^Assets\/Animalia\/Cat\/Meshes\/[^/]+\.FBX$/i.test(x.pathname));
const controllers=list.filter(x=>/\.controller$/i.test(x.pathname));
const focus=/^(Loco_(Walk|WalkSlow|Trot|Run|Sprint|Sneak)(_[LR])?|Stand_0[0-3](_LookAround)?|Sitting_0[0-2]|Lying_0[0-2]|Sleeping_V[12]_01|Trans_(Stand_To_Sitting|Sitting_To_Stand|Turn[LR]90(_OnSpot)?|WalkStart|WalkEnd)|Action_Scratching|Drinking_01|Eating_0[12])(-IP)?\.FBX$/i;
const priority=[...rootMotion,...inPlace].filter(x=>focus.test(x.pathname.split('/').at(-1)));
console.log(JSON.stringify({file,totalAssets:list.length,rootMotionFbxCount:rootMotion.length,inPlaceFbxCount:inPlace.length,rootMotionFolder:'Assets/Animalia/Cat/Animations',inPlaceFolder:'Assets/Animalia/Cat/Animations/InPlace',sourceMeshes:meshes.map(x=>x.pathname),controllers:controllers.map(x=>x.pathname),priorityAnimations:priority.map(x=>x.pathname)},null,2));
