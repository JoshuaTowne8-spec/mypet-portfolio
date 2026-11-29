"""Prepare a viewport reference from the approved Animalia scene."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

output = Path(sys.argv[sys.argv.index("--") + 1])
scene = bpy.context.scene
rig = bpy.data.objects["Animalia_Source_Rig"]
assert rig.animation_data.action.name == "Animalia_Loco_Walk_IP"
assert len(rig.data.bones) == 105

rig.hide_viewport = False
rig.hide_set(False)
rig.show_in_front = True
rig.data.display_type = "STICK"
body = bpy.data.objects["Cat_LOD0"]
body.display_type = "SOLID"
body.show_in_front = False
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
scene.frame_set(25)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.type = "SOLID"
            view.overlay.show_overlays = True
            view.overlay.show_relationship_lines = False
            view.region_3d.view_rotation = Vector((0, 1, 0)).to_track_quat("-Z", "Y")
            view.region_3d.view_perspective = "ORTHO"
            view.region_3d.view_location = (0, 0, 0.32)
            view.region_3d.view_distance = 1.65

bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
