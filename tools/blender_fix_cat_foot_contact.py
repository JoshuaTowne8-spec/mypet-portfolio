"""Keep the accepted fitted gait; correct only ankle orientation and paw contact."""
import bpy
import json
import math
import numpy as np
import sys
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action, ensure_camera, ensure_floor, look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation

workspace = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
output_dir = workspace / 'artifacts' / 'retarget' / 'foot_contact_review'
output_dir.mkdir(parents=True, exist_ok=True)
output_blend = workspace / 'artifacts' / 'retarget' / 'Target_Cat_Gait_Foot_Contact_Fixed.blend'

scene = bpy.context.scene
rig = bpy.data.objects['Animalia_Fitted_Cat_Rig']
mesh = bpy.data.objects['Target_Cat_Mesh']
source_action = bpy.data.actions['Fitted_Walk_Reworked']
action = source_action.copy()
action.name = 'Fitted_Walk_Foot_Contact_Fixed'
action.use_fake_user = True
assign_action(rig, action)
ankle_names = {
    'frontL': 'RigLFLegAnkle', 'frontR': 'RigRFLegAnkle',
    'backL': 'RigLBLegAnkle', 'backR': 'RigRBLegAnkle',
}

# The source ankle curves were applied without rest-axis conversion and turned
# the target paws sideways. The target's own neutral ankle rest pose keeps the
# feet aligned. Body, head, upper legs and timing are left as approved.
for frame in range(1, 72):
    scene.frame_set(frame)
    for name in ankle_names.values():
        bone = rig.pose.bones[name]
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = Quaternion((1, 0, 0, 0))
        bone.keyframe_insert(data_path='rotation_quaternion', frame=frame, group=name)

coords = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
mesh.data.vertices.foreach_get('co', coords)
world = np.array(mesh.matrix_world)
rest = coords.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
masks = {}
for part, xmask in [('front', rest[:, 0] > .19), ('back', rest[:, 0] < -.14)]:
    for side, ymask in [('L', rest[:, 1] > .012), ('R', rest[:, 1] < -.008)]:
        masks[part + side] = np.where(xmask & ymask & (rest[:, 2] < .10))[0]

def paw_heights():
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    temp = evaluated.to_mesh()
    temp.vertices.foreach_get('co', coords)
    points = coords.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
    heights = {key: float(np.percentile(points[indices, 2], 1))
               for key, indices in masks.items()}
    evaluated.to_mesh_clear()
    return heights

before = []
for frame in range(1, 72):
    scene.frame_set(frame)
    before.append(paw_heights())

# Smooth each paw's minimum lift around the cyclic gait. Swinging paws retain
# their natural clearance; planted paws move only enough to stay above ground.
raw = {key: [max(0, min(.024, (.002 - h[key]) / .84)) for h in before]
       for key in ankle_names}
lift = {}
for key, values in raw.items():
    lift[key] = [sum(values[(i + j) % 71] * weight
                     for j, weight in [(-2, 1), (-1, 2), (0, 3), (1, 2), (2, 1)]) / 9
                 for i in range(71)]

armature_z = rig.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))
for frame in range(1, 72):
    scene.frame_set(frame)
    for key, name in ankle_names.items():
        amount = lift[key][frame - 1]
        if amount <= 0: continue
        bone = rig.pose.bones[name]
        bone.matrix = Matrix.Translation(armature_z * amount) @ bone.matrix
        bone.keyframe_insert(data_path='location', frame=frame, group=name)

set_linear_interpolation(action)
after = []
for frame in range(1, 72):
    scene.frame_set(frame)
    after.append(paw_heights())

report = {
    'source_blend': 'Target_Cat_Gait_Reworked.blend',
    'output_blend': str(output_blend),
    'action': action.name,
    'changed_bones': list(ankle_names.values()),
    'paw_1_percentile_height_before_m': {k: min(x[k] for x in before) for k in ankle_names},
    'paw_1_percentile_height_after_m': {k: min(x[k] for x in after) for k in ankle_names},
    'max_ankle_contact_lift_m': {k: max(lift[k]) for k in ankle_names},
    'frame_heights_before_m': before,
    'frame_heights_after_m': after,
}
(output_dir / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('SUMMARY', json.dumps({k: report[k] for k in (
    'paw_1_percentile_height_before_m', 'paw_1_percentile_height_after_m',
    'max_ankle_contact_lift_m')}), flush=True)

scene.frame_start = 1
scene.frame_end = 71
scene.frame_set(1)
rig['foot_contact_fix'] = 'Neutral target ankle rotation, cyclic per-paw ground contact lift'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output_blend), compress=True)

camera = ensure_camera()
ensure_floor()
camera.data.ortho_scale = 1.3
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.show_cavity = True
scene.render.resolution_x = 900
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
for view, location in [('side', (0, -3, .35)), ('threequarter', (2, -3, .60))]:
    camera.location = location
    look_at(camera, (0, 0, .32))
    for frame in (1, 9, 16, 25, 35, 45, 55, 60, 71):
        scene.frame_set(frame)
        scene.render.filepath = str(output_dir / f'{view}_{frame:02}.png')
        bpy.ops.render.render(write_still=True)
