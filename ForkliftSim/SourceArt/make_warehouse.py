# Builds the warehouse level geometry for ForkliftSim and exports FBX for UE.
# Run:  blender.exe -b --factory-startup --python make_warehouse.py
# All coordinates below are written in UE space (cm, X forward, Y right, Z up);
# they are converted to Blender metres (x, -y, z)/100 when the mesh is built.
import bpy, bmesh, math, os, json, random
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Export", "Warehouse")
LAYOUT = os.path.normpath(os.path.join(HERE, "..", "Saved", "warehouse_layout.json"))
os.makedirs(OUT, exist_ok=True)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)

# ------------------------------------------------------------------ layout (UE cm)
W, L, H = 3600.0, 5000.0, 900.0         # interior: X 0..W, Y 0..L, walls up to H
WT = 30.0                                # wall thickness
RACK_D, RACK_W = 114.0, 245.0
RACK_Y0, RACK_N = 1500.0, 12
# (x centre, yaw)  yaw 0 = rack front faces -X
ROWS = [(77.0, 180), (691.0, 0), (815.0, 180), (1429.0, 0), (1553.0, 180), (2167.0, 0)]
AISLES = [(134.0, 634.0), (872.0, 1372.0), (1610.0, 2110.0)]
GATE_W, GATE_H = 330.0, 360.0
MAIN_GATE_X = 1122.0
DECOR_GATES = [384.0, 1860.0]
TR_IN_W, TR_IN_H, TR_LEN = 280.0, 340.0, 850.0     # trailer interior
TR_T = 10.0
TR_Y0 = -WT                                       # trailer rear opening (at outer wall face)
TR_Y1 = TR_Y0 - TR_LEN                            # trailer front wall (inner face)
YARD_Z = -130.0

COLORS = {
    "MW_Concrete": (0.42, 0.42, 0.40), "MW_FloorDark": (0.30, 0.30, 0.29),
    "MW_WallPanel": (0.78, 0.80, 0.82), "MW_WallBase": (0.22, 0.26, 0.30),
    "MW_Roof": (0.55, 0.57, 0.60), "MW_Steel": (0.50, 0.52, 0.55),
    "MW_DarkGrey": (0.10, 0.10, 0.11), "MW_Yellow": (0.95, 0.70, 0.05),
    "MW_Black": (0.03, 0.03, 0.03), "MW_Green": (0.10, 0.55, 0.20),
    "MW_Wood": (0.55, 0.38, 0.20), "MW_Cardboard": (0.62, 0.45, 0.26),
    "MW_Orange": (0.95, 0.35, 0.05), "MW_Blue": (0.08, 0.25, 0.65),
    "MW_Glass": (0.55, 0.70, 0.80), "MW_White": (0.92, 0.92, 0.92),
    "MW_Lamp": (1.0, 0.97, 0.88), "MW_Red": (0.75, 0.06, 0.05),
    "MW_Asphalt": (0.12, 0.12, 0.13), "MW_Rubber": (0.04, 0.04, 0.04),
    "MW_Wrap": (0.80, 0.85, 0.88), "MW_TruckRed": (0.60, 0.05, 0.06),
}
ZF = []
MATS = {}
for n, c in COLORS.items():
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1.0)
    m.diffuse_color = (*c, 1.0)
    MATS[n] = m


