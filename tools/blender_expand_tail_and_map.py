import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector


TAIL_BONE_COUNT = 6

ROTATION_MAP = {
    "tripo::Root": "RigRoot",
    "tripo::Spine_0": "RigPelvis",
    "tripo::0_Right_Limb_0": "RigSpine1",
    "tripo::0_Right_Limb_1": "RigSpine2",
    "bone_8": "RigChest",
    "tripo::Head_0": "RigNeck2",
    "tripo::Head_1": "RigNeck4",
    "tripo::Head_2": "RigHead",
    "bone_12": "RigLFLeg1",
    "bone_13": "RigLFLeg2",
    "bone_14": "RigLFLeg3",
    "bone_15": "RigLFLegAnkle",
    "bone_16": "RigRFLeg1",
    "bone_17": "RigRFLeg2",
    "bone_18": "RigRFLeg3",
    "bone_19": "RigRFLegAnkle",
    "tripo::0_Left_Limb_0": "RigLBLeg1",
    "tripo::0_Left_Limb_1": "RigLBLeg2",
    "tripo::0_Left_Limb_2": "RigLBLeg3",
    "tripo::0_Left_Limb_3": "RigLBLegAnkle",
    "tripo::1_Left_Limb_0": "RigRBLeg1",
    "tripo::1_Left_Limb_1": "RigRBLeg2",
    "tripo::1_Left_Limb_2": "RigRBLeg3",
    "tripo::Tail_0": "RigTail1",
    "tripo::Tail_1": "RigTail2",
    "tripo::Tail_2": "RigTail3",
    "tripo::Tail_3": "RigTail4",
    "tripo::Tail_4": "RigTail5",
    "tripo::Tail_5": "RigTail6",
}


def vector_list(value):
    return [round(float(component), 6) for component in value]


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def expand_tail_armature(rig):
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = rig.data.edit_bones
    old_0 = edit_bones.get("tripo::Tail_0")
    old_1 = edit_bones.get("tripo::Tail_1")
    if old_0 is None or old_1 is None:
        bpy.ops.object.mode_set(mode="OBJECT")
        raise RuntimeError("Expected original tripo::Tail_0 and tripo::Tail_1")
    root_parent_name = old_0.parent.name if old_0.parent else None
    start = old_0.head.copy()
    end = old_1.tail.copy()
    roll = old_0.roll
    edit_bones.remove(old_1)
    edit_bones.remove(old_0)
    root_parent = edit_bones.get(root_parent_name) if root_parent_name else None
    created = []
    for index in range(TAIL_BONE_COUNT):
        bone = edit_bones.new(f"tripo::Tail_{index}")
        bone.head = start.lerp(end, index / TAIL_BONE_COUNT)
        bone.tail = start.lerp(end, (index + 1) / TAIL_BONE_COUNT)
        bone.roll = roll
        bone.use_deform = True
        bone.parent = root_parent if index == 0 else created[index - 1]
        bone.use_connect = index > 0
        created.append(bone)
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    return start, end


def redistribute_tail_weights(rig, mesh, start, end):
    names = [f"tripo::Tail_{index}" for index in range(TAIL_BONE_COUNT)]
    groups = []
    for name in names:
        groups.append(mesh.vertex_groups.get(name) or mesh.vertex_groups.new(name=name))
    original_indices = {groups[0].index, groups[1].index}
    mesh_to_rig = rig.matrix_world.inverted() @ mesh.matrix_world
    axis = end - start
    axis_length_squared = axis.length_squared
    assignments = []
    before_sum = 0.0
    for vertex in mesh.data.vertices:
        total = sum(item.weight for item in vertex.groups if item.group in original_indices)
        if total <= 1e-8:
            continue
        point = mesh_to_rig @ vertex.co
        t = max(0.0, min(1.0, (point - start).dot(axis) / axis_length_squared))
        position = t * (TAIL_BONE_COUNT - 1)
        lower = int(position)
        upper = min(lower + 1, TAIL_BONE_COUNT - 1)
        upper_weight = position - lower
        lower_weight = 1.0 - upper_weight
        assignments.append((vertex.index, total, lower, lower_weight, upper, upper_weight))
        before_sum += total

    vertex_indices = [item[0] for item in assignments]
    for group in groups:
        group.remove(vertex_indices)
    for vertex_index, total, lower, lower_weight, upper, upper_weight in assignments:
        groups[lower].add([vertex_index], total * lower_weight, "REPLACE")
        if upper != lower and upper_weight > 1e-8:
            groups[upper].add([vertex_index], total * upper_weight, "REPLACE")

    counts = {name: 0 for name in names}
    after_sum = 0.0
    group_names = {group.index: group.name for group in groups}
    for vertex in mesh.data.vertices:
        for item in vertex.groups:
            name = group_names.get(item.group)
            if name is None or item.weight <= 1e-8:
                continue
            counts[name] += 1
            after_sum += item.weight
    return {
        "affected_vertices": len(assignments),
        "weight_sum_before": round(before_sum, 6),
        "weight_sum_after": round(after_sum, 6),
        "vertices_per_tail_group": counts,
    }


