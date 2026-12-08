# Prepares the hand-made models from the artist's .blend for Unreal.
# Never touches the source file: it saves a game copy and FBX exports next to this script.
#   blender -b "<source.blend>" --python prepare_models.py
#
# Conventions used by the game (see Content/Blueprints):
#   * metres in Blender (UE imports as cm), Z up, forward = +X
#   * rack front faces -X, rack depth along X, origin = bottom centre of the footprint
#   * SOCKET_SlotNX empties = pallet bottom-centre on a beam (N = level 1..5, X = bay A/B)
#   * UCX_<mesh>_NN boxes = simple collision for the rack
#   * forklift parts share one pivot (ground under the truck), so in UE every part
#     sits at relative 0,0,0 and the lift only moves MastInner / Forks along Z
#   * pallets: origin bottom-centre, long side along +X (the forks slide in along X)
import bpy, bmesh, os, math
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Export")
MAST_EXTRA = 0.30          # metres added to both mast rails so the forks reach level 4
TINE_Y = 0.1885            # tine centre |y| = middle of the pallet fork pocket
TINE_W = 0.10              # tine width (was 0.114)
ROT90 = Matrix.Rotation(math.radians(90), 4, 'Z')
os.makedirs(os.path.join(OUT, "Pallets"), exist_ok=True)


def single_user(o):
    if o.data and o.data.users > 1:
        o.data = o.data.copy()


def bake(o, m):
    """Bake matrix m into the mesh and leave the object at identity, unparented."""
    single_user(o)
    o.parent = None
    o.data.transform(m)
    o.matrix_world = Matrix.Identity(4)


def world_bb(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def islands_bb(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop(); comp.append(a.co.copy())
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
        out.append((Vector([min(p[i] for p in comp) for i in range(3)]), Vector([max(p[i] for p in comp) for i in range(3)])))
    bm.free()
    return out


def add_box(name, mn, mx):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(mn + mx) / 2)
    b = bpy.context.active_object
    b.name = b.data.name = name
    b.scale = mx - mn
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)   # UE ignores UCX node transforms
    b.display_type = 'WIRE'
    b.hide_render = True
    return b


report = []
objs = bpy.data.objects

# ---------------------------------------------------------------- cleanup
for n in ("Plane", "Cube.003"):
    if n in objs:
        bpy.data.objects.remove(objs[n], do_unlink=True)
for m in bpy.data.materials:
    if not m.name.startswith("M_"):
        m.name = "M_" + m.name

# ---------------------------------------------------------------- rack
rack = objs["Regał"]
slots = [c for c in rack.children if c.type == 'EMPTY']
rmn, rmx = world_bb(rack)
pivot = Vector(((rmn.x + rmx.x) / 2, (rmn.y + rmx.y) / 2, 0.0))
T_rack = ROT90 @ Matrix.Translation(-pivot)      # front (+Y in the source) -> -X
slot_pos = {s.name: T_rack @ s.matrix_world.translation for s in slots}
bake(rack, T_rack @ rack.matrix_world)
rack.name = rack.data.name = "SM_Rack"
for s in slots:
    s.parent = None
    s.matrix_world = Matrix.Translation(slot_pos[s.name])   # no rotation: pallet long side stays on X
    s.parent = rack
    s.matrix_parent_inverse = Matrix.Identity(4)
    s.name = "SOCKET_" + s.name                              # Slot1A -> SOCKET_Slot1A (UE keeps "Slot1A")
    s.empty_display_type = 'ARROWS'
    s.empty_display_size = 0.3
ucx = []
for i, (mn, mx) in enumerate(sorted(islands_bb(rack), key=lambda b: (b[0].z, b[0].x, b[0].y))):
    ucx.append(add_box("UCX_SM_Rack_%02d" % i, mn, mx))
rmn, rmx = world_bb(rack)
report.append("SM_Rack size %.2f x %.2f x %.2f m, %d sockets, %d UCX boxes" % (*(rmx - rmn), len(slots), len(ucx)))
for s in sorted(rack.children, key=lambda x: x.name):
    p = s.matrix_world.translation
    report.append("  %s at (%.3f, %.3f, %.3f)" % (s.name, p.x, p.y, p.z))

# ---------------------------------------------------------------- forklift
body = objs["Forklift"]
parts = {"Forklift": "SM_Forklift_Body", "szyna1": "SM_Forklift_MastOuter",
         "szyna2": "SM_Forklift_MastInner", "widły": "SM_Forklift_Forks"}
root = body.matrix_world.translation.copy()
root.z = 0.0
mats = {n: objs[n].matrix_world.copy() for n in parts}
for n, new in parts.items():
    o = objs[n]
    bake(o, Matrix.Translation(-root) @ mats[n])
    o.name = o.data.name = new
