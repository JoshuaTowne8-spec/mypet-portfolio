import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector


def vector_list(value):
    return [round(float(component), 6) for component in value]


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    rig = bpy.data.objects["Target_Cat_Rig"]
    mesh = bpy.data.objects["Target_Cat_Mesh"]
    mesh_to_rig = rig.matrix_world.inverted() @ mesh.matrix_world

    group_by_index = {group.index: group.name for group in mesh.vertex_groups}
    stats = {
        bone.name: {
            "vertices": 0,
            "weight_sum": 0.0,
            "min": [float("inf")] * 3,
            "max": [float("-inf")] * 3,
            "max_weight": 0.0,
        }
        for bone in rig.data.bones
    }

    for vertex in mesh.data.vertices:
        point = mesh_to_rig @ vertex.co
        for assignment in vertex.groups:
            name = group_by_index.get(assignment.group)
            if name not in stats or assignment.weight <= 1e-6:
                continue
            item = stats[name]
            item["vertices"] += 1
            item["weight_sum"] += assignment.weight
            item["max_weight"] = max(item["max_weight"], assignment.weight)
            for axis in range(3):
                item["min"][axis] = min(item["min"][axis], point[axis])
                item["max"][axis] = max(item["max"][axis], point[axis])

    for name, item in stats.items():
        if item["vertices"] == 0:
            item["min"] = None
            item["max"] = None
        else:
            item["min"] = vector_list(item["min"])
            item["max"] = vector_list(item["max"])
        item["weight_sum"] = round(item["weight_sum"], 6)
        item["max_weight"] = round(item["max_weight"], 6)

    hierarchy = [
        {
            "name": bone.name,
            "parent": bone.parent.name if bone.parent else None,
            "head": vector_list(bone.head_local),
            "tail": vector_list(bone.tail_local),
            "weights": stats[bone.name],
        }
        for bone in rig.data.bones
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(hierarchy, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE_WEIGHT_REPORT={output_path}")


if __name__ == "__main__":
    main()
