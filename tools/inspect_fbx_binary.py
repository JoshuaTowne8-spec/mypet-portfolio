#!/usr/bin/env python3
"""Read-only structural inspection for binary FBX files (no external packages)."""

from __future__ import annotations

import argparse
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path


class FBXError(RuntimeError):
    pass


def read_exact(f, n: int) -> bytes:
    data = f.read(n)
    if len(data) != n:
        raise FBXError(f"Unexpected EOF at {f.tell()} while reading {n} bytes")
    return data


def read_property(f):
    code = read_exact(f, 1)
    scalar = {
        b"Y": ("<h", 2), b"C": ("<?", 1), b"I": ("<i", 4),
        b"F": ("<f", 4), b"D": ("<d", 8), b"L": ("<q", 8),
    }
    if code in scalar:
        fmt, size = scalar[code]
        return struct.unpack(fmt, read_exact(f, size))[0]
    if code in (b"S", b"R"):
        size = struct.unpack("<I", read_exact(f, 4))[0]
        raw = read_exact(f, size)
        return raw.decode("utf-8", "replace") if code == b"S" else {"raw_bytes": size}
    if code in (b"f", b"d", b"l", b"i", b"b", b"c"):
        count, encoding, byte_len = struct.unpack("<III", read_exact(f, 12))
        f.seek(byte_len, 1)
        return {"array_type": code.decode(), "count": count,
                "encoding": encoding, "stored_bytes": byte_len}
    raise FBXError(f"Unknown property type {code!r} at {f.tell() - 1}")


def read_node(f, version: int, depth: int = 0):
    wide = version >= 7500
    if wide:
        end, nprops, prop_len = struct.unpack("<QQQ", read_exact(f, 24))
        null_size = 25
    else:
        end, nprops, prop_len = struct.unpack("<III", read_exact(f, 12))
        null_size = 13
    name_len = read_exact(f, 1)[0]
    if end == 0:
        return None
    name = read_exact(f, name_len).decode("utf-8", "replace")
    props_start = f.tell()
    props = [read_property(f) for _ in range(nprops)]
    expected_props_end = props_start + prop_len
    if f.tell() != expected_props_end:
        f.seek(expected_props_end)
    children = []
    while f.tell() < end - null_size:
        child = read_node(f, version, depth + 1)
        if child is None:
            break
        children.append(child)
    f.seek(end)
    return {"name": name, "props": props, "children": children}


def child(node, name):
    return [x for x in node.get("children", []) if x["name"] == name]


def clean_name(value):
    if not isinstance(value, str):
        return str(value)
    # FBX object names are commonly stored as "ActualName\x00\x01ClassName".
    # Keep the actual object name, not the trailing class label.
    if "\x00\x01" in value:
        return value.split("\x00\x01", 1)[0]
    return value.split("::")[-1]