def establish_mapping(target_rig, source_rig):
    missing = []
    created = []
    for target_name, source_name in ROTATION_MAP.items():
        target_pose_bone = target_rig.pose.bones.get(target_name)
        source_pose_bone = source_rig.pose.bones.get(source_name)
        if target_pose_bone is None or source_pose_bone is None:
            missing.append({"target": target_name, "source": source_name})
            continue
        for constraint in list(target_pose_bone.constraints):
            if constraint.name.startswith("RETARGET_"):
                target_pose_bone.constraints.remove(constraint)
        constraint = target_pose_bone.constraints.new("COPY_ROTATION")
        constraint.name = "RETARGET_ROTATION"
        constraint.target = source_rig
        constraint.subtarget = source_name
        constraint.target_space = "LOCAL"
        constraint.owner_space = "LOCAL"
        constraint.mix_mode = "REPLACE"
        constraint.influence = 1.0
        created.append({"target": target_name, "source": source_name, "constraint": constraint.type})
    if missing:
        raise RuntimeError("Missing mapping bones: " + json.dumps(missing))
    target_rig["retarget_source_object"] = source_rig.name
    target_rig["retarget_mapping_version"] = "AnimaliaCat_to_TripoCat_v1_tail6"
    target_rig["retarget_constraint_count"] = len(created)
    return created


def evaluated_bounds(obj, frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    minimum = Vector((min(point.x for point in corners), min(point.y for point in corners), min(point.z for point in corners)))
    maximum = Vector((max(point.x for point in corners), max(point.y for point in corners), max(point.z for point in corners)))
    return {"min": vector_list(minimum), "max": vector_list(maximum), "dimensions": vector_list(maximum - minimum)}


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output .blend path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    report_path = output_path.with_suffix(".mapping.json")
    target_rig = bpy.data.objects["Target_Cat_Rig"]
    source_rig = bpy.data.objects["Animalia_Source_Rig"]
    target_mesh = bpy.data.objects["Target_Cat_Mesh"]

    start, end = expand_tail_armature(target_rig)
    weight_report = redistribute_tail_weights(target_rig, target_mesh, start, end)
    mapping = establish_mapping(target_rig, source_rig)

    mapping_text = bpy.data.texts.get("RETARGET_BONE_MAP.json") or bpy.data.texts.new("RETARGET_BONE_MAP.json")
    mapping_text.clear()
    mapping_text.write(json.dumps(ROTATION_MAP, ensure_ascii=False, indent=2))
    notes = bpy.data.texts.get("RETARGET_SETUP_NOTES")
    if notes:
        notes.write("\nTail expanded from 2 to 6 deform bones in this working copy.\n")
        notes.write("Local-space rotation constraints created from Animalia source rig to target rig.\n")

    idle_action = bpy.data.actions["Animalia_Stand_00_IP"]
    walk_action = bpy.data.actions["Animalia_Loco_Walk_IP"]
    assign_action(source_rig, idle_action)
    idle_frames = [int(idle_action.frame_range[0]), int(sum(idle_action.frame_range) / 2)]
    idle_bounds = {str(frame): evaluated_bounds(target_mesh, frame) for frame in idle_frames}
    assign_action(source_rig, walk_action)
    walk_frames = [int(walk_action.frame_range[0]), int(sum(walk_action.frame_range) / 2)]
    walk_bounds = {str(frame): evaluated_bounds(target_mesh, frame) for frame in walk_frames}
    assign_action(source_rig, idle_action)
    bpy.context.scene.frame_start = int(idle_action.frame_range[0])
    bpy.context.scene.frame_end = int(idle_action.frame_range[1])
    bpy.context.scene.frame_set(bpy.context.scene.frame_start)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path), compress=True)
    report = {
        "output": str(output_path),
        "target_bone_count": len(target_rig.data.bones),
        "tail_bones": [name for name in ROTATION_MAP if name.startswith("tripo::Tail_")],
        "tail_start": vector_list(start),
        "tail_end": vector_list(end),
        "tail_weights": weight_report,
        "mapping_count": len(mapping),
        "mapping": mapping,
        "validation_bounds": {"idle": idle_bounds, "walk": walk_bounds},
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE_BLEND={output_path}")
    print(f"WROTE_MAPPING_REPORT={report_path}")


if __name__ == "__main__":
    main()