class Asset:
    """Mesh built from boxes/cylinders given in UE cm. Optional UCX boxes."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.ucx = []
        self.aabbs = []

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _place(self, verts, mat, center, yaw):
        mi = self._mi(mat)
        m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def box(self, center, size, mat, yaw=0.0, ucx=False):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        bmesh.ops.scale(self.bm, vec=Vector(size), verts=r["verts"])
        self._place(r["verts"], mat, center, yaw)
        if abs(yaw) % 90 < 1e-6:
            sz = list(size) if abs(yaw) % 180 < 1e-6 else [size[1], size[0], size[2]]
            self.aabbs.append(([center[i] - sz[i] / 2 for i in range(3)], [center[i] + sz[i] / 2 for i in range(3)]))
        if ucx:
            self.ucx_box(center, size, yaw)

    def mm(self, mn, mx, mat, ucx=False):
        c = [(a + b) / 2 for a, b in zip(mn, mx)]
        s = [abs(b - a) for a, b in zip(mn, mx)]
        self.box(c, s, mat, 0.0, ucx)

    def cyl(self, center, radius, depth, mat, axis='Z', seg=16, yaw=0.0, r2=None):
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=radius,
                                  radius2=radius if r2 is None else r2, depth=depth)
        if axis == 'X':
            bmesh.ops.rotate(self.bm, matrix=Matrix.Rotation(math.pi / 2, 4, 'Y'), verts=r["verts"])
        elif axis == 'Y':
            bmesh.ops.rotate(self.bm, matrix=Matrix.Rotation(math.pi / 2, 4, 'X'), verts=r["verts"])
        self._place(r["verts"], mat, center, yaw)

    def ucx_box(self, center, size, yaw=0.0):
        self.ucx.append((tuple(center), tuple(size), yaw))

    def ucx_mm(self, mn, mx):
        self.ucx_box([(a + b) / 2 for a, b in zip(mn, mx)], [abs(b - a) for a, b in zip(mn, mx)])

    def zfight_report(self):
        """Same-facing coplanar faces of two boxes that overlap in area -> z-fighting."""
        groups = {}
        for bi, (mn, mx) in enumerate(self.aabbs):
            for ax in range(3):
                for d, c in ((-1, mn[ax]), (1, mx[ax])):
                    o = [i for i in range(3) if i != ax]
                    groups.setdefault((ax, d, round(c * 10)), []).append((bi, mn[o[0]], mx[o[0]], mn[o[1]], mx[o[1]]))
        hits = []
        for k, fs in groups.items():
            if len(fs) < 2:
                continue
            fs.sort(key=lambda f: f[1])
            for i in range(len(fs)):
                for j in range(i + 1, len(fs)):
                    a, b = fs[i], fs[j]
                    if b[1] >= a[2] - 0.01:
                        break
                    if min(a[4], b[4]) - max(a[3], b[3]) > 0.01 and min(a[2], b[2]) - max(a[1], b[1]) > 0.01:
                        ax, d, c = k
                        o = [i for i in range(3) if i != ax]
                        pt = [0.0, 0.0, 0.0]
                        pt[ax] = c / 10.0 + d * 0.05
                        pt[o[0]] = (max(a[1], b[1]) + min(a[2], b[2])) / 2
                        pt[o[1]] = (max(a[3], b[3]) + min(a[4], b[4])) / 2
                        if not self._hidden(pt):
                            hits.append((k, [round(v, 1) for v in pt], self.aabbs[a[0]], self.aabbs[b[0]]))
        return hits

    def _hidden(self, pt):
        if pt[2] < 0 and self.name != "SM_WH_Trailer":
            return True
        if self.name in ("SM_WH_Building", "SM_WH_Props") and (pt[0] > W or pt[1] > L or (pt[0] < 0 and pt[1] > 0) or (pt[1] < 0 and pt[2] > 0 and 0 < pt[0] < W)):
            return True
        for mn, mx in self.aabbs:
            if all(mn[i] < pt[i] < mx[i] for i in range(3)):
                return True
        return False

    def build(self):
        ZF.extend((self.name,) + h for h in self.zfight_report())
        conv = Matrix.Diagonal((0.01, -0.01, 0.01, 1.0))
        bmesh.ops.transform(self.bm, matrix=conv, verts=self.bm.verts)
        bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces)      # mirror flips winding
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(MATS[m])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        objs = [ob]
        for i, (c, s, yaw) in enumerate(self.ucx):
            bm = bmesh.new()
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=Vector(s), verts=r["verts"])
            m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
            bmesh.ops.transform(bm, matrix=conv @ m, verts=bm.verts)
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            n = "UCX_%s_%02d" % (self.name, i)
            cme = bpy.data.meshes.new(n)
            bm.to_mesh(cme)
            bm.free()
            co = bpy.data.objects.new(n, cme)
            co.display_type = 'WIRE'
            bpy.context.scene.collection.objects.link(co)
            objs.append(co)
        return objs


# ------------------------------------------------------------------ small builders
def pallet(a, x, y, z, yaw=0.0):
    """Simple wooden euro pallet 120x80x14.4, bottom at z."""
    for dy in (-34.0, 0.0, 34.0):
        a.box(rot(x, y, 0, dy, yaw) + [z + 1.1], (120, 12, 2.2), "MW_Wood", yaw)
        for dx in (-50.0, 0.0, 50.0):
            a.box(rot(x, y, dx, dy, yaw) + [z + 6.0], (13.4, 11.4, 7.8), "MW_Wood", yaw)
    for dx in (-50.0, 0.0, 50.0):
        a.box(rot(x, y, dx, 0, yaw) + [z + 11.0], (14, 80, 2.2), "MW_Wood", yaw)
    for dy in (-34.0, -17.0, 0.0, 17.0, 34.0):
        a.box(rot(x, y, 0, dy, yaw) + [z + 13.3], (120, 10, 2.2), "MW_Wood", yaw)
    return z + 14.4


def rot(x, y, dx, dy, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [x + dx * c - dy * s, y + dx * s + dy * c]


def carton_stack(a, x, y, z, yaw, layers, sizes=(40, 30, 30), wrap=False):
    sx, sy, sz = sizes
    nx, ny = int(118 // sx), int(78 // sy)
    for k in range(layers):
        for i in range(nx):
            for j in range(ny):
                if k == layers - 1 and random.random() < 0.25:
                    continue
                dx = -((nx - 1) * sx) / 2 + i * sx
                dy = -((ny - 1) * sy) / 2 + j * sy
                a.box(rot(x, y, dx, dy, yaw) + [z + sz * k + sz / 2], (sx - 1.0, sy - 1.0, sz - 0.5),
                      "MW_Cardboard", yaw)
    top = z + sz * layers
    if wrap:
        a.box(rot(x, y, 0, 0, yaw) + [z + (top - z) / 2], (nx * sx + 2, ny * sy + 2, top - z + 1), "MW_Wrap", yaw)
    return top


def loaded_pallet(a, x, y, yaw, layers, ucx=True, sizes=(40, 30, 30), wrap=False, z0=0.0):
    t = pallet(a, x, y, z0, yaw)
    top = carton_stack(a, x, y, t, yaw, layers, sizes, wrap)
    if ucx:
        a.ucx_box(rot(x, y, 0, 0, yaw) + [top / 2], (122, 82, top), yaw)


def fire_ext(a, x, y, z):
    a.cyl((x, y, z + 25), 8, 50, "MW_Red", seg=12)
    a.cyl((x, y, z + 54), 3, 8, "MW_Black", seg=8)


# ================================================================== BUILDING
b = Asset("SM_WH_Building")
# floor slab + plinth + yard
b.mm((-WT, -WT, -20), (W + WT, L + WT, 0), "MW_Concrete", ucx=True)
b.mm((-WT - 20, -WT - 20, YARD_Z), (W + WT + 20, L + WT + 20, -20), "MW_FloorDark")
b.mm((-3000, -3500, YARD_Z - 20), (W + 3000, L + 3000, YARD_Z), "MW_Asphalt", ucx=True)
# yard markings (truck bays)
for gx in [MAIN_GATE_X] + DECOR_GATES:
    for side in (-1, 1):
        b.mm((gx + side * 230 - 6, -2400, YARD_Z), (gx + side * 230 + 6, -WT - 40, YARD_Z + 0.6), "MW_White")

# walls (lower dark band + upper panel), with main gate opening
def wall_x(x0, x1, y0, y1, z0=0.0, z1=H, ucx=True):
    zb = min(max(120.0, z0), z1)
    if zb > z0:
        b.mm((x0, y0, z0), (x1, y1, zb), "MW_WallBase")
    if z1 > zb:
        b.mm((x0, y0, zb), (x1, y1, z1), "MW_WallPanel")
    if ucx:
        b.ucx_mm((x0, y0, z0), (x1, y1, z1))

wall_x(-WT, 0, -WT, L + WT)                     # west
wall_x(W, W + WT, -WT, L + WT)                  # east
wall_x(0, W, L, L + WT)                         # north
g0, g1 = MAIN_GATE_X - GATE_W / 2, MAIN_GATE_X + GATE_W / 2
wall_x(0, g0, -WT, 0)                           # south, left of gate
wall_x(g1, W, -WT, 0)                           # south, right of gate
wall_x(g0, g1, -WT, 0, GATE_H, H)               # lintel above gate
# gate frames (yellow/black jambs) + bumpers
for gx in [MAIN_GATE_X] + DECOR_GATES:
    a0, a1 = gx - GATE_W / 2, gx + GATE_W / 2
    for jx in (a0 - 12, a1 + 12):
        b.box((jx, 6, GATE_H / 2), (24, 12, GATE_H), "MW_Yellow")
        for k in range(6):
            b.box((jx, 12.4, 30 + k * 60), (24.4, 1, 20), "MW_Black")
    b.box((gx, 6, GATE_H + 10), (GATE_W + 48, 12, 20), "MW_Yellow")
    for bx in (a0 + 20, a1 - 20):
        b.box((bx, -WT - 8, -30), (25, 16, 40), "MW_Rubber")
    if gx != MAIN_GATE_X:
        # closed sectional doors (decorative) on the inner wall face
        for k in range(8):
            b.box((gx, 2.5, k * 45 + 22.5), (GATE_W, 5, 43), "MW_Steel")
            b.box((gx, 5.2, k * 45 + 44), (GATE_W, 0.6, 2), "MW_DarkGrey")
        b.box((gx, 5.5, 100), (60, 3, 6), "MW_DarkGrey")
        # outside: closed door too
        for k in range(8):
            b.box((gx, -WT - 2.5, k * 45 + 22.5), (GATE_W, 5, 43), "MW_Steel")
# main gate: door rail guides on the inner face
b.box((MAIN_GATE_X, 14, GATE_H + 395), (GATE_W + 40, 28, 30), "MW_DarkGrey")   # roller housing
# dock leveller plate in the opening (flush, decorative)
b.mm((g0 + 1, -WT + 1, -0.2), (g1 - 1, -1, 0.4), "MW_Steel")
for k in range(10):
    b.mm((g0 + 10, -WT + 2 + k * 2.8, 0.4), (g1 - 10, -WT + 3 + k * 2.8, 0.7), "MW_DarkGrey")

# pillars along the walls
for x in range(600, int(W), 600):
    for (y0, y1) in ((0, 40), (L - 40, L)):
        if abs(x - MAIN_GATE_X) < 260 or any(abs(x - g) < 260 for g in DECOR_GATES):
            continue
        b.mm((x - 20, y0, 0), (x + 20, y1, H - 40), "MW_Steel")
        b.mm((x - 22, y0 - (2 if y0 > 0 else 0), 0), (x + 22, y1 + (2 if y0 == 0 else 0), 120), "MW_Yellow")
for y in range(600, int(L), 600):
    b.mm((0, y - 20, 0), (40, y + 20, H - 40), "MW_Steel")
    b.mm((W - 40, y - 20, 0), (W, y + 20, H - 40), "MW_Steel")
    b.mm((W - 42, y - 22, 0), (W, y + 22, 120), "MW_Yellow")
    fire_ext(b, W - 50, y + 35, 60)
# roof + trusses + lamps
b.mm((-WT, -WT, H), (W + WT, L + WT, H + 20), "MW_Roof", ucx=True)
for y in range(300, int(L), 600):
    b.mm((0, y - 10, H - 60), (W, y + 10, H - 50), "MW_Steel")
    b.mm((0, y - 10, H - 10), (W, y + 10, H), "MW_Steel")
    for x in range(0, int(W) + 1, 150):
        b.mm((x - 3, y - 5, H - 55), (x + 3, y + 5, H - 5), "MW_Steel")
for x in range(300, int(W), 600):
    b.mm((x - 8, 0, H - 30), (x + 8, L, H - 10), "MW_Steel")
# skylight strips (glass) between trusses
for y in range(600, int(L) - 300, 1200):
    b.mm((500, y - 80, H - 1), (W - 500, y + 80, H + 0.5), "MW_Glass")

LIGHTS = []
lamp_x = [384.0, 1122.0, 1860.0, 2450.0, 3150.0]
lamp_y = [400.0, 1150.0, 1900.0, 2650.0, 3400.0, 4150.0, 4750.0]
for x in lamp_x:
    for y in lamp_y:
        b.cyl((x, y, H - 105), 1.0, 160, "MW_DarkGrey", seg=6)          # cable
        b.cyl((x, y, H - 190), 30, 22, "MW_DarkGrey", seg=20, r2=14)     # reflector
        b.cyl((x, y, H - 202), 26, 2, "MW_Lamp", seg=20)
        LIGHTS.append([x, y, H - 215])

# ---- floor markings (no collision; thin, on top of slab)
MZ = 0.5
def stripe(x0, y0, x1, y1, mat="MW_Yellow"):
    b.mm((x0, y0, 0), (x1, y1, MZ), mat)

ry0, ry1 = RACK_Y0, RACK_Y0 + RACK_N * RACK_W
for (a0, a1) in AISLES:
    stripe(a0 + 5, ry0, a0 + 15, ry1)
    stripe(a1 - 15, ry0, a1 - 5, ry1)
# rack-end bumpers/posts at aisle entries
for (xc, yaw) in ROWS:
    for yy in (ry0 - 25, ry1 + 25):
        b.cyl((xc, yy, 60), 8, 120, "MW_Yellow", seg=12)
        for k in range(3):
            b.cyl((xc, yy, 20 + k * 40), 8.3, 8, "MW_Black", seg=12)
# main traffic lane borders (south zone) and cross aisle
stripe(0, ry0 - 70, 2300, ry0 - 60)
stripe(0, ry1 + 60, 2300, ry1 + 70)
# dock staging hatched box in front of main gate
hx0, hx1, hy0, hy1 = g0 - 20, g1 + 20, 20, 520
stripe(hx0, hy0, hx0 + 10, hy1); stripe(hx1 - 10, hy0, hx1, hy1)
stripe(hx0 + 10, hy1 - 10, hx1 - 10, hy1)
for k in range(10):
    b.box(((hx0 + hx1) / 2, hy0 + 30 + k * 48, MZ / 2), (hx1 - hx0 - 22, 8, MZ), "MW_Yellow", yaw=0)
# arrows on floor pointing to the gate
for yy in (700, 950):
    b.box((MAIN_GATE_X, yy + 40, MZ / 2), (14, 90, MZ), "MW_White")
    b.box((MAIN_GATE_X - 16, yy - 2, MZ / 2), (12, 50, MZ + 0.3), "MW_White", yaw=40)  # arrow head L
    b.box((MAIN_GATE_X + 16, yy - 2, MZ / 2), (12, 50, MZ + 0.3), "MW_White", yaw=-40)
# hatched area in front of decorative gates (no parking)
for gx in DECOR_GATES:
    for k in range(6):
        b.box((gx, 40 + k * 50, MZ / 2), (GATE_W, 8, MZ), "MW_Yellow")
# packing zone floor (green walkway + darker floor)
PX0 = 2700.0
b.mm((PX0, 300, 0), (W, 3000, 0.3), "MW_FloorDark")
stripe(PX0 - 80, 300, PX0 - 60, 3000, "MW_Green")
stripe(PX0 - 160, 300, PX0 - 140, 3000, "MW_Green")

building = b.build()

# ================================================================== TRAILER + TRUCK
t = Asset("SM_WH_Trailer")
xl, xr = MAIN_GATE_X - TR_IN_W / 2, MAIN_GATE_X + TR_IN_W / 2
# floor (wood) + steel deck under it
t.mm((xl, TR_Y1, -3), (xr, TR_Y0, 0), "MW_Wood", ucx=True)
t.mm((xl - TR_T, TR_Y1 - TR_T, -25), (xr + TR_T, TR_Y0, -3), "MW_DarkGrey")
for k in range(int(TR_LEN // 30)):
    t.mm((xl + 0.5, TR_Y0 - 15 - k * 30, -0.2), (xr - 0.5, TR_Y0 - 14 - k * 30, 0.15), "MW_DarkGrey")
# walls, front, roof
t.mm((xl - TR_T, TR_Y1, -3), (xl, TR_Y0, TR_IN_H), "MW_White", ucx=True)
t.mm((xr, TR_Y1, -3), (xr + TR_T, TR_Y0, TR_IN_H), "MW_White", ucx=True)
t.mm((xl - TR_T, TR_Y1 - TR_T, -3), (xr + TR_T, TR_Y1, TR_IN_H), "MW_White", ucx=True)
t.mm((xl - TR_T, TR_Y1 - TR_T, TR_IN_H), (xr + TR_T, TR_Y0, TR_IN_H + TR_T), "MW_White", ucx=True)
# inner lashing rails + ribs
for side, x in ((-1, xl + 1), (1, xr - 1)):
    for z in (40, 120):
        t.mm((x - 1.5, TR_Y1 + 1, z), (x + 1.5, TR_Y0 - 1, z + 6), "MW_Steel")
for k in range(0, int(TR_LEN), 60):
    y = TR_Y0 - 30 - k
    t.mm((xl - TR_T - 2, y - 3, -25), (xl - TR_T, y + 3, TR_IN_H + TR_T), "MW_Steel")
    t.mm((xr + TR_T, y - 3, -25), (xr + TR_T + 2, y + 3, TR_IN_H + TR_T), "MW_Steel")
# rear doors swung open against the building wall
for side in (-1, 1):
    hx = MAIN_GATE_X + side * (TR_IN_W / 2 + TR_T)
    t.box((hx + side * 4, TR_Y0 - 72, TR_IN_H / 2), (4, 140, TR_IN_H), "MW_White")
# chassis
for sx in (-45, 45):
    t.mm((MAIN_GATE_X + sx - 8, TR_Y1 - TR_T, -55), (MAIN_GATE_X + sx + 8, TR_Y0 - 10, -25), "MW_DarkGrey")
t.mm((xl, TR_Y0 - 20, -50), (xr, TR_Y0, -25), "MW_Red")          # rear bumper
# wheels (3 axles near the rear)
for k, wy in enumerate((TR_Y0 - 170, TR_Y0 - 270, TR_Y0 - 370)):
    t.mm((xl + 10, wy - 4, -62), (xr - 10, wy + 4, -54), "MW_DarkGrey")
    for side in (-1, 1):
        for dx in (0, 30):
            wx = MAIN_GATE_X + side * (95 + dx)
            t.cyl((wx, wy, YARD_Z + 50), 50, 26, "MW_Rubber", axis='X', seg=24)
            t.cyl((wx + side * 13.5, wy, YARD_Z + 50), 28, 1.5, "MW_Steel", axis='X', seg=16)
    # mudguards
    for side in (-1, 1):
        t.mm((MAIN_GATE_X + side * 82 - (0 if side > 0 else 60), wy - 45, -28),
             (MAIN_GATE_X + side * 82 + (60 if side > 0 else 0), wy + 45, -24), "MW_DarkGrey")
# landing legs
for side in (-1, 1):
    lx = MAIN_GATE_X + side * 80
    t.mm((lx - 6, TR_Y1 + 150, YARD_Z + 4), (lx + 6, TR_Y1 + 162, -25), "MW_Steel")
    t.mm((lx - 15, TR_Y1 + 140, YARD_Z), (lx + 15, TR_Y1 + 172, YARD_Z + 4), "MW_Steel")
# truck tractor
cy0 = TR_Y1 - TR_T - 40
t.mm((MAIN_GATE_X - 60, cy0 - 520, YARD_Z + 60), (MAIN_GATE_X + 60, cy0 + 120, YARD_Z + 100), "MW_DarkGrey")   # frame
t.cyl((MAIN_GATE_X, cy0 + 20, YARD_Z + 105), 40, 10, "MW_Steel", seg=20)          # fifth wheel
for wy in (cy0 - 20, cy0 - 140, cy0 - 440):
    for side in (-1, 1):
        t.cyl((MAIN_GATE_X + side * 105, wy, YARD_Z + 50), 50, 30, "MW_Rubber", axis='X', seg=24)
        t.cyl((MAIN_GATE_X + side * 121, wy, YARD_Z + 50), 28, 1.5, "MW_Steel", axis='X', seg=16)
cab_y0, cab_y1 = cy0 - 560, cy0 - 330
t.mm((MAIN_GATE_X - 125, cab_y0, YARD_Z + 80), (MAIN_GATE_X + 125, cab_y1, YARD_Z + 370), "MW_TruckRed")
t.mm((MAIN_GATE_X - 120, cab_y0 - 2, YARD_Z + 230), (MAIN_GATE_X + 120, cab_y0, YARD_Z + 340), "MW_Glass")
t.mm((MAIN_GATE_X - 126, cab_y0 + 20, YARD_Z + 230), (MAIN_GATE_X - 125, cab_y0 + 110, YARD_Z + 320), "MW_Glass")
t.mm((MAIN_GATE_X + 125, cab_y0 + 20, YARD_Z + 230), (MAIN_GATE_X + 126, cab_y0 + 110, YARD_Z + 320), "MW_Glass")
t.mm((MAIN_GATE_X - 120, cab_y0 - 6, YARD_Z + 80), (MAIN_GATE_X + 120, cab_y0, YARD_Z + 140), "MW_DarkGrey")  # grille/bumper
t.mm((MAIN_GATE_X - 110, cab_y1, YARD_Z + 370), (MAIN_GATE_X + 110, cab_y1 - 150, YARD_Z + 400), "MW_TruckRed")  # roof spoiler
for side in (-1, 1):
    t.cyl((MAIN_GATE_X + side * 90, cab_y0 - 7.5, YARD_Z + 110), 10, 3, "MW_Lamp", axis='Y', seg=12)
    t.cyl((MAIN_GATE_X + side * 110, cab_y1 + 15, YARD_Z + 250), 8, 300, "MW_Steel", seg=10)   # exhaust stacks
trailer = t.build()

# ================================================================== DOCK DOOR (moving)
d = Asset("SM_WH_DockDoor")      # origin at bottom centre of the opening, panel along X
for k in range(8):
    d.box((0, 0, k * 45 + 22.5), (GATE_W + 6, 6, 44), "MW_Steel", ucx=False)
    d.box((0, 3.3, k * 45 + 44), (GATE_W + 4, 0.8, 2), "MW_DarkGrey")
    d.box((0, -3.3, k * 45 + 44), (GATE_W + 4, 0.8, 2), "MW_DarkGrey")
d.box((0, 0, 4), (GATE_W + 4, 8, 8), "MW_Rubber")
for wx in (-100, 0, 100):
    d.box((wx, 3.5, 200), (70, 1.0, 30), "MW_Glass")
    d.box((wx, -3.5, 200), (70, 1.0, 30), "MW_Glass")
d.box((0, 4.5, 40), (40, 3, 5), "MW_DarkGrey")
d.ucx_box((0, 0, GATE_H / 2), (GATE_W, 10, GATE_H))
dockdoor = d.build()

# ================================================================== PACKING AREA + PROPS
p = Asset("SM_WH_Props")
# --- barrier fence along the packing zone with two walk gaps
def barrier(y0, y1, x):
    n = max(1, int((y1 - y0) // 150))
    for k in range(n + 1):
        y = y0 + (y1 - y0) * k / n
        p.mm((x - 6, y - 6, 0), (x + 6, y + 6, 110), "MW_Yellow")
        p.mm((x - 9, y - 9, 0), (x + 9, y + 9, 1), "MW_DarkGrey")
    for z in (45, 100):
        p.mm((x - 4, y0, z), (x + 4, y1, z + 8), "MW_Yellow")
    p.ucx_mm((x - 10, y0 - 10, 0), (x + 10, y1 + 10, 115))

barrier(300, 1000, PX0 - 20)
barrier(1200, 2200, PX0 - 20)
barrier(2400, 3000, PX0 - 20)
p.mm((PX0 - 20, 3002, 0), (W, 3008, 106), "MW_Yellow")
p.ucx_mm((PX0 - 20, 2995, 0), (W, 3015, 115))
for x in range(int(PX0), int(W), 150):
    p.mm((x - 6, 2999, 0), (x + 6, 3011, 110), "MW_Yellow")
p.mm((PX0 - 14, 290, 0), (W, 299, 106), "MW_Yellow")
p.ucx_mm((PX0 - 20, 285, 0), (W, 305, 115))

# --- packing tables
def pack_table(x, y):
    tw, td, th = 220.0, 90.0, 90.0
    p.mm((x - td / 2, y - tw / 2, th - 4), (x + td / 2, y + tw / 2, th), "MW_Wood")
    p.mm((x - td / 2 + 5, y - tw / 2 + 5, 25), (x + td / 2 - 5, y + tw / 2 - 5, 28), "MW_Steel")
    for dx in (-td / 2 + 4, td / 2 - 4):
        for dy in (-tw / 2 + 4, tw / 2 - 4):
            p.mm((x + dx - 3, y + dy - 3, 0), (x + dx + 3, y + dy + 3, th - 4), "MW_Steel")
    # upright frame with shelf + lamp
    fx = x + td / 2 - 6
    for dy in (-tw / 2 + 4, tw / 2 - 4):
        p.mm((fx - 3, y + dy - 3, th), (fx + 3, y + dy + 3, 210), "MW_Steel")
    p.mm((fx - 20, y - tw / 2, 150), (fx + 2, y + tw / 2, 153), "MW_Steel")
    p.mm((fx - 30, y - tw / 2, 207), (fx + 2, y + tw / 2, 212), "MW_Steel")
    p.mm((fx - 25, y - 60, 202), (fx - 5, y + 60, 207), "MW_Lamp")
    # monitor + keyboard + scanner
    p.mm((fx - 12, y - 30, th + 30), (fx - 9, y + 20, th + 62), "MW_Black")
    p.mm((fx - 10, y - 8, th), (fx - 6, y - 2, th + 32), "MW_DarkGrey")
    p.mm((x - 5, y - 25, th), (x + 10, y + 15, th + 2), "MW_DarkGrey")
    # cartons on table + on shelf, tape roll
    p.mm((x - 30, y + 40, th), (x + 10, y + 95, th + 30), "MW_Cardboard")
    p.mm((x - 35, y - 95, th), (x + 15, y - 50, th + 20), "MW_Cardboard")
    for k in range(4):
        p.mm((fx - 18, y - 100 + k * 50, 153), (fx + 1, y - 60 + k * 50, 153 + 15 + 5 * (k % 2)), "MW_Cardboard")
    p.cyl((x + 25, y + 70, th + 4), 6, 8, "MW_Cardboard", seg=12)
    # flattened cardboard sheets underneath
    p.mm((x - td / 2 + 8, y - tw / 2 + 8, 28), (x + td / 2 - 8, y + tw / 2 - 8, 45), "MW_Cardboard")
    # chair/stool
    p.cyl((x - 80, y, 30), 4, 60, "MW_Steel", seg=8)
    p.cyl((x - 80, y, 62), 20, 6, "MW_Black", seg=16)
    p.cyl((x - 80, y, 2), 25, 4, "MW_Black", seg=10)
    p.ucx_mm((x - td / 2, y - tw / 2, 0), (x + td / 2, y + tw / 2, 212))

for y in (700, 1150, 1600, 2050):
    pack_table(PX0 + 250, y)

# --- roller conveyor along the east side
def conveyor(x, y0, y1, h=80.0, w=70.0):
    for sx in (-w / 2, w / 2):
        p.mm((x + sx - 3, y0, h - 10), (x + sx + 3, y1, h + 4), "MW_Steel")
    y = y0 + 6
    while y < y1 - 4:
        p.cyl((x, y, h), 3, w - 6, "MW_Steel", axis='X', seg=8)
        y += 10
    yy = y0 + 20
    while yy < y1:
        for sx in (-w / 2, w / 2):
            p.mm((x + sx - 3, yy - 3, 0), (x + sx + 3, yy + 3, h - 10), "MW_DarkGrey")
        p.mm((x - w / 2, yy - 2, 20), (x + w / 2, yy + 2, 24), "MW_DarkGrey")
        yy += 150
    p.ucx_mm((x - w / 2 - 3, y0, 0), (x + w / 2 + 3, y1, h + 4))
    # some cartons travelling on it
    for k in range(7):
        cy = y0 + 120 + k * (y1 - y0 - 240) / 6
        s = random.choice([(40, 30, 30), (50, 40, 35), (30, 30, 25)])
        p.mm((x - s[1] / 2, cy - s[0] / 2, h + 3), (x + s[1] / 2, cy + s[0] / 2, h + 3 + s[2]), "MW_Cardboard")

conveyor(W - 150, 500, 2500)
# conveyor control box + emergency stop
p.mm((W - 40, 2550, 100), (W - 10, 2600, 160), "MW_Steel")
p.cyl((W - 40, 2575, 140), 4, 3, "MW_Red", axis='X', seg=10)

# --- stretch wrapper
def wrapper(x, y):
    p.cyl((x, y, 4), 95, 8, "MW_DarkGrey", seg=32)
    p.mm((x - 90, y + 110, 0), (x - 60, y + 140, 260), "MW_Orange")       # mast
    p.mm((x - 95, y + 100, 70), (x - 55, y + 150, 130), "MW_DarkGrey")    # film carriage
    p.cyl((x - 75, y + 95, 100), 8, 55, "MW_Wrap", seg=12)
    p.mm((x - 140, y + 110, 0), (x - 95, y + 150, 130), "MW_Orange")      # control cabinet
    p.mm((x - 141, y + 120, 90), (x - 140, y + 140, 120), "MW_DarkGrey")
    p.ucx_mm((x - 140, y - 95, 0), (x + 95, y + 155, 260))
    loaded_pallet(p, x, y, 0, 4, ucx=False, sizes=(40, 26, 30), wrap=True, z0=8.0)

wrapper(PX0 + 300, 2600)

# --- pallets with cartons waiting in the packing zone (behind the barrier)
for k, y in enumerate((450, 2400)):
    loaded_pallet(p, PX0 + 120, y, 0, 3 + k)
loaded_pallet(p, PX0 + 520, 450, 90, 2, sizes=(50, 40, 35))

# --- light shelving with boxes along the east wall (north of packing zone)
def shelf(x, y, yaw):
    sw, sd, sh = 200.0, 60.0, 240.0
    for dx in (-sd / 2 + 3, sd / 2 - 3):
        for dy in (-sw / 2 + 3, sw / 2 - 3):
            p.box(rot(x, y, dx, dy, yaw) + [sh / 2], (5, 5, sh), "MW_Blue", yaw)
    for z in (15, 70, 125, 180, 235):
        p.box(rot(x, y, 0, 0, yaw) + [z], (sd, sw, 3), "MW_Steel", yaw)
        if z < 230:
            nbox = random.randint(2, 4)
            for k in range(nbox):
                bw = min(random.choice([35, 40, 45]), (sw - 30) / nbox - 4)
                bh = random.choice([25, 30, 40])
                dy = -sw / 2 + 15 + k * (sw - 30) / nbox + bw / 2
                p.box(rot(x, y, 0, dy, yaw) + [z + 1.5 + bh / 2], (sd - 12, bw, bh), "MW_Cardboard", yaw)
    p.ucx_box(rot(x, y, 0, 0, yaw) + [sh / 2], (sd, sw, sh), yaw)

for k in range(5):
    shelf(W - 110, 3150 + k * 205, 0)
for k in range(4):
    shelf(PX0 + 150, 3250 + k * 205, 0)

# --- office cabin in the NE corner
ox0, ox1, oy0, oy1, oh = W - 650, W, L - 550, L, 300.0
for (a0, a1, c0, c1) in ((ox0, ox0 + 12, oy0 + 12, oy1), (ox0 + 12, ox1, oy0, oy0 + 12)):
    p.mm((a0, c0, 0), (a1, c1, 110), "MW_WallPanel")
    p.mm((a0, c0, 210), (a1, c1, oh), "MW_WallPanel")
    p.mm((a0 + 3, c0 + 3, 110), (a1 - 3, c1 - 3, 210), "MW_Glass")
p.mm((ox0, oy0, 0), (ox0 + 12, oy0 + 12, oh), "MW_WallBase")
for k in range(1, 6):
    p.mm((ox0 + k * 108 - 2, oy0, 110), (ox0 + k * 108 + 2, oy0 + 12, 210), "MW_WallBase")
for k in range(1, 5):
    p.mm((ox0, oy0 + k * 110 - 2, 110), (ox0 + 12, oy0 + k * 110 + 2, 210), "MW_WallBase")
p.mm((ox0 + 470, oy0 - 1, 0), (ox0 + 560, oy0 + 13, 210), "MW_Blue")              # door
p.mm((ox0, oy0, oh), (ox1, oy1, oh + 10), "MW_WallBase")
p.mm((ox0 - 5, oy0 - 5, oh + 10), (ox1, oy1, oh + 20), "MW_Yellow")
p.mm((ox0 + 3, oy0 + 3, oh + 20), (ox1, oy0 + 6, oh + 110), "MW_Yellow")          # railing on roof
p.ucx_mm((ox0, oy0, 0), (ox1, oy1, oh + 110))
# desk visible through the window
p.mm((ox0 + 60, oy0 + 60, 72), (ox0 + 300, oy0 + 130, 76), "MW_Wood")
p.mm((ox0 + 150, oy0 + 110, 76), (ox0 + 200, oy0 + 114, 110), "MW_Black")
p.mm((ox0 + 60, oy0 + 60, 0), (ox0 + 64, oy0 + 130, 72), "MW_Steel")
p.mm((ox0 + 296, oy0 + 60, 0), (ox0 + 300, oy0 + 130, 72), "MW_Steel")

# --- empty pallet stacks near the dock + carton pallets in the south zone
def pallet_stack(x, y, n, yaw=0):
    z = 0.0
    for k in range(n):
        z = pallet(p, x + random.uniform(-2, 2), y + random.uniform(-2, 2), z, yaw + random.uniform(-2, 2))
    p.ucx_box([x, y, z / 2], (124, 84, z), yaw)

pallet_stack(160, 250, 9)
pallet_stack(160, 380, 7)
pallet_stack(2000, 250, 10, 90)
pallet_stack(2130, 250, 6, 90)
loaded_pallet(p, 450, 900, 0, 4, wrap=True)
loaded_pallet(p, 2400, 1100, 90, 3)
loaded_pallet(p, 2400, 1250, 90, 4, sizes=(50, 40, 35), wrap=True)

# --- waste bins + cardboard baler near packing
for k, (x, y, m) in enumerate(((PX0 + 520, 2950, "MW_Blue"), (PX0 + 620, 2950, "MW_Green"), (PX0 + 720, 2950, "MW_DarkGrey"))):
    p.cyl((x, y - 30, 50), 30, 100, m, seg=16)
    p.cyl((x, y - 30, 102), 32, 4, "MW_Black", seg=16)
    p.ucx_box((x, y - 30, 52), (64, 64, 104))
p.mm((PX0 + 850, 2850, 0), (PX0 + 980, 2990, 250), "MW_Green")                    # baler
p.mm((PX0 + 860, 2849, 80), (PX0 + 970, 2850, 180), "MW_DarkGrey")
p.ucx_mm((PX0 + 850, 2850, 0), (PX0 + 980, 2990, 250))

# --- signs above aisles (row numbers as coloured plates) hanging from roof
for k, (a0, a1) in enumerate(AISLES):
    cx = (a0 + a1) / 2
    for yy in (RACK_Y0 - 40,):
        p.mm((cx - 70, yy - 2, 760), (cx + 70, yy + 2, 820), "MW_Blue")
        p.mm((cx - 20, yy - 3, 770), (cx + 20, yy + 3, 810), "MW_White")
        p.cyl((cx - 60, yy, 860), 0.8, 80, "MW_DarkGrey", seg=6)
        p.cyl((cx + 60, yy, 860), 0.8, 80, "MW_DarkGrey", seg=6)

props = p.build()

# ------------------------------------------------------------------ save + export
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ForkliftSim_Warehouse.blend"), copy=True)


def export(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             bake_space_transform=True, apply_scale_options='FBX_SCALE_NONE',
                             object_types={'MESH', 'EMPTY'}, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_anim=False)


for objs in (building, trailer, dockdoor, props):
    export(os.path.join(OUT, objs[0].name + ".fbx"), objs)

# ------------------------------------------------------------------ layout for UE
racks = []
for ri, (xc, yaw) in enumerate(ROWS):
    for i in range(RACK_N):
        racks.append([xc, RACK_Y0 + RACK_W / 2 + i * RACK_W, 0.0, yaw])
# extra trailer light
LIGHTS_T = [[MAIN_GATE_X, TR_Y0 - TR_LEN / 2, TR_IN_H - 30]]
layout = {
    "racks": racks,
    "lights": LIGHTS,
    "trailer_lights": LIGHTS_T,
    "door": [MAIN_GATE_X, -WT / 2, 0.0],
    "gate_h": GATE_H,
    "dropzone": [MAIN_GATE_X, TR_Y0 - TR_LEN / 2, 0.0],
    "trailer": {"x0": xl, "x1": xr, "y0": TR_Y1, "y1": TR_Y0, "h": TR_IN_H},
    "playerstart": [MAIN_GATE_X, 800.0, 61.0, 90.0],
}
with open(LAYOUT, "w") as f:
    json.dump(layout, f, indent=1)

with open(os.path.join(OUT, "report.txt"), "w") as f:
    for objs in (building, trailer, dockdoor, props):
        o = objs[0]
        f.write("%s: %d verts, %d faces, %d mats, %d UCX\n" % (o.name, len(o.data.vertices), len(o.data.polygons),
                                                               len(o.data.materials), len(objs) - 1))
    f.write("racks %d, lights %d\n" % (len(racks), len(LIGHTS)))
with open(os.path.join(OUT, "zfight.txt"), "w") as f:
    for h in ZF:
        f.write(repr(h) + "\n")
print("ZFIGHT", len(ZF))
print("WAREHOUSE DONE")