def inspect(path: Path):
    with path.open("rb") as f:
        header = read_exact(f, 23)
        if header != b"Kaydara FBX Binary  \x00\x1a\x00":
            raise FBXError("This inspector supports binary FBX only")
        version = struct.unpack("<I", read_exact(f, 4))[0]
        roots = []
        while True:
            node = read_node(f, version)
            if node is None:
                break
            roots.append(node)

    root_map = defaultdict(list)
    for n in roots:
        root_map[n["name"]].append(n)

    objects = {}
    object_type_counts = Counter()
    object_subtype_counts = Counter()
    object_nodes = root_map.get("Objects", [{}])[0].get("children", [])
    for n in object_nodes:
        p = n["props"]
        if not p or not isinstance(p[0], int):
            continue
        oid = p[0]
        oname = clean_name(p[1]) if len(p) > 1 else ""
        subtype = clean_name(p[2]) if len(p) > 2 else ""
        objects[oid] = {"id": oid, "type": n["name"], "name": oname,
                        "subtype": subtype, "node": n}
        object_type_counts[n["name"]] += 1
        object_subtype_counts[f"{n['name']}:{subtype}"] += 1

    connections = []
    for croot in root_map.get("Connections", []):
        for n in child(croot, "C"):
            p = n["props"]
            if len(p) >= 3:
                connections.append({"kind": p[0], "child": p[1], "parent": p[2],
                                    "property": p[3] if len(p) > 3 else None})

    outgoing = defaultdict(list)
    incoming = defaultdict(list)
    for c in connections:
        outgoing[c["child"]].append(c)
        incoming[c["parent"]].append(c)

    models = [o for o in objects.values() if o["type"] == "Model"]
    bone_like = [o for o in models if o["subtype"].lower() in
                 {"limbnode", "root", "skeleton", "effector"}]
    deformers = [o for o in objects.values() if o["type"] == "Deformer"]
    skins = [o for o in deformers if o["subtype"].lower() == "skin"]
    clusters = [o for o in deformers if o["subtype"].lower() == "cluster"]

    cluster_rows = []
    skinned_bone_ids = set()
    total_weight_entries = 0
    for cl in clusters:
        idx_nodes = child(cl["node"], "Indexes")
        weight_nodes = child(cl["node"], "Weights")
        idx_count = idx_nodes[0]["props"][0].get("count", 0) if idx_nodes else 0
        weight_count = weight_nodes[0]["props"][0].get("count", 0) if weight_nodes else 0
        linked = []
        for c in incoming[cl["id"]] + outgoing[cl["id"]]:
            other = c["child"] if c["parent"] == cl["id"] else c["parent"]
            if other in objects:
                linked.append(objects[other])
                if objects[other]["type"] == "Model":
                    skinned_bone_ids.add(other)
        bone = next((x for x in linked if x["type"] == "Model"), None)
        skin = next((x for x in linked if x["type"] == "Deformer" and
                     x["subtype"].lower() == "skin"), None)
        total_weight_entries += weight_count
        cluster_rows.append({"cluster": cl["name"],
                             "bone": bone["name"] if bone else None,
                             "skin": skin["name"] if skin else None,
                             "index_count": idx_count,
                             "weight_count": weight_count})

    bone_ids = {o["id"] for o in bone_like} | skinned_bone_ids
    bone_rows = []
    for oid in sorted(bone_ids):
        o = objects.get(oid)
        if not o:
            continue
        parent_models = []
        child_models = []
        for c in outgoing[oid]:
            p = objects.get(c["parent"])
            if p and p["type"] == "Model":
                parent_models.append(p["name"])
        for c in incoming[oid]:
            ch = objects.get(c["child"])
            if ch and ch["type"] == "Model":
                child_models.append(ch["name"])
        bone_rows.append({"id": oid, "name": o["name"], "subtype": o["subtype"],
                          "parents": parent_models, "children": child_models,
                          "has_skin_cluster": oid in skinned_bone_ids})

    geometries = []
    for o in objects.values():
        if o["type"] != "Geometry":
            continue
        vertices = child(o["node"], "Vertices")
        polys = child(o["node"], "PolygonVertexIndex")
        vcount = vertices[0]["props"][0].get("count", 0) // 3 if vertices else None
        pindex_count = polys[0]["props"][0].get("count", 0) if polys else None
        geometries.append({"name": o["name"], "subtype": o["subtype"],
                           "vertex_count": vcount,
                           "polygon_index_count": pindex_count})

    action_types = {"AnimationStack", "AnimationLayer", "AnimationCurveNode", "AnimationCurve"}
    animations = [{"type": o["type"], "name": o["name"], "subtype": o["subtype"]}
                  for o in objects.values() if o["type"] in action_types]
    stacks = [a["name"] for a in animations if a["type"] == "AnimationStack"]

    names_lower = [b["name"].lower() for b in bone_rows]
    tokens = {
        "tail": [n for n in names_lower if any(k in n for k in ("tail", "尾"))],
        "spine": [n for n in names_lower if any(k in n for k in ("spine", "back", "脊"))],
        "head_neck": [n for n in names_lower if any(k in n for k in ("head", "neck", "头", "颈"))],
        "legs_paws": [n for n in names_lower if any(k in n for k in
                       ("leg", "thigh", "calf", "foot", "paw", "arm", "hand",
                        "front", "rear", "hind", "后腿", "前腿"))],
        "root_pelvis": [n for n in names_lower if any(k in n for k in
                        ("root", "pelvis", "hips", "hip", "骨盆"))],
    }
    mixamo_named = [n for n in names_lower if "mixamorig" in n]
    likely_rig = "unknown"
    if bone_rows and (len(tokens["legs_paws"]) >= 8 or len(tokens["tail"]) >= 1):
        likely_rig = "quadruped"
    elif mixamo_named:
        likely_rig = "mixamo/humanoid"
    elif bone_rows:
        likely_rig = "generic skinned skeleton"
    else:
        likely_rig = "no skeleton detected"

    return {
        "file": str(path), "fbx_version": version, "binary": True,
        "object_type_counts": dict(object_type_counts),
        "object_subtype_counts": dict(object_subtype_counts),
        "connection_count": len(connections),
        "geometry": geometries,
        "bone_count": len(bone_rows), "bones": bone_rows,
        "skin_count": len(skins), "cluster_count": len(clusters),
        "total_cluster_weight_entries": total_weight_entries,
        "clusters": cluster_rows,
        "animation_stack_count": len(stacks), "animation_stacks": stacks,
        "animation_objects": animations,
        "name_signals": tokens, "mixamo_named_bones": mixamo_named,
        "likely_rig_type": likely_rig,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fbx", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    report = inspect(args.fbx)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
