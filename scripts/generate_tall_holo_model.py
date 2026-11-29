"""Generate a lightweight concept model for the tall 270-degree pet display.

OBJ coordinates are millimetres. GLB coordinates are metres, as required by glTF.
The model is intentionally a clean exterior concept mesh rather than an optical or
manufacturing CAD assembly.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "models" / "tall_270_interaction_concept"
SEGMENTS = 96


@dataclass
class Material:
    name: str
    color: tuple[float, float, float, float]
    metallic: float = 0.0
    roughness: float = 0.45
    emissive: tuple[float, float, float] | None = None


@dataclass
class Mesh:
    name: str
    material: str
    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]


MATERIALS = {
    "warm_white": Material("warm_white", (0.94, 0.93, 0.89, 1.0), 0.0, 0.34),
    "white_inner": Material("white_inner", (0.98, 0.98, 0.96, 1.0), 0.0, 0.42),
    "window": Material("window", (0.31, 0.35, 0.36, 0.24), 0.0, 0.12),
    "silver": Material("silver", (0.58, 0.61, 0.62, 1.0), 0.72, 0.22),
    "dark_sensor": Material("dark_sensor", (0.055, 0.06, 0.06, 1.0), 0.1, 0.25),
    "amber": Material("amber", (1.0, 0.42, 0.055, 1.0), 0.05, 0.28, (1.0, 0.19, 0.025)),
}


def add_quad(faces: list[tuple[int, int, int]], a: int, b: int, c: int, d: int) -> None:
    faces.extend(((a, b, c), (a, c, d)))


def cylinder_frustum(
    name: str,
    material: str,
    r0: float,
    r1: float,
    z0: float,
    z1: float,
    segments: int = SEGMENTS,
) -> Mesh:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for z, radius in ((z0, r0), (z1, r1)):
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            vertices.append((radius * math.cos(a), radius * math.sin(a), z))
    bottom_center = len(vertices)
    vertices.append((0.0, 0.0, z0))
    top_center = len(vertices)
    vertices.append((0.0, 0.0, z1))
    for i in range(segments):
        j = (i + 1) % segments
        add_quad(faces, i, j, segments + j, segments + i)
        faces.append((bottom_center, j, i))
        faces.append((top_center, segments + i, segments + j))
    return Mesh(name, material, vertices, faces)


def sector_shell(
    name: str,
    material: str,
    inner_r: float,
    outer_r: float,
    z0: float,
    z1: float,
    start_deg: float,
    sweep_deg: float,
    steps: int,
) -> Mesh:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for z in (z0, z1):
        for radius in (inner_r, outer_r):
            for i in range(steps + 1):
                angle = math.radians(start_deg + sweep_deg * i / steps)
                vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))

    band = steps + 1
    # Vertex rows: bottom-inner, bottom-outer, top-inner, top-outer.
    bi, bo, ti, to = 0, band, band * 2, band * 3
    for i in range(steps):
        j = i + 1
        add_quad(faces, bo + i, bo + j, to + j, to + i)  # exterior
        add_quad(faces, bi + j, bi + i, ti + i, ti + j)  # interior
        add_quad(faces, bi + i, bi + j, bo + j, bo + i)  # bottom
        add_quad(faces, ti + i, to + i, to + j, ti + j)  # top
    add_quad(faces, bi, bo, to, ti)
    end = steps
    add_quad(faces, bi + end, ti + end, to + end, bo + end)
    return Mesh(name, material, vertices, faces)


def arc_tube(
    name: str,
    material: str,
    radius: float,
    z: float,
    start_deg: float,
    sweep_deg: float,
    tube_radius: float = 1.35,
    arc_steps: int = 72,
    tube_steps: int = 8,
) -> Mesh:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for i in range(arc_steps + 1):
        angle = math.radians(start_deg + sweep_deg * i / arc_steps)
        radial = (math.cos(angle), math.sin(angle), 0.0)
        for j in range(tube_steps):
            t = 2.0 * math.pi * j / tube_steps
            rr = radius + tube_radius * math.cos(t)
            vertices.append((rr * radial[0], rr * radial[1], z + tube_radius * math.sin(t)))
    for i in range(arc_steps):
        for j in range(tube_steps):
            nj = (j + 1) % tube_steps
            a = i * tube_steps + j
            b = i * tube_steps + nj
            c = (i + 1) * tube_steps + nj
            d = (i + 1) * tube_steps + j
            add_quad(faces, a, b, c, d)
    return Mesh(name, material, vertices, faces)


def build_model() -> list[Mesh]:
    meshes = [
        # A recessed metallic foot gives the body a visually floating stance.
        cylinder_frustum("Floating_Foot", "silver", 99.0, 103.0, 0.0, 7.0),
        # Thin base and top modules maximise the usable interaction height.
        cylinder_frustum("Lower_Function_Ring", "warm_white", 111.0, 119.0, 7.0, 37.0),
        cylinder_frustum("Interior_Stage", "white_inner", 99.0, 99.0, 35.5, 39.5),
        # 270-degree curved optical/interaction panel; front is centred toward -Y.
        sector_shell("Interaction_Window_270", "window", 110.0, 113.0, 37.0, 262.0, 135.0, 270.0, 72),
        # The rear 90-degree spine conceals electronics, cooling and structural parts.
        sector_shell("Rear_Service_Spine", "warm_white", 104.0, 119.0, 37.0, 265.0, 45.0, 90.0, 32),
        cylinder_frustum("Upper_Sensor_Ring", "warm_white", 118.0, 114.0, 262.0, 280.0),
        cylinder_frustum("Top_Cap", "warm_white", 114.0, 108.0, 280.0, 292.0),
        # A restrained interaction trace makes the wraparound intent readable.
        arc_tube("Interaction_Arc", "amber", 113.8, 137.0, 150.0, 240.0),
    ]
    # Three small top sensor pucks, deliberately kept separate for easy editing.
    sensor_positions = ((-34.0, -41.0), (0.0, -49.0), (34.0, -41.0))
    for index, (x, y) in enumerate(sensor_positions, 1):
        sensor = cylinder_frustum(f"Top_Sensor_{index}", "dark_sensor", 5.0, 5.0, 292.0, 294.0, 32)
        sensor.vertices = [(vx + x, vy + y, vz) for vx, vy, vz in sensor.vertices]
        meshes.append(sensor)
    return meshes


def vertex_normals(mesh: Mesh) -> list[tuple[float, float, float]]:
    sums = [[0.0, 0.0, 0.0] for _ in mesh.vertices]
    for ia, ib, ic in mesh.faces:
        a, b, c = mesh.vertices[ia], mesh.vertices[ib], mesh.vertices[ic]
        ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        n = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        for idx in (ia, ib, ic):
            sums[idx][0] += n[0]
            sums[idx][1] += n[1]
            sums[idx][2] += n[2]
    normals = []
    for x, y, z in sums:
        length = math.sqrt(x * x + y * y + z * z) or 1.0
        normals.append((x / length, y / length, z / length))
    return normals


def export_obj(meshes: list[Mesh], path: Path) -> None:
    lines = ["# Tall 270-degree holographic pet display", "# Units: millimetres", "mtllib tall_270_interaction_concept.mtl"]
    vertex_offset = 1
    normal_offset = 1
    for mesh in meshes:
        normals = vertex_normals(mesh)
        lines.extend((f"o {mesh.name}", f"usemtl {mesh.material}"))
        lines.extend(f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in mesh.vertices)
        lines.extend(f"vn {x:.6f} {y:.6f} {z:.6f}" for x, y, z in normals)
        for a, b, c in mesh.faces:
            av, bv, cv = a + vertex_offset, b + vertex_offset, c + vertex_offset
            an, bn, cn = a + normal_offset, b + normal_offset, c + normal_offset
            lines.append(f"f {av}//{an} {bv}//{bn} {cv}//{cn}")
        vertex_offset += len(mesh.vertices)
        normal_offset += len(normals)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_mtl(path: Path) -> None:
    lines = ["# Concept materials"]
    for material in MATERIALS.values():
        r, g, b, a = material.color
        lines.extend(
            (
                f"newmtl {material.name}",
                f"Kd {r:.5f} {g:.5f} {b:.5f}",
                f"Ks {material.metallic:.5f} {material.metallic:.5f} {material.metallic:.5f}",
                f"Ns {max(5.0, 500.0 * (1.0 - material.roughness)):.2f}",
                f"d {a:.5f}",
                "illum 2",
                "",
            )
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def export_glb(meshes: list[Mesh], path: Path) -> None:
    binary = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    gltf_meshes: list[dict] = []

    def align4() -> None:
        while len(binary) % 4:
            binary.append(0)

    def add_view(data: bytes, target: int) -> int:
        align4()
        offset = len(binary)
        binary.extend(data)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        return len(buffer_views) - 1

    gltf_materials = []
    material_index = {name: i for i, name in enumerate(MATERIALS)}
    for material in MATERIALS.values():
        r, g, b, a = material.color
        entry = {
            "name": material.name,
            "pbrMetallicRoughness": {
                "baseColorFactor": [r, g, b, a],
                "metallicFactor": material.metallic,
                "roughnessFactor": material.roughness,
            },
            "doubleSided": True,
        }
        if a < 1.0:
            entry["alphaMode"] = "BLEND"
        if material.emissive:
            entry["emissiveFactor"] = list(material.emissive)
        gltf_materials.append(entry)

    for mesh in meshes:
        normals = vertex_normals(mesh)
        # glTF uses metres.
        positions = [(x * 0.001, y * 0.001, z * 0.001) for x, y, z in mesh.vertices]
        position_bytes = b"".join(struct.pack("<3f", *v) for v in positions)
        normal_bytes = b"".join(struct.pack("<3f", *n) for n in normals)
        max_index = len(mesh.vertices) - 1
        index_component = 5123 if max_index < 65535 else 5125
        index_format = "<H" if index_component == 5123 else "<I"
        indices = [index for face in mesh.faces for index in face]
        index_bytes = b"".join(struct.pack(index_format, index) for index in indices)

        position_view = add_view(position_bytes, 34962)
        normal_view = add_view(normal_bytes, 34962)
        index_view = add_view(index_bytes, 34963)
        mins = [min(v[i] for v in positions) for i in range(3)]
        maxs = [max(v[i] for v in positions) for i in range(3)]
        position_accessor = len(accessors)
        accessors.append({"bufferView": position_view, "componentType": 5126, "count": len(positions), "type": "VEC3", "min": mins, "max": maxs})
        normal_accessor = len(accessors)
        accessors.append({"bufferView": normal_view, "componentType": 5126, "count": len(normals), "type": "VEC3"})
        index_accessor = len(accessors)
        accessors.append({"bufferView": index_view, "componentType": index_component, "count": len(indices), "type": "SCALAR"})
        gltf_meshes.append(
            {
                "name": mesh.name,
                "primitives": [
                    {
                        "attributes": {"POSITION": position_accessor, "NORMAL": normal_accessor},
                        "indices": index_accessor,
                        "material": material_index[mesh.material],
                    }
                ],
            }
        )

    align4()
    gltf = {
        "asset": {"version": "2.0", "generator": "Codex parametric concept modeller"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(meshes)))}],
        "nodes": [{"name": mesh.name, "mesh": i} for i, mesh in enumerate(meshes)],
        "meshes": gltf_meshes,
        "materials": gltf_materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(binary)}],
        "extras": {
            "conceptDimensionsMM": {"diameter": 240, "height": 294},
            "interactionArcDegrees": 270,
            "note": "Exterior concept mesh; not production optical CAD.",
        },
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4:
        json_bytes += b" "
    while len(binary) % 4:
        binary.append(0)
    total_length = 12 + 8 + len(json_bytes) + 8 + len(binary)
    with path.open("wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, total_length))
        file.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        file.write(json_bytes)
        file.write(struct.pack("<I4s", len(binary), b"BIN\x00"))
        file.write(binary)


def export_stl(meshes: list[Mesh], path: Path) -> None:
    with path.open("wb") as file:
        header = b"Tall 270-degree holographic pet display concept"
        file.write(header.ljust(80, b"\x00"))
        triangle_count = sum(len(mesh.faces) for mesh in meshes)
        file.write(struct.pack("<I", triangle_count))
        for mesh in meshes:
            for ia, ib, ic in mesh.faces:
                a, b, c = mesh.vertices[ia], mesh.vertices[ib], mesh.vertices[ic]
                ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
                n = (
                    ab[1] * ac[2] - ab[2] * ac[1],
                    ab[2] * ac[0] - ab[0] * ac[2],
                    ab[0] * ac[1] - ab[1] * ac[0],
                )
                length = math.sqrt(sum(v * v for v in n)) or 1.0
                normal = tuple(v / length for v in n)
                file.write(struct.pack("<12fH", *(normal + a + b + c), 0))


def render_preview(meshes: list[Mesh], path: Path) -> None:
    width, height = 1600, 1200
    image = Image.new("RGB", (width, height), (205, 205, 202))
    draw = ImageDraw.Draw(image, "RGBA")
    draw.ellipse((395, 925, 1270, 1080), fill=(54, 57, 58, 28))

    camera = (430.0, -520.0, 360.0)
    target = (0.0, 0.0, 145.0)

    def norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
        length = math.sqrt(sum(x * x for x in v)) or 1.0
        return tuple(x / length for x in v)

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    forward = norm(tuple(target[i] - camera[i] for i in range(3)))
    right = norm(cross(forward, (0.0, 0.0, 1.0)))
    up = cross(right, forward)

    def project(p):
        rel = tuple(p[i] - target[i] for i in range(3))
        return (sum(rel[i] * right[i] for i in range(3)), sum(rel[i] * up[i] for i in range(3)), sum((p[i] - camera[i]) * forward[i] for i in range(3)))

    projected = [project(v) for mesh in meshes for v in mesh.vertices]
    min_x = min(p[0] for p in projected)
    max_x = max(p[0] for p in projected)
    min_y = min(p[1] for p in projected)
    max_y = max(p[1] for p in projected)
    scale = min(990.0 / (max_x - min_x), 940.0 / (max_y - min_y))
    center_x = width / 2.0 - scale * (min_x + max_x) / 2.0
    center_y = height / 2.0 + 20.0 + scale * (min_y + max_y) / 2.0
    light = norm((-0.6, -0.7, 1.0))
    triangles = []
    for mesh in meshes:
        material = MATERIALS[mesh.material]
        for face in mesh.faces:
            pts3 = [mesh.vertices[i] for i in face]
            view = [project(p) for p in pts3]
            depth = sum(v[2] for v in view) / 3.0
            ab = tuple(pts3[1][i] - pts3[0][i] for i in range(3))
            ac = tuple(pts3[2][i] - pts3[0][i] for i in range(3))
            normal = norm(cross(ab, ac))
            shade = 0.58 + 0.42 * abs(sum(normal[i] * light[i] for i in range(3)))
            r, g, b, a = material.color
            color = (int(255 * r * shade), int(255 * g * shade), int(255 * b * shade), int(255 * a))
            pts2 = [(center_x + scale * p[0], center_y - scale * p[1]) for p in view]
            triangles.append((depth, pts2, color, mesh.material))
    for _, points, color, material in sorted(triangles, key=lambda item: item[0], reverse=True):
        draw.polygon(points, fill=color)
        if material != "window":
            draw.line(points + [points[0]], fill=(30, 33, 34, 15), width=1)

    # Presentation frame and concise dimensional callouts.
    draw.rounded_rectangle((35, 35, width - 35, height - 35), radius=26, outline=(45, 48, 49, 45), width=2)
    draw.text((74, 72), "TALL 270 INTERACTION CONCEPT", fill=(35, 37, 38, 220))
    draw.text((74, 104), "240 mm DIA  /  294 mm H  /  CONCEPT MESH", fill=(65, 67, 67, 190))
    draw.line((1295, 218, 1295, 966), fill=(40, 42, 43, 150), width=2)
    draw.line((1278, 218, 1312, 218), fill=(40, 42, 43, 150), width=2)
    draw.line((1278, 966, 1312, 966), fill=(40, 42, 43, 150), width=2)
    draw.text((1320, 577), "294 mm", fill=(40, 42, 43, 190))
    image.save(path, quality=95)


def write_readme(path: Path) -> None:
    path.write_text(
        """# Tall 270° interaction concept model

- Overall size: approximately 240 mm diameter × 294 mm high.
- Coordinate system: Z-up. The front of the product points toward negative Y.
- OBJ dimensions are millimetres; GLB dimensions are metres; STL dimensions are millimetres.
- Main editable parts: lower function ring, 270° interaction window, rear service spine,
  upper sensor ring, top cap, interior stage, floating foot and three sensor pucks.
- This is an exterior proportion model only. Optical angles, wall thicknesses, fasteners,
  vents, cables, draft angles and production tolerances still require engineering development.
""",
        encoding="utf-8",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meshes = build_model()
    export_obj(meshes, OUT / "tall_270_interaction_concept.obj")
    export_mtl(OUT / "tall_270_interaction_concept.mtl")
    export_glb(meshes, OUT / "tall_270_interaction_concept.glb")
    export_stl(meshes, OUT / "tall_270_interaction_concept.stl")
    render_preview(meshes, OUT / "tall_270_interaction_preview.png")
    write_readme(OUT / "README.md")
    print(f"Generated {len(meshes)} component meshes in {OUT}")
    for file in sorted(OUT.iterdir()):
        print(f"- {file.name}: {file.stat().st_size} bytes")


if __name__ == "__main__":
    main()
