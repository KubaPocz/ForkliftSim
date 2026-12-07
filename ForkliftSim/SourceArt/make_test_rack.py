# Blender script: builds a 2-bay, 3-level test pallet rack with SOCKET_ empties
# and exports it to FBX for Unreal. Run:
#   blender --background --python make_test_rack.py
# Units: metres in Blender (= 100 cm in Unreal). Rack front faces -X
# (the forklift drives in along +X), pallets are 0.8 m deep (X), 1.2 m wide (Y).
import bpy, os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0

def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    return m

M_UP = mat("M_RackUpright", (0.05, 0.18, 0.55))
M_BEAM = mat("M_RackBeam", (0.95, 0.40, 0.03))

parts = []
def box(name, cx, cy, cz, sx, sy, sz, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sy, sz)
    o.data.materials.append(material)
    parts.append(o)

DEPTH = 0.80          # front x=0 .. back x=0.8
BAY = 1.50            # bay width along Y
BAYS = 2
LEVELS = [0.0, 1.40, 2.80]   # top surface heights of each level (0 = floor)
HEIGHT = 3.40
UP = 0.08             # upright section
BEAM_W, BEAM_H = 0.10, 0.12

y0 = -BAY * BAYS / 2
# uprights
for i in range(BAYS + 1):
    y = y0 + i * BAY
    for x in (UP / 2, DEPTH - UP / 2):
        box(f"Upright_{i}_{x:.2f}", x, y, HEIGHT / 2, UP, UP, HEIGHT, M_UP)
# beams (front + back) for raised levels
for lvl, z in enumerate(LEVELS):
    if z <= 0:
        continue
    for x in (BEAM_W / 2, DEPTH - BEAM_W / 2):
        box(f"Beam_{lvl}_{x:.2f}", x, 0, z - BEAM_H / 2, BEAM_W, BAY * BAYS + UP, BEAM_H, M_BEAM)

# join into one mesh
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
rack = bpy.context.active_object
rack.name = "SM_TestRack"
rack.data.name = "SM_TestRack"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)  # origin at world 0 so sockets line up

# sockets: one per bay per level, at the pallet's bottom-centre
n = 0
for lvl, z in enumerate(LEVELS):
    for b in range(BAYS):
        n += 1
        e = bpy.data.objects.new(f"SOCKET_Slot_{lvl}_{b}", None)
        e.empty_display_type = 'ARROWS'
        e.empty_display_size = 0.3
        e.location = (DEPTH / 2, y0 + BAY * (b + 0.5), z)
        scene.collection.objects.link(e)
        e.parent = rack

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "TestRack.blend"))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT_DIR, "SM_TestRack.fbx"),
    use_selection=True,
    apply_unit_scale=True,
    bake_space_transform=True,   # keeps SOCKET_ empties un-rotated in Unreal
    apply_scale_options='FBX_SCALE_NONE',
    object_types={'MESH', 'EMPTY'},
    mesh_smooth_type='FACE',
    add_leaf_bones=False,
    bake_anim=False,
)
print("RACK EXPORTED", n, "slots")




