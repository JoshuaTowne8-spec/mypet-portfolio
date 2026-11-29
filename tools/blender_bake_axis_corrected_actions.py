import bpy
import json
import sys
from pathlib import Path
from mathutils import Matrix


ACTION_PAIRS = (
    ("Animalia_Stand_00_IP", "Target_Stand_00_IP"),
    ("Animalia_Loco_Walk_IP", "Target_Loco_Walk_IP"),
)


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def normalized_rotation(matrix):
    rotation = matrix.to_3x3()
    rotation.normalize()
    return rotation


def build_corrections(source_rig, target_rig, mapping):
    corrections = {}
    source_world_rotation = normalized_rotation(source_rig.matrix_world)
    target_world_rotation = normalized_rotation(target_rig.matrix_world)
    for target_name, source_name in mapping.items():
        source_rest = normalized_rotation(source_rig.data.bones[source_name].matrix_local)
        target_rest = normalized_rotation(target_rig.data.bones[target_name].matrix_local)
        source_rest_world = source_world_rotation @ source_rest
        target_rest_world = target_world_rotation @ target_rest
        corrections[target_name] = target_rest_world.inverted() @ source_rest_world
    return corrections


def clear_retarget_constraints(target_rig):
    removed = 0
    for pose_bone in target_rig.pose.bones:
        for constraint in list(pose_bone.constraints):
            if constraint.name.startswith("RETARGET_"):
                pose_bone.constraints.remove(constraint)
                removed += 1
    return removed


def set_linear_interpolation(action):
    if hasattr(action, "fcurves"):
        fcurves = action.fcurves
    else:
        fcurves = []
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    fcurves.extend(channelbag.fcurves)
    for fcurve in fcurves:
        for keyframe in fcurve.keyframe_points:
            keyframe.interpolation = "LINEAR"


def bake_action(source_rig, target_rig, mapping, corrections, source_action, target_name):
    previous = bpy.data.actions.get(target_name)
    if previous:
        bpy.data.actions.remove(previous)
    target_action = bpy.data.actions.new(target_name)
    target_action.use_fake_user = True
    assign_action(source_rig, source_action)
    assign_action(target_rig, target_action)
    start = int(round(source_action.frame_range[0]))
    end = int(round(source_action.frame_range[1]))
    mapped_target_bones = [target_rig.pose.bones[name] for name in mapping]

    for frame in range(start, end + 1):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        source_deltas = {
            target_name: normalized_rotation(source_rig.pose.bones[source_name].matrix_basis)
            for target_name, source_name in mapping.items()
        }
        for pose_bone in target_rig.pose.bones:
            pose_bone.matrix_basis = Matrix.Identity(4)
        for pose_bone in mapped_target_bones:
            correction = corrections[pose_bone.name]
            target_delta = correction @ source_deltas[pose_bone.name] @ correction.inverted()
            pose_bone.rotation_mode = "QUATERNION"
            pose_bone.rotation_quaternion = target_delta.to_quaternion().normalized()
            pose_bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=pose_bone.name)
    set_linear_interpolation(target_action)
    return target_action, start, end


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output .blend path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    report_path = output_path.with_suffix(".bake.json")
    source_rig = bpy.data.objects["Animalia_Source_Rig"]
    target_rig = bpy.data.objects["Target_Cat_Rig"]
    target_mesh = bpy.data.objects["Target_Cat_Mesh"]
    mapping_text = bpy.data.texts["RETARGET_BONE_MAP.json"].as_string()
    mapping = json.loads(mapping_text)
    removed_constraints = clear_retarget_constraints(target_rig)
    corrections = build_corrections(source_rig, target_rig, mapping)
    target_mesh.hide_viewport = True
    baked = {}
    for source_name, target_name in ACTION_PAIRS:
        source_action = bpy.data.actions[source_name]
        target_action, start, end = bake_action(
            source_rig,
            target_rig,
            mapping,
            corrections,
            source_action,
            target_name,
        )
        baked[target_action.name] = {"source": source_name, "start": start, "end": end}
    target_mesh.hide_viewport = False
    idle_action = bpy.data.actions["Target_Stand_00_IP"]
    assign_action(target_rig, idle_action)
    assign_action(source_rig, bpy.data.actions["Animalia_Stand_00_IP"])
    bpy.context.scene.frame_start = int(idle_action.frame_range[0])
    bpy.context.scene.frame_end = int(idle_action.frame_range[1])
    bpy.context.scene.frame_set(bpy.context.scene.frame_start)
    target_rig["retarget_bake_method"] = "axis_corrected_local_rotation_v1"
    target_rig["retarget_baked_action_count"] = len(baked)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path), compress=True)
    report = {
        "output": str(output_path),
        "removed_live_constraints": removed_constraints,
        "mapping_count": len(mapping),
        "baked_actions": baked,
        "tail_bones": [f"tripo::Tail_{index}" for index in range(6)],
        "method": "For every mapped bone, source local animation delta is converted through the source/target rest-axis correction matrix and baked on every frame.",
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE_BAKED_BLEND={output_path}")
    print(f"WROTE_BAKE_REPORT={report_path}")


if __name__ == "__main__":
    main()
