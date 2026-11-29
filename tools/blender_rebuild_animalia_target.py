"""Fit the Animalia hierarchy to the Tripo mesh and bake two test actions."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from blender_bake_axis_corrected_actions import assign_action, set_linear_interpolation
from blender_render_mapping_previews import ensure_camera, ensure_floor, look_at

output = Path(sys.argv[sys.argv.index("--") + 1])
scene = bpy.context.scene
source = bpy.data.objects["Animalia_Source_Rig"]
old = bpy.data.objects["Target_Cat_Rig"]
mesh = bpy.data.objects["Target_Cat_Mesh"]
mapping = json.loads(bpy.data.texts["RETARGET_BONE_MAP.json"].as_string())

scene.frame_set(1)
bpy.context.view_layer.update()
rig = bpy.data.objects.new("Animalia_Fitted_Cat_Rig", source.data.copy())
mesh.users_collection[0].objects.link(rig)
rig.matrix_world = source.matrix_world.copy()
rig.show_in_front = True
rig.data.display_type = "STICK"
rig.data.pose_position = "POSE"
rest_to_world = rig.matrix_world.copy()
world_to_rest = rest_to_world.inverted()

anchors = {}
for target_name, source_name in mapping.items():
    joint = old.matrix_world @ old.data.bones[target_name].head_local
    anchors[source_name] = world_to_rest @ joint
left_ankle = rest_to_world @ anchors["RigLBLegAnkle"]
center_y = (old.matrix_world @ old.data.bones["tripo::Root"].head_local).y
left_ankle.y = 2 * center_y - left_ankle.y
anchors["RigRBLegAnkle"] = world_to_rest @ left_ankle

# Interpolate additional spine and neck joints along the fitted centerline.
for name, first, last in (
    ("RigSpine3", "RigSpine2", "RigChest"),
    ("RigNeck1", "RigChest", "RigNeck2"),
    ("RigNeck3", "RigNeck2", "RigNeck4"),
):
    anchors[name] = anchors[first].lerp(anchors[last], 0.5)

shifts = {}
for bone in source.data.bones:
    if bone.name in anchors:
        shifts[bone.name] = anchors[bone.name] - bone.head_local
    elif bone.parent:
        shifts[bone.name] = shifts[bone.parent.name].copy()
    else:
        shifts[bone.name] = Vector((0, 0, 0))

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for bone in rig.data.edit_bones:
    bone.use_connect = False
for bone in rig.data.edit_bones:
    bone.head += shifts[bone.name]
    bone.tail += shifts[bone.name]
bpy.ops.object.mode_set(mode="OBJECT")
assert len(rig.data.bones) == 105

# Preserve original skinning where possible and recover weighted helper bones.
mapping.update({
    "bone_2": "RigPelvis",
    "bone_3": "RigPelvis",
    "tripo::Spine_1": "RigPelvis",
    "tripo::Spine_2": "RigPelvis",
})
groups = list(mesh.vertex_groups)
indices = {group.index: mapping[group.name] for group in groups if group.name in mapping}
new_groups = {name: mesh.vertex_groups.new(name=name) for name in set(indices.values()) | {"RigRBLegAnkle"}}
assert all(group.name == name for name, group in new_groups.items())
mesh_transform = mesh.matrix_world.copy()

def smoothstep(value):
    value = min(max(value, 0), 1)
    return value * value * (3 - 2 * value)

weighted = 0
unmapped = set()
for vertex in mesh.data.vertices:
    point = mesh_transform @ vertex.co
    weights = {}
    for assignment in vertex.groups:
        name = indices.get(assignment.group)
        if name is None:
            if assignment.weight > 0.0001:
                unmapped.add(groups[assignment.group].name)
            continue
        weight = assignment.weight
        if name.startswith(("RigLFLeg", "RigRFLeg")):
            # Keep abdomen and the center of the upper chest on the torso.
            shoulder_share = smoothstep((point.x - .18) / .12) * smoothstep((abs(point.y) - .025) / .08)
            leg_share = 1 - smoothstep((point.z - .12) / .18) * (1 - .75 * shoulder_share)
            body_bone = "RigChest" if point.x > .04 else "RigSpine2"
            weights[body_bone] = weights.get(body_bone, 0) + weight * (1 - leg_share)
            weight *= leg_share
        if name == "RigRBLeg3":
            ankle_share = 1 - smoothstep((point.z - .035) / .095)
            weights["RigRBLegAnkle"] = weights.get("RigRBLegAnkle", 0) + weight * ankle_share
            weight *= 1 - ankle_share
        weights[name] = weights.get(name, 0) + weight
    total = sum(weights.values())
    if total:
        weighted += 1
        for name, weight in weights.items():
            if weight > 1e-8:
                new_groups[name].add([vertex.index], weight / total, "REPLACE")
assert not unmapped, sorted(unmapped)
assert weighted == len(mesh.data.vertices), (weighted, len(mesh.data.vertices))
for group in groups:
    mesh.vertex_groups.remove(group)
mesh.parent = rig
mesh.matrix_world = mesh_transform
modifier = next(m for m in mesh.modifiers if m.type == "ARMATURE")
modifier.object = rig
modifier.use_deform_preserve_volume = True
old.hide_set(True)
source.users_collection[0].hide_viewport = True
source.users_collection[0].hide_render = True
# Keep the source armature evaluable while sampling, and hide it after baking.
source.users_collection[0].hide_viewport = False
modifier.show_viewport = False
for source_name, fitted_name in (
    ("Animalia_Stand_00_IP", "Fitted_Stand"),
    ("Animalia_Loco_Walk_IP", "Fitted_Walk"),
):
    source_action = bpy.data.actions[source_name]
    assign_action(source, source_action)
    action = bpy.data.actions.new(fitted_name)
    action.use_fake_user = True
    assign_action(rig, action)
    first, last = map(int, source_action.frame_range)
    previous = {}
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        for bone in rig.pose.bones:
            delta = source.pose.bones[bone.name].matrix_basis
            rotation = delta.to_quaternion().normalized()
            if bone.name in previous:
                rotation.make_compatible(previous[bone.name])
            previous[bone.name] = rotation.copy()
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = rotation
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=bone.name)
            if bone.name in {"RigRoot", "RigPelvis"}:
                bone.location = delta.translation
                bone.keyframe_insert(data_path="location", frame=frame, group=bone.name)
    set_linear_interpolation(action)
    print("BAKED", fitted_name, first, last, flush=True)
modifier.show_viewport = True
source.users_collection[0].hide_viewport = True
assign_action(rig, bpy.data.actions["Fitted_Walk"])
scene.frame_start, scene.frame_end = 1, 71
scene.render.fps = 60
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output / "Target_Cat_Animalia_Rig.blend"), compress=True)

camera = ensure_camera()
camera.data.ortho_scale = 1.5
ensure_floor()
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "TEXTURE"
scene.render.resolution_x, scene.render.resolution_y = 640, 480
scene.render.image_settings.file_format = "PNG"
for view, location in (("side", (0, -3, .34)), ("front", (3, 0, .34))):
    camera.location = location
    look_at(camera, (0, 0, .32))
    for frame in range(1, 72, 2):
        scene.frame_set(frame)
        scene.render.filepath = str(output / "fitted_review_frames" / view / f"{frame:04}.png")
        bpy.ops.render.render(write_still=True)
