"""Inspect mesh seams and render close-ups at suspect animation frames."""
import bpy
import bmesh
import json
import sys
from pathlib import Path
from mathutils import Vector

root = Path(sys.argv[sys.argv.index('--') + 1])
kind = sys.argv[sys.argv.index('--') + 2]
frames = [0, 405] if kind == 'idle' else [0, 109]
mesh = bpy.data.objects['Target_Cat_Mesh']
scene = bpy.context.scene
out = root / 'artifacts' / 'retarget' / f'{kind}_neck_closeup'
out.mkdir(parents=True, exist_ok=True)

bm = bmesh.new()
bm.from_mesh(mesh.data)
boundary = []
for edge in bm.edges:
    if edge.is_manifold:
        continue
    midpoint = mesh.matrix_world @ ((edge.verts[0].co + edge.verts[1].co) * .5)
    if .1 < midpoint.x < .45 and .28 < midpoint.z < .7:
        boundary.append((round(midpoint.x, 4), round(midpoint.y, 4), round(midpoint.z, 4),
                         len(edge.link_faces)))
print('NECK_TOPOLOGY', json.dumps({'nonmanifold_edges': len(boundary),
                                  'examples': boundary[:20]}), flush=True)
bm.free()

camera_data = bpy.data.cameras.new('Neck_Inspection_Camera')
camera = bpy.data.objects.new('Neck_Inspection_Camera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = 'ORTHO'
camera_data.ortho_scale = .42
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.show_cavity = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 850
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
target = Vector((.29, 0, .50))
for label, pos in [('side', Vector((.29, -1.5, .50))),
                   ('threequarter', Vector((1.25, -1.25, .55)))]:
    camera.location = pos
    camera.rotation_euler = (target-pos).to_track_quat('-Z', 'Y').to_euler()
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = str(out / f'{label}_{frame:04}.png')
        bpy.ops.render.render(write_still=True)
