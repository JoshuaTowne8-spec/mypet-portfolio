import bpy,numpy as np,sys,json
from pathlib import Path
s=bpy.context.scene;m=bpy.data.objects['Target_Cat_Mesh'];r=bpy.data.objects['Animalia_Fitted_Cat_Rig']
frame=int(sys.argv[sys.argv.index('--')+1]);s.frame_set(frame)
n=len(m.data.vertices);raw=np.empty(n*3,dtype=np.float32);m.data.vertices.foreach_get('co',raw)
T=np.array(m.matrix_world);base=raw.reshape(-1,3)@T[:3,:3].T+T[:3,3]
ne=len(m.data.edges);ends=np.empty(ne*2,dtype=np.int32);m.data.edges.foreach_get('vertices',ends);ends=ends.reshape(-1,2)
region=(base[:,0]>.10)&(base[:,0]<.43)&(base[:,2]>.28)&(base[:,2]<.65)
mask=region[ends[:,0]]&region[ends[:,1]]
selected=ends[mask];rest_len=np.linalg.norm(base[selected[:,0]]-base[selected[:,1]],axis=1)
keep=rest_len>.0003;selected=selected[keep];rest_len=rest_len[keep]
ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get());tmp=ev.to_mesh();tmp.vertices.foreach_get('co',raw)
posed=raw.reshape(-1,3)@T[:3,:3].T+T[:3,3];ev.to_mesh_clear()
pose_len=np.linalg.norm(posed[selected[:,0]]-posed[selected[:,1]],axis=1)
ratio=pose_len/rest_len
ids=np.argsort(ratio)[-10:][::-1]
names={g.index:g.name for g in m.vertex_groups}
def weights(i):return [(names[g.group],round(g.weight,3)) for g in m.data.vertices[int(i)].groups]
print('STRETCH',frame,'edge_count',len(selected),'p99',np.percentile(ratio,99),'p999',np.percentile(ratio,99.9),'max',ratio.max(),flush=True)
for j in ids:
 a,b=selected[j];print('EDGE',int(a),int(b),'ratio',round(float(ratio[j]),1),'rest',list(base[a]),list(base[b]),'posed',list(posed[a]),list(posed[b]),'weights',weights(a),weights(b),flush=True)
