import bpy,numpy as np
m=bpy.data.objects['Target_Cat_Mesh'];s=bpy.context.scene;s.frame_set(16)
n=len(m.data.vertices);a=np.empty(n*3,np.float32);m.data.vertices.foreach_get('co',a);mat=np.array(m.matrix_world);rest=a.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
idx=np.where((rest[:,0]>.19)&(rest[:,1]>.012)&(rest[:,2]<.10))[0]
ob=m.evaluated_get(bpy.context.evaluated_depsgraph_get());ev=ob.to_mesh();ev.vertices.foreach_get('co',a);ob.to_mesh_clear();pos=a.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
ids=idx[np.argsort(pos[idx,2])[:20]]
for i in ids[::4]:
 v=m.data.vertices[int(i)]
 print('V',i,'REST',np.round(rest[i],3),'POSE',np.round(pos[i],3),'W',[(m.vertex_groups[g.group].name,round(g.weight,3)) for g in v.groups if g.weight>.005],flush=True)
