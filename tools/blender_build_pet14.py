"""Retarget the standard and expanded MyPet demo behaviors to the fitted cat rig.

Run with Blender in background against Target_Cat_Animalia_Idle_Neck_Repaired.blend.
The source mesh is intentionally left as-is; this is animation preparation.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).parent))
from blender_bake_axis_corrected_actions import set_linear_interpolation
from blender_render_mapping_previews import assign_action

root = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
asset_dir = root / 'My project' / 'Assets' / 'MyPetDemo'
asset_dir.mkdir(parents=True, exist_ok=True)
artifact_dir = root / 'artifacts' / 'retarget' / 'pet24'
artifact_dir.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
source = bpy.data.objects['Animalia_Source_Rig']
target = bpy.data.objects['Animalia_Fitted_Cat_Rig']
mesh = bpy.data.objects['Target_Cat_Mesh']
source.hide_set(False)
for collection in source.users_collection:
    collection.hide_viewport = False

assign_action(source, bpy.data.actions['Animalia_Stand_00_IP'])
scene.frame_set(1)
source_neutral = {bone.name: bone.matrix_basis.to_quaternion().normalized()
                  for bone in source.pose.bones}
source_loc = {bone.name: bone.matrix_basis.translation.copy()
              for bone in source.pose.bones}
assign_action(target, bpy.data.actions['Fitted_Stand_Reworked'])
scene.frame_set(1)
target_neutral = {bone.name: bone.matrix_basis.to_quaternion().normalized()
                  for bone in target.pose.bones}
target_loc = {bone.name: bone.matrix_basis.translation.copy()
              for bone in target.pose.bones}
axis = {}
for bone in target.data.bones:
    if bone.name in source.data.bones:
        src_rest = (source.matrix_world @ source.data.bones[bone.name].matrix_local).to_quaternion()
        dst_rest = (target.matrix_world @ bone.matrix_local).to_quaternion()
        axis[bone.name] = dst_rest.inverted() @ src_rest

required_sources = [
    'Stand_00', 'Lying_00', 'Sleeping_V1_01', 'Loco_Walk', 'Loco_Run',
    'Jump_Stand', 'Stand_03_LookAround', 'Trans_WalkStart', 'Trans_WalkEnd',
    'Trans_Stand_To_Sitting', 'Sitting_00', 'Trans_Sitting_To_Lying',
    'Trans_Lying_to_Sleeping_V2', 'Sleeping_V2_01', 'Action_Scratching',
    'Stand_01', 'Stand_02', 'Loco_WalkSlow', 'Loco_Trot', 'Loco_Sneak',
    'Trans_TurnL90_OnSpot', 'Trans_TurnR90_OnSpot', 'Eating_01', 'Drinking_01',
    'Trans_Sleeping_V1_to_Sitting', 'Trans_Sitting_To_Stand',
    'Sitting_01', 'Sitting_02', 'Lying_01', 'Lying_02',
    'Trans_Lying_To_Sitting', 'Trans_Sitting_to_Sleeping_V1',
    'Trans_Sleeping_V2_to_Lying',
    'Loco_WalkBack', 'Loco_WalkSlow_L', 'Loco_WalkSlow_R',
    'Loco_Walk_L', 'Loco_Walk_R', 'Loco_Trot_L', 'Loco_Trot_R',
    'Loco_Run_L', 'Loco_Run_R', 'Loco_Sneak_L', 'Loco_Sneak_R',
    'Loco_Sprint', 'Loco_Sprint_L', 'Loco_Sprint_R',
    'Trans_Turn_L90', 'Trans_Turn_R90',
    'Jump_Up', 'Jump_Down', 'Jump_Run', 'Jump_Trot',
    'JumpX_Start', 'JumpX_Loop', 'JumpX_End',
    'Eating_02', 'Stand_Eating_01', 'Stand_Eating_02', 'Stand_Drinking_01',
    'Action_Urinating',
]
neck = ('RigNeck1', 'RigNeck2', 'RigNeck3', 'RigNeck4', 'RigHead')
raw = {}
source_ranges = {}

def retarget_fbx(name):
    path = root / 'My project' / 'Assets' / 'Animalia' / 'Cat' / 'Animations' / 'InPlace' / (name + '-IP.FBX')
    if not path.exists():
        raise FileNotFoundError(path)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    imported = set(bpy.data.objects) - before
    donor = next(obj for obj in imported if obj.type == 'ARMATURE')
    first, last = map(int, donor.animation_data.action.frame_range)
    action = bpy.data.actions.new('RAW_' + name)
    action.use_fake_user = True
    assign_action(target, action)
    previous = {}
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        matrices = {bone.name: donor.pose.bones[bone.name].matrix.copy()
                    for bone in source.data.bones}
        source_poses = {}
        for bone in source.pose.bones:
            parent = {}
            if bone.parent:
                parent = {'parent_matrix': matrices[bone.parent.name],
                          'parent_matrix_local': bone.parent.bone.matrix_local}
            basis = bone.bone.convert_local_to_pose(
                matrices[bone.name], bone.bone.matrix_local, invert=True, **parent)
            source_poses[bone.name] = basis
        rotations = {}
        locations = {}
        for bone in target.pose.bones:
            if bone.name not in axis:
                continue
            basis = source_poses[bone.name]
            delta = basis.to_quaternion().normalized() @ source_neutral[bone.name].inverted()
            q = (axis[bone.name] @ delta @ axis[bone.name].inverted()
                 @ target_neutral[bone.name]).normalized()
            rotations[bone.name] = q
            if bone.name in ('RigRoot', 'RigPelvis'):
                change = basis.translation - source_loc[bone.name]
                world_change = source.matrix_world.to_3x3() @ change
                local_change = target.matrix_world.inverted().to_3x3() @ world_change
                if bone.name == 'RigPelvis':
                    local_change.x *= .82
                locations[bone.name] = target_loc[bone.name] + local_change
        total = sum(rotations[bone].angle for bone in neck if bone in rotations)
        factor = min(1.0, math.radians(65) / max(total, 1e-8))
        for name_, q in rotations.items():
            bone = target.pose.bones[name_]
            if name_ in neck:
                q = Quaternion((1, 0, 0, 0)).slerp(q, factor)
            if name_ in previous:
                q.make_compatible(previous[name_])
            previous[name_] = q.copy()
            bone.rotation_mode = 'QUATERNION'
            bone.rotation_quaternion = q
            bone.keyframe_insert(data_path='rotation_quaternion', frame=frame, group=name_)
            if name_ in locations:
                bone.location = locations[name_]
                bone.keyframe_insert(data_path='location', frame=frame, group=name_)
    set_linear_interpolation(action)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    print('RETARGETED', name, first, last, flush=True)
    return action, (first, last)

for name in required_sources:
    raw[name], source_ranges[name] = retarget_fbx(name)

def full(name):
    first, last = source_ranges[name]
    return (name, first, last)

# Each catalog entry is exactly one Blender Action, including the sequences.
# Segments use inclusive source frames. Short blends prevent hard switches.
catalog = [
    ('Natural Stand', 'Daily Poses', 'Balanced stand', True, [('Stand_00', 1, 151)]),
    ('Lying Down', 'Daily Poses', 'Gentle lie down', False,
     [('Trans_Stand_To_Sitting', 1, 101), ('Trans_Sitting_To_Lying', 1, 141), ('Lying_00', 1, 80)]),
    ('Sleeping', 'Daily Poses', 'Curled sleep', True, [('Sleeping_V1_01', 1, 101)]),
    ('Walking', 'Daily Poses', 'Natural walk', True, [('Loco_Walk', 1, 71)]),
    ('Running', 'Daily Poses', 'Natural run', True, [('Loco_Run', 1, 79)]),
    ('Jumping', 'Daily Poses', 'Standing jump', False, [('Jump_Stand', 1, 86)]),
    ('Name Response', 'Attention & Interaction', 'Head turn', False,
     [('Stand_03_LookAround', 1, 101)]),
    ('Directional Attention', 'Attention & Interaction', 'Look around', True,
     [('Stand_03_LookAround', 1, 401)]),
    ('Approach → Listening', 'Attention & Interaction', 'Walk and attend', False,
     [('Trans_WalkStart', 1, 61), ('Loco_Walk', 1, 71), ('Trans_WalkEnd', 1, 71), ('Stand_03_LookAround', 1, 101)]),
    ('Welcome Home', 'Proactive Moments', 'Excited greet', False,
     [('Loco_Run', 1, 79), ('Jump_Stand', 1, 86), ('Stand_00', 1, 60)]),
    ('Quiet Companion', 'Proactive Moments', 'Sit nearby', False,
     [('Trans_Stand_To_Sitting', 1, 101), ('Sitting_00', 1, 120)]),
    ('Tired → Sleep', 'Proactive Moments', 'Settle to sleep', False,
     [('Trans_Stand_To_Sitting', 1, 101), ('Trans_Sitting_To_Lying', 1, 141),
      ('Trans_Lying_to_Sleeping_V2', 1, 163), ('Sleeping_V2_01', 1, 101)]),
    ('Peek & Check-in', 'Proactive Moments', 'Short glance', False,
     [('Stand_03_LookAround', 151, 281)]),
    ('Special Moments', 'Proactive Moments', 'Playful scratch', False,
     [('Action_Scratching', 1, 251)]),
    ('Relaxed Stand', 'Expanded Animalia', 'Soft idle variation', True,
     [full('Stand_01')]),
    ('Alert Stand', 'Expanded Animalia', 'Attentive idle variation', True,
     [full('Stand_02')]),
    ('Slow Walking', 'Expanded Animalia', 'Careful slow walk', True,
     [full('Loco_WalkSlow')]),
    ('Trotting', 'Expanded Animalia', 'Medium-speed trot', True,
     [full('Loco_Trot')]),
    ('Sneaking', 'Expanded Animalia', 'Low cautious movement', True,
     [full('Loco_Sneak')]),
    ('Turn Left 90°', 'Expanded Animalia', 'In-place left turn', False,
     [full('Trans_TurnL90_OnSpot')]),
    ('Turn Right 90°', 'Expanded Animalia', 'In-place right turn', False,
     [full('Trans_TurnR90_OnSpot')]),
    ('Eating', 'Expanded Animalia', 'Food interaction', False,
     [full('Eating_01')]),
    ('Drinking', 'Expanded Animalia', 'Water interaction', False,
     [full('Drinking_01')]),
    ('Wake & Rise', 'Expanded Animalia', 'Wake, sit, then stand', False,
     [full('Trans_Sleeping_V1_to_Sitting'), full('Trans_Sitting_To_Stand'), ('Stand_00', 1, 45)]),
    ('Sitting Observe', 'Rest & Posture', 'Upright attentive sitting', True, [full('Sitting_01')]),
    ('Sitting Relaxed', 'Rest & Posture', 'Relaxed seated idle', True, [full('Sitting_02')]),
    ('Lying Awake', 'Rest & Posture', 'Awake lying idle', True, [full('Lying_01')]),
    ('Side Rest', 'Rest & Posture', 'Relaxed side rest', True, [full('Lying_02')]),
    ('Lying To Sitting', 'Posture Transitions', 'Rise from lying into sitting', False,
     [full('Trans_Lying_To_Sitting')]),
    ('Sitting To Sleep', 'Posture Transitions', 'Settle from sitting into curled sleep', False,
     [full('Trans_Sitting_to_Sleeping_V1')]),
    ('Sleeping To Lying', 'Posture Transitions', 'Wake softly into an awake lying pose', False,
     [full('Trans_Sleeping_V2_to_Lying')]),
    ('Walk Back', 'Directional Locomotion', 'Cautious backward walk', True, [full('Loco_WalkBack')]),
    ('Slow Curve Left', 'Directional Locomotion', 'Slow left-curving walk', True, [full('Loco_WalkSlow_L')]),
    ('Slow Curve Right', 'Directional Locomotion', 'Slow right-curving walk', True, [full('Loco_WalkSlow_R')]),
    ('Walk Curve Left', 'Directional Locomotion', 'Natural left-curving walk', True, [full('Loco_Walk_L')]),
    ('Walk Curve Right', 'Directional Locomotion', 'Natural right-curving walk', True, [full('Loco_Walk_R')]),
    ('Trot Left', 'Directional Locomotion', 'Left-curving trot', True, [full('Loco_Trot_L')]),
    ('Trot Right', 'Directional Locomotion', 'Right-curving trot', True, [full('Loco_Trot_R')]),
    ('Run Left', 'Directional Locomotion', 'Left-curving run', True, [full('Loco_Run_L')]),
    ('Run Right', 'Directional Locomotion', 'Right-curving run', True, [full('Loco_Run_R')]),
    ('Sneak Left', 'Directional Locomotion', 'Cautious left sneak', True, [full('Loco_Sneak_L')]),
    ('Sneak Right', 'Directional Locomotion', 'Cautious right sneak', True, [full('Loco_Sneak_R')]),
    ('Sprint', 'Directional Locomotion', 'Fast forward sprint', True, [full('Loco_Sprint')]),
    ('Sprint Left', 'Directional Locomotion', 'Fast left-curving sprint', True, [full('Loco_Sprint_L')]),
    ('Sprint Right', 'Directional Locomotion', 'Fast right-curving sprint', True, [full('Loco_Sprint_R')]),
    ('Moving Turn Left', 'Directional Locomotion', 'Traveling left turn', False, [full('Trans_Turn_L90')]),
    ('Moving Turn Right', 'Directional Locomotion', 'Traveling right turn', False, [full('Trans_Turn_R90')]),
    ('Jump Up', 'Spatial Jumps', 'Jump onto a higher surface', False, [full('Jump_Up')]),
    ('Jump Down', 'Spatial Jumps', 'Jump down from a surface', False, [full('Jump_Down')]),
    ('Running Jump', 'Spatial Jumps', 'Jump while running', False, [full('Jump_Run')]),
    ('Trotting Jump', 'Spatial Jumps', 'Jump while trotting', False, [full('Jump_Trot')]),
    ('Long Jump', 'Spatial Jumps', 'Start, airborne loop and landing sequence', False,
     [full('JumpX_Start'), full('JumpX_Loop'), full('JumpX_End')]),
    ('Eating Alternate', 'Daily Care', 'Alternate ground-level eating', True, [full('Eating_02')]),
    ('Standing Eat One', 'Daily Care', 'First standing food interaction', False, [full('Stand_Eating_01')]),
    ('Standing Eat Two', 'Daily Care', 'Second standing food interaction', False, [full('Stand_Eating_02')]),
    ('Standing Drink', 'Daily Care', 'Standing water interaction', False, [full('Stand_Drinking_01')]),
    ('Urinating', 'Daily Care', 'Natural elimination behavior', False, [full('Action_Urinating')]),
]

return_to_stand_labels = {
    'Jumping', 'Name Response', 'Welcome Home', 'Peek & Check-in', 'Special Moments',
    'Turn Left 90°', 'Turn Right 90°', 'Eating', 'Drinking',
    'Moving Turn Left', 'Moving Turn Right',
    'Jump Up', 'Jump Down', 'Running Jump', 'Trotting Jump', 'Long Jump',
    'Standing Eat One', 'Standing Eat Two', 'Standing Drink', 'Urinating',
}

def snapshot(action, frame):
    assign_action(target, action)
    scene.frame_set(frame)
    return {bone.name: (bone.rotation_quaternion.copy(), bone.location.copy())
            for bone in target.pose.bones if bone.name in axis}

def write_pose(pose, frame, previous):
    for name_, (q, location) in pose.items():
        bone = target.pose.bones[name_]
        q = q.copy()
        if name_ in previous:
            q.make_compatible(previous[name_])
        previous[name_] = q.copy()
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = q
        bone.keyframe_insert(data_path='rotation_quaternion', frame=frame, group=name_)
        if name_ in ('RigRoot', 'RigPelvis'):
            bone.location = location
            bone.keyframe_insert(data_path='location', frame=frame, group=name_)

def blend_pose(left, right, t):
    return {name_: (left[name_][0].slerp(right[name_][0], t),
                    left[name_][1].lerp(right[name_][1], t))
            for name_ in left}

manifest = []
final_actions = []
for index, (label, category, variant, loop, segments) in enumerate(catalog, 1):
    slug = ''.join(c if c.isalnum() else '_' for c in label).strip('_')
    action = bpy.data.actions.new(f'MyPet_{index:02}_{slug}')
    action.use_fake_user = True
    baked = []
    for segment_index, (source_name, start, stop) in enumerate(segments):
        source_action = raw[source_name]
        if not (source_ranges[source_name][0] <= start <= stop <= source_ranges[source_name][1]):
            raise ValueError((label, source_name, start, stop, source_ranges[source_name]))
        poses = [snapshot(source_action, frame) for frame in range(start, stop + 1)]
        if segment_index and poses:
            # Include one shared end pose, then interpolate the next 8 frames.
            prior = baked[-1]
            incoming = poses[0]
            baked.extend(blend_pose(prior, incoming, t / 9) for t in range(1, 9))
        baked.extend(poses)
    assign_action(target, action)
    previous = {}
    for frame, pose in enumerate(baked, 1):
        write_pose(pose, frame, previous)
    set_linear_interpolation(action)
    final_actions.append(action)
    manifest.append({'id': index, 'label': label, 'category': category,
                     'variant': variant, 'loop': loop, 'action': action.name,
                     'return_to_stand': label in return_to_stand_labels,
                     'frames': len(baked), 'fps': scene.render.fps,
                     'sources': [segment[0] + '-IP.FBX' for segment in segments],
                     'segments': segments})
    print('BUILT', index, label, len(baked), flush=True)

for action in final_actions:
    track = target.animation_data.nla_tracks.new()
    track.name = action.name
    strip = track.strips.new(action.name, 1, action)
    strip.action_frame_start = 1
    strip.action_frame_end = manifest[final_actions.index(action)]['frames']
    track.mute = True
assign_action(target, final_actions[0])
scene.frame_start = 1
scene.frame_end = manifest[0]['frames']
scene.frame_set(1)
source.hide_set(True)
source.hide_render = True
for collection in source.users_collection:
    collection.hide_viewport = True
    collection.hide_render = True
blend_path = artifact_dir / 'MyPet_Cat_Expanded_Actions.blend'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

# Export the same skeleton and mesh with one NLA track per catalog animation.
for track in target.animation_data.nla_tracks:
    track.mute = False
target.animation_data.action = None
bpy.ops.object.select_all(action='DESELECT')
target.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = target
fbx_path = asset_dir / 'MyPet_Cat_Expanded_Actions.fbx'
bpy.ops.export_scene.fbx(filepath=str(fbx_path), use_selection=True,
    object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True,
    bake_anim_use_all_actions=False, bake_anim_step=1.0,
    bake_anim_simplify_factor=0.0, apply_unit_scale=True,
    path_mode='COPY', embed_textures=False)
report = {'blend': str(blend_path), 'fbx': str(fbx_path), 'rig': target.name,
          'mesh': mesh.name, 'bone_count': len(target.data.bones),
          'vertex_count': len(mesh.data.vertices), 'actions': manifest,
          'known_limitation': 'Original generated mesh has open seams; neck topology was not rebuilt.'}
(artifact_dir / 'manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
(asset_dir / 'expanded_manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('PET_ACTIONS_DONE', json.dumps({'fbx': str(fbx_path), 'blend': str(blend_path),
                                 'count': len(manifest)}), flush=True)
