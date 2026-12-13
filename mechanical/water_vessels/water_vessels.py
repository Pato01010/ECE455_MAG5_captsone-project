"""Printed water vessels for the sensor head: two coil formers and two end plates.

Run with Blender (no add-ons needed):

    blender -b --factory-startup --python water_vessels.py -- [stl_dir] [image_dir]

Writes former.stl, end_plate.stl (binary STL, millimetres) and checks.json into stl_dir
(default ./stl), two assembly previews into image_dir (default ./images), and prints the checks.

Coordinates: z is the former's axis, z = 0 at the end that sits on the print bed.
Every length is in millimetres.
"""
import bmesh
import bpy
import json
import math
import os
import struct
import sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0] if argv else os.path.join(HERE, 'stl'))
IMG = os.path.abspath(argv[1] if len(argv) > 1 else os.path.join(HERE, 'images'))
os.makedirs(OUT, exist_ok=True)
os.makedirs(IMG, exist_ok=True)

# ---------------------------------------------------------------- parameters
# The coil (HANDOFF item 76): two 650-turn halves of 23 AWG heavy build, 5 layers of ~130 turns,
# each on a 2.75 in OD former, axes parallel and 80 mm apart (3.8 mm between windings).
# The former's OD and winding length come from item 68's 22 AWG design (3 layers of ~115 turns).
R_O = 69.85 / 2        # former OD = the 2.75 in tube the coil was computed on
WALL = 3.0             # printed wall (the acrylic tube was 1/8 in)
R_I = R_O - WALL       # bore 63.85 mm: the Nalgene 2189-0008 is 61-62 mm OD
WIND = 81.5            # flange to flange at the tube surface: ~130 turns of 23 AWG per layer
Z_A = 13.0             # flange A winding face (flat, faces up when printing)
Z_B = Z_A + WIND       # flange B winding face at the tube surface (45 deg cone outward)
R_F = 38.5             # flange radius
FLAT = 37.75           # both flanges cut flat at x = +/-FLAT
RIM = 2.0              # vertical rim on each flange
L_T = 142.0            # tube length: 134 mm between the end-plate bosses for a 131-132 mm bottle
CH = 0.8               # bore entry chamfers
NOTCH_W = 1.6          # lead slots, through each flange at +y and -y
WIRE_BUILD = 5 * 0.632  # 5 layers of 23 AWG heavy build (0.632 mm max OD), 0.4 mm under the flange rims

SPACING = 80.0         # axis to axis: 5 layers stand 0.34 mm proud of the flats, so the formers sit apart
P_D = 152.0            # end plate: disc, cut flat at y = +/-P_FLAT so two fit on one bed
P_FLAT = 60.0
P_T = 6.0
BOSS_D = 63.2          # bosses go 4 mm into each bore: hold the spacing and close the bore
BOSS_H = 4.0
BOSS_CH = 1.0
PUSH_D = 20.0          # hole through each boss: push the bottle out, drain a leak
ROD_D = 6.8            # clearance for an M6 or 1/4-20 nylon threaded rod
ROD_Y = 48.0           # 1/4 in SAE washer (18.6 mm OD) still clears the flat at 60

BOTTLE_D = 62.0        # Nalgene 2189-0008 250 mL wide mouth: 61-62 mm OD,
BOTTLE_H = 132.0       # 131-132 mm tall (catalogue figures)

SEG = 360              # facets per circle (0.0013 mm chord error at R 35)

# ---------------------------------------------------------------- mesh helpers


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def to_obj(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def revolve(profile, cx=0.0, cy=0.0, seg=SEG):
    """Solid of revolution of a closed (r, z) polygon about the z axis through (cx, cy)."""
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        c, s = math.cos(t), math.sin(t)
        rings.append([bm.verts.new((cx + r * c, cy + r * s, z)) for r, z in profile])
    n = len(profile)
    for i in range(seg):
        a, b = rings[i], rings[(i + 1) % seg]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def box_bm(bm, x0, x1, y0, y1, z0, z1):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret['verts']:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1


def cyl_bm(bm, r, z0, z1, cx=0.0, cy=0.0, seg=SEG):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                radius1=r, radius2=r, depth=z1 - z0)
    for v in ret['verts']:
        v.co.x += cx
        v.co.y += cy
        v.co.z += (z0 + z1) / 2