for n in ("SM_Forklift_MastOuter", "SM_Forklift_MastInner"):
    o = objs[n]
    zs = [v.co.z for v in o.data.vertices]
    mid = (min(zs) + max(zs)) / 2
    for v in o.data.vertices:
        if v.co.z > mid:
            v.co.z += MAST_EXTRA
# Tines: centre each one in its pallet pocket (pockets span |y| 0.063..0.314, centre 0.1885)
# and slim it to 10 cm, so there are ~7.5 cm of play on both sides when driving in.
for v in objs["SM_Forklift_Forks"].data.vertices:
    ay = abs(v.co.y)
    if v.co.x > 0.94 and 0.08 < ay < 0.21:
        v.co.y = math.copysign(TINE_Y + (ay - 0.144) * TINE_W / 0.114, v.co.y)

# Rear (steering) wheels are loose islands in the body: split them off, pivot at the wheel centre.
fl_body = objs["SM_Forklift_Body"]
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = fl_body
fl_body.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_edit_mesh(fl_body.data)
for v in bm.verts:
    v.select = False
seen = set()
for v in bm.verts:
    if v.index in seen:
        continue
    stack, comp = [v], []
    seen.add(v.index)
    while stack:
        a = stack.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen:
                seen.add(b.index); stack.append(b)
    if len(comp) < 200 and max(p.co.z for p in comp) < 0.34 and min(p.co.x for p in comp) < -0.4:
        for p in comp:
            p.select = True
bm.select_flush(True)
bmesh.update_edit_mesh(fl_body.data)
bpy.ops.mesh.separate(type='SELECTED')
bpy.ops.object.mode_set(mode='OBJECT')
wheels = [o for o in bpy.context.selected_objects if o != fl_body][0]
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = wheels
wheels.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')
wheel_parts = []
for w in list(bpy.context.selected_objects):
    mn, mx = world_bb(w)
    c = (mn + mx) / 2
    w.data.transform(Matrix.Translation(-c))
    w.location = c
    w.name = w.data.name = "SM_Forklift_WheelRL" if c.y > 0 else "SM_Forklift_WheelRR"   # Blender +Y = left
    wheel_parts.append(w.name)
    report.append("%s centre (%.3f, %.3f, %.3f) m in Blender, UE y is flipped" % (w.name, c.x, c.y, c.z))

for n in list(parts.values()):
    mn, mx = world_bb(objs[n])
    report.append("%s x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f" % (n, mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
parts.update({w: w for w in wheel_parts})

# ---------------------------------------------------------------- pallets
pallets = sorted([o for o in objs if o.name.startswith("Paleta")], key=lambda o: o.name)
for k, o in enumerate(pallets):
    mn, mx = world_bb(o)
    c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bake(o, ROT90 @ Matrix.Translation(-c) @ o.matrix_world)
    o.name = o.data.name = "SM_Pallet_" + o.name[len("Paleta"):]
    o.location = (-6.0 + (k % 12) * 1.6, 6.0 + (k // 12) * 1.2, 0.0)   # lay out for viewing only
def fix_inverted_islands(o):
    """Flip every closed part whose faces point inwards (negative signed volume)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen, flipped = set(), 0
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, isl = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); stack.append(g)
        vol = 0.0
        for f in isl:
            vs = [v.co for v in f.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=isl); flipped += 1
    bm.to_mesh(o.data); o.data.update(); bm.free()
    return flipped


for o in pallets:
    n = fix_inverted_islands(o)
    if n:
        report.append("%s: flipped %d inside-out parts" % (o.name, n))
mn, mx = world_bb(pallets[0])
report.append("%d pallets, footprint %.3f x %.3f m (X = fork direction)" % (len(pallets), mx.x - mn.x, mx.y - mn.y))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ForkliftSim_Models.blend"), copy=True)


# ---------------------------------------------------------------- export
def export(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    saved = {}
    for o in objects:
        if o.parent is None:
            saved[o.name] = o.location.copy()
            o.location = (0, 0, 0)
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             bake_space_transform=True, apply_scale_options='FBX_SCALE_NONE',
                             object_types={'MESH', 'EMPTY'}, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_anim=False)
    for n, loc in saved.items():
        objs[n].location = loc


export(os.path.join(OUT, "SM_Rack.fbx"), [rack] + list(rack.children) + ucx)
for n in parts.values():
    export(os.path.join(OUT, n + ".fbx"), [objs[n]])
for o in pallets:
    export(os.path.join(OUT, "Pallets", o.name + ".fbx"), [o])

with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(report) + "\n")
print("\n".join(report))
print("PREPARE DONE")
