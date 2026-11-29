import bpy,numpy as np
from mathutils import Vector,Quaternion
m=bpy.data.objects['Target_Cat_Mesh'];r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];s=bpy.context.scene
n=len(m.data.vertices);xyz=np.empty(n*3,np.float32);m.data.vertices.foreach_get('co',xyz);mat=np.array(m.matrix_world);rest=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
masks={prefix:np.where((rest[:,0]>.19 if 'F' in prefix else rest[:,0]<-.14)&(rest[:,1]>.012 if prefix[3]=='L' else rest[:,1]<-.008)&(rest[:,2]<.10))[0] for prefix in ('RigLFLeg','RigRFLeg','RigLBLeg','RigRBLeg')}
def surface(ids):
 deps=bpy.context.evaluated_depsgraph_get();ob=m.evaluated_get(deps);ev=ob.to_mesh();ev.vertices.foreach_get('co',xyz);ob.to_mesh_clear();p=xyz.reshape(-1,3)[ids];return float(np.percentile(p@mat[2,:3]+mat[2,3],1))
for f in (1,16,35,60):
 s.frame_set(f)
 for prefix,ids in masks.items():
  base=surface(ids);out=[]
  for bname in (prefix+'2',prefix+'3'):
   bone=r.pose.bones[bname];q=bone.rotation_quaternion.copy();vals=[]
   for axis in (Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))):
    bone.rotation_quaternion=q@Quaternion(axis,.05);bpy.context.view_layer.update();vals.append(round((surface(ids)-base)/.05,3));bone.rotation_quaternion=q
   out.append((bname,vals))
  print('JAC',f,prefix,round(base,4),out,flush=True)