def solid(builder, name):
    bm = bmesh.new()
    builder(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return to_obj(bm, name)


def boolean(target, tool, op):
    m = target.modifiers.new('b', 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = tool
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    target.modifiers.clear()
    old = target.data
    target.data = me
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(tool, do_unlink=True)
    return target


def copy_obj(ob, name, dx=0.0, dy=0.0, dz=0.0, rot_z=0.0, flip_x=False):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    if flip_x:  # 180 degrees about the x axis
        for v in bm.verts:
            v.co.y, v.co.z = -v.co.y, -v.co.z
    if rot_z:
        c, s = math.cos(rot_z), math.sin(rot_z)
        for v in bm.verts:
            v.co.x, v.co.y = c * v.co.x - s * v.co.y, s * v.co.x + c * v.co.y
    for v in bm.verts:
        v.co.x += dx
        v.co.y += dy
        v.co.z += dz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return to_obj(bm, name)


def stats(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.free()
    return {'non_manifold_edges': bad, 'volume_cm3': round(vol / 1000, 3),
            'bbox_mm': [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                        round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)],
            'triangles': None}


def section_radii(ob, z, cx=0.0, cy=0.0):
    """Min and max distance from (cx, cy) of the cut through ob at height z."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                 plane_co=(0, 0, z), plane_no=(0, 0, 1))
    rs = [math.hypot(v.co.x - cx, v.co.y - cy) for v in res['geom_cut'] if isinstance(v, bmesh.types.BMVert)]
    bm.free()
    return (round(min(rs), 3), round(max(rs), 3)) if rs else None


def overlap_cm3(a, b):
    """Volume of a AND b, on copies."""
    ca = copy_obj(a, a.name + '_i')
    cb = copy_obj(b, b.name + '_j')
    boolean(ca, cb, 'INTERSECT')
    bm = bmesh.new()
    bm.from_mesh(ca.data)
    v = abs(bm.calc_volume(signed=True)) if len(bm.faces) else 0.0
    bm.free()
    bpy.data.objects.remove(ca, do_unlink=True)
    return round(v / 1000, 4)


def write_stl(ob, path):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    with open(path, 'wb') as f:
        f.write(b'\0' * 80)
        f.write(struct.pack('<I', len(bm.faces)))
        for fc in bm.faces:
            n = fc.normal
            f.write(struct.pack('<3f', n.x, n.y, n.z))
            for v in fc.verts:
                f.write(struct.pack('<3f', v.co.x, v.co.y, v.co.z))
            f.write(b'\0\0')
    n = len(bm.faces)
    bm.free()
    return n


def pappus_cm3(profile):
    """Volume of revolution of a closed (r, z) polygon (Pappus), for the volume check."""
    a = cr = 0.0
    n = len(profile)
    for i in range(n):
        r0, z0 = profile[i]
        r1, z1 = profile[(i + 1) % n]
        cross = r0 * z1 - r1 * z0
        a += cross
        cr += (r0 + r1) * cross
    a /= 2
    cr /= (6 * a)
    return 2 * math.pi * cr * abs(a) / 1000

# ---------------------------------------------------------------- the parts


FA0 = Z_A - RIM - (R_F - R_O)     # where flange A's 45 deg underside leaves the tube
FB1 = Z_B + (R_F - R_O)           # where flange B's 45 deg winding face meets the rim
FB2 = FB1 + RIM                   # flange B top
FORMER_PROFILE = [
    (R_I + CH, 0.0), (R_O, 0.0),
    (R_O, FA0), (R_F, Z_A - RIM), (R_F, Z_A), (R_O, Z_A),          # flange A
    (R_O, Z_B), (R_F, FB1), (R_F, FB2), (R_O, FB2),                # flange B
    (R_O, L_T), (R_I + CH, L_T), (R_I, L_T - CH), (R_I, CH),
]


def make_former():
    ob = to_obj(revolve(FORMER_PROFILE), 'former')

    def cutters(bm):
        for sx in (1, -1):        # the flats
            box_bm(bm, *sorted((sx * FLAT, sx * (R_F + 5))), -R_F - 5, R_F + 5, FA0 - 1, FB2 + 1)
        for sy in (1, -1):        # lead slots through both flanges
            y0, y1 = sorted((sy * (R_O - 0.05), sy * (R_F + 2)))
            box_bm(bm, -NOTCH_W / 2, NOTCH_W / 2, y0, y1, FA0, Z_A + 0.5)
            box_bm(bm, -NOTCH_W / 2, NOTCH_W / 2, y0, y1, Z_B - 0.5, FB2 + 0.5)
    boolean(ob, solid(cutters, 'former_cut'), 'DIFFERENCE')
    return ob


def make_end_plate():
    ob = solid(lambda bm: cyl_bm(bm, P_D / 2, 0.0, P_T), 'end_plate')
    boolean(ob, solid(lambda bm: (box_bm(bm, -P_D, P_D, P_FLAT, P_D, -1, P_T + 1),
                                  box_bm(bm, -P_D, P_D, -P_D, -P_FLAT, -1, P_T + 1)), 'flats'), 'DIFFERENCE')
    boss = [(4.0, P_T - 0.5), (BOSS_D / 2, P_T - 0.5), (BOSS_D / 2, P_T + BOSS_H - BOSS_CH),
            (BOSS_D / 2 - BOSS_CH, P_T + BOSS_H), (4.0, P_T + BOSS_H)]
    for sx in (1, -1):
        boolean(ob, to_obj(revolve(boss, cx=sx * SPACING / 2), 'boss'), 'UNION')

    def holes(bm):
        for sx in (1, -1):
            cyl_bm(bm, PUSH_D / 2, -1, P_T + BOSS_H + 1, cx=sx * SPACING / 2, seg=180)
        for sy in (1, -1):
            cyl_bm(bm, ROD_D / 2, -1, P_T + 1, cy=sy * ROD_Y, seg=72)
    boolean(ob, solid(holes, 'holes'), 'DIFFERENCE')
    return ob

# ---------------------------------------------------------------- build, check, write


clear_scene()
former = make_former()
plate = make_end_plate()

checks = {'former': stats(former), 'end_plate': stats(plate)}
checks['former']['triangles'] = write_stl(former, os.path.join(OUT, 'former.stl'))
checks['end_plate']['triangles'] = write_stl(plate, os.path.join(OUT, 'end_plate.stl'))
checks['former']['volume_revolved_before_cuts_cm3'] = round(pappus_cm3(FORMER_PROFILE), 3)

# sections through the former: radii seen from its axis
sec = {}
for label, z in [('tube_below_flange_A', 4.0), ('flange_A_rim', Z_A - 1.0),
                 ('winding_zone', (Z_A + Z_B) / 2), ('flange_B_rim', FB1 + 1.0), ('spigot', L_T - 10)]:
    sec[label] = {'z': round(z, 3), 'r_min_max': section_radii(former, z)}
checks['former_sections'] = sec
checks['winding'] = {
    'flange_faces_apart_at_tube_mm': round(Z_B - Z_A, 3),
    'flange_faces_apart_at_top_layer_mm': round(Z_B - Z_A + WIRE_BUILD, 3),
    'winding_outer_radius_mm': round(R_O + WIRE_BUILD, 3),
    'gap_between_windings_mm': round(SPACING - 2 * (R_O + WIRE_BUILD), 3),
    'flange_rim_above_winding_mm': round(R_F - (R_O + WIRE_BUILD), 3),
    'flat_above_winding_mm': round(FLAT - (R_O + WIRE_BUILD), 3),
    'gap_between_flats_mm': round(SPACING - 2 * FLAT, 3),
}
checks['bottle'] = {
    'bore_mm': round(2 * R_I, 3),
    'radial_clearance_mm': round(R_I - BOTTLE_D / 2, 3),
    'length_between_bosses_mm': round(L_T - 2 * BOSS_H, 3),
    'axial_play_mm': round(L_T - 2 * BOSS_H - BOTTLE_H, 3),
    'boss_radial_clearance_mm': round(R_I - BOSS_D / 2, 3),
}

# assembly: formers at x = -/+SPACING/2 (the right one turned 180 degrees), plates at both ends
asm = {}
fl = copy_obj(former, 'former_L', dx=-SPACING / 2)
fr = copy_obj(former, 'former_R', dx=SPACING / 2, rot_z=math.pi)
pb = copy_obj(plate, 'plate_base', dz=-P_T - 0.01)
pc = copy_obj(plate, 'plate_cap', dz=L_T + P_T + 0.01, flip_x=True)
rods = [solid(lambda bm, sy=sy: cyl_bm(bm, 3.0, -P_T - 15, L_T + P_T + 15, cy=sy * ROD_Y, seg=48), f'rod{sy}')
        for sy in (1, -1)]
bottles = [solid(lambda bm, sx=sx: cyl_bm(bm, BOTTLE_D / 2, BOSS_H + 0.01, BOSS_H + BOTTLE_H, cx=sx * SPACING / 2 + (R_I - BOTTLE_D / 2) - 0.02, seg=180), f'bottle{sx}')
           for sx in (-1, 1)]
windings = [to_obj(revolve([(R_O + 0.01, Z_A + 0.01), (R_O + WIRE_BUILD, Z_A + 0.01), (R_O + WIRE_BUILD, Z_B - 0.01), (R_O + 0.01, Z_B - 0.01)],
                           cx=sx * SPACING / 2), f'winding{sx}') for sx in (-1, 1)]
asm['former_L_x_former_R'] = overlap_cm3(fl, fr)
asm['winding_L_x_former_R'] = overlap_cm3(windings[0], fr)
asm['winding_L_x_winding_R'] = overlap_cm3(windings[0], windings[1])
asm['bottle_resting_on_bore_x_former'] = overlap_cm3(bottles[0], fl)
asm['rods_x_formers'] = round(sum(overlap_cm3(r, f) for r in rods for f in (fl, fr)), 4)
asm['plates_x_formers'] = round(sum(overlap_cm3(p, f) for p in (pb, pc) for f in (fl, fr)), 4)
asm['plates_x_bottles'] = round(sum(overlap_cm3(p, b) for p in (pb, pc) for b in bottles), 4)
checks['assembly_overlaps_cm3'] = asm
xs = []
for ob in (fl, fr, pb, pc):
    for v in ob.data.vertices:
        xs.append((v.co.x, v.co.y, v.co.z))
checks['assembly_size_mm'] = [round(max(p[i] for p in xs) - min(p[i] for p in xs), 2) for i in range(3)]

with open(os.path.join(OUT, 'checks.json'), 'w') as f:
    json.dump(checks, f, indent=2)
print('CHECKS ' + json.dumps(checks, indent=2))

# ---------------------------------------------------------------- preview render


def material(name, rgba):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    return m


bpy.data.objects.remove(former, do_unlink=True)
bpy.data.objects.remove(plate, do_unlink=True)
mats = {'pet': material('pet', (0.92, 0.92, 0.88, 1)), 'cu': material('cu', (0.78, 0.42, 0.2, 1)),
        'bottle': material('bottle', (0.55, 0.75, 0.95, 1)), 'rod': material('rod', (0.95, 0.95, 0.9, 1))}
for ob in (fl, fr, pb, pc):
    ob.data.materials.append(mats['pet'])
for ob in windings:
    ob.data.materials.append(mats['cu'])
for ob in bottles:
    ob.data.materials.append(mats['bottle'])
for ob in rods:
    ob.data.materials.append(mats['rod'])
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_cavity = True
scene.display.shading.show_object_outline = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 800
scene.render.film_transparent = False
for attr in dir(scene.render):  # no date, scene or camera text in the PNG files
    if attr.startswith('use_stamp'):
        setattr(scene.render, attr, False)
scene.world = bpy.data.worlds.new('w') if scene.world is None else scene.world
cam_data = bpy.data.cameras.new('cam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 330
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
cam.location = (300, -380, 300)
direction = (-cam.location[0], -cam.location[1], L_T / 2 - cam.location[2])
from mathutils import Vector  # noqa: E402
cam.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.filepath = os.path.join(IMG, 'assembly.png')
bpy.ops.render.render(write_still=True)
# cut the front half away (y < 0) so the bottles and the windings show
for ob in (fl, fr, pb, pc) + tuple(windings) + tuple(bottles) + (rods[1],):
    boolean(ob, solid(lambda bm: box_bm(bm, -200, 200, -200, 0, -100, 300), 'cutaway'), 'DIFFERENCE')
scene.render.filepath = os.path.join(IMG, 'assembly_cutaway.png')
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
