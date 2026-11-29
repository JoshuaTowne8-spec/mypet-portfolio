import bpy
import numpy as np
m=bpy.data.objects['Target_Cat_Mesh']
bpy.context.scene.frame_set(35)
ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
a=np.empty(len(ev.vertices)*3,dtype=np.float32);ev.vertices.foreach_get('co',a);a=a.reshape(-1,3)
print('MODIFIERS',[(x.name,x.type) for x in m.modifiers])
edges=np.empty(len(m.data.edges)*2,dtype=np.int32);m.data.edges.foreach_get('vertices',edges);edges=edges.reshape(-1,2)
rest=np.empty(len(m.data.vertices)*3,dtype=np.float32);m.data.vertices.foreach_get('co',rest);rest=rest.reshape(-1,3)
ratios=np.linalg.norm(a[edges[:,0]]-a[edges[:,1]],axis=1)/np.maximum(np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1),1e-6)
for ei in np.argsort(ratios)[-10:]:
 print('EDGE',ratios[ei])
 for vi in edges[ei]:
  v=m.data.vertices[int(vi)];print('VERT',vi,tuple(m.matrix_world@v.co),[(m.vertex_groups[g.group].name,round(g.weight,3)) for g in v.groups if g.weight>.01])
mat=np.array(m.matrix_world); a=a@mat[:3,:3].T+mat[:3,3]
ids=np.where((a[:,0]>.36)&(a[:,0]<.50)&(a[:,2]>.12)&(a[:,2]<.24))[0]
for i in ids[::max(1,len(ids)//25)]:
 v=m.data.vertices[int(i)]
 print('POINT',i,'REST',tuple(round(x,3) for x in m.matrix_world@v.co),'POSE',a[i].round(3).tolist(),'WEIGHTS',[(m.vertex_groups[g.group].name,round(g.weight,3)) for g in v.groups if g.weight>.01])
