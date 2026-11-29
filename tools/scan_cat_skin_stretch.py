"""Sample animation edge stretch in the neck/shoulder region."""
import bpy
import json
import sys

import numpy as np

scene = bpy.context.scene
mesh = bpy.data.objects['Target_Cat_Mesh']
raw = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
mesh.data.vertices.foreach_get('co', raw)
transform = np.asarray(mesh.matrix_world)
rest = raw.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
ends = np.empty(len(mesh.data.edges) * 2, dtype=np.int32)
mesh.data.edges.foreach_get('vertices', ends)
ends = ends.reshape(-1, 2)
region = ((rest[:, 0] > .10) & (rest[:, 0] < .43)
          & (rest[:, 2] > .28) & (rest[:, 2] < .65))
ends = ends[region[ends[:, 0]] & region[ends[:, 1]]]
base_length = np.linalg.norm(rest[ends[:, 0]] - rest[ends[:, 1]], axis=1)
keep = base_length > .0003
ends, base_length = ends[keep], base_length[keep]

first, last, step = map(int, sys.argv[sys.argv.index('--') + 1:][:3])
frames = sorted(set(list(range(first, last + 1, step)) + [first, last]))
rows = []
for frame in frames:
    scene.frame_set(frame)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    temporary = evaluated.to_mesh()
    temporary.vertices.foreach_get('co', raw)
    posed = raw.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    evaluated.to_mesh_clear()
    ratio = np.linalg.norm(posed[ends[:, 0]] - posed[ends[:, 1]], axis=1) / base_length
    rows.append({'frame': frame, 'p999': round(float(np.percentile(ratio, 99.9)), 3),
                 'max': round(float(ratio.max()), 3)})
print('SCAN', json.dumps({'samples': len(rows),
                          'worst_p999': max(rows, key=lambda row: row['p999']),
                          'worst_max': max(rows, key=lambda row: row['max'])}), flush=True)
