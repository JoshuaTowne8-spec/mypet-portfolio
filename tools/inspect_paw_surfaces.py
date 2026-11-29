import bpy,numpy as np
m=bpy.data.objects['Target_Cat_Mesh'];r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];s=bpy.context.scene
n=len(m.data.vertices);xyz=np.empty(n*3,dtype=np.float32);m.data.vertices.foreach_get('co',xyz)
mat=np.array(m.matrix_world);rest=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
masks={}
for part,xmask in [('front',rest[:,0]>.19),('back',rest[:,0]<-.14)]:
 for side,ymask in [('L',rest[:,1]>.012),('R',rest[:,1]<-.008)]:
  masks[part+side]=np.where(xmask&ymask&(rest[:,2]<.10))[0]
print('INDEX_COUNTS',{k:len(v) for k,v in masks.items()},flush=True)
for f in (1,16,35,60):
 s.frame_set(f)
 ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
 ev.vertices.foreach_get('co',xyz)
 p=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
 print('FRAME',f,{k:[round(float(np.min(p[v,2])),4),round(float(np.percentile(p[v,2],1)),4),round(float(np.percentile(p[v,2],5)),4)] for k,v in masks.items()},flush=True)
 print('JOINTS',f,{k:round((r.matrix_world@r.pose.bones[k].head).z,4) for k in ('RigLFLegDigit11','RigRFLegDigit11','RigLBLegDigit11','RigRBLegDigit11')},flush=True)
