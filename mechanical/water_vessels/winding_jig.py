"""Winding jig cap: holds a printed former on the coil winder's 10 mm spindle rod.

Run with Blender (no add-ons needed):

    blender -b --factory-startup --python winding_jig.py -- [stl_path]

Writes winding_jig_cap.stl (binary STL, millimetres, default ./stl/winding_jig_cap.stl) and prints
its checks. Print two: one goes in each end of the former's bore.

The cap is an open frame for a fast draft print (about 27 min for two, see slice.py):
- a shoulder ring that sits on the tube end and stays inside the tube OD, so the leads pass over it
- a 5 mm plug ring that fits the 63.85 mm bore
- a hub with a 12 mm hole for the 10 mm rod, with a 45 deg cone seat for the winder's clamping cones
- 4 spokes from the hub to the rings, and a lead notch in the shoulder at +y and -y

Coordinates: z is the rod axis. Modelled with z = 0 at the tube end (plug ring up, shoulder below),
then lifted so the outer face sits on the print bed at z = 0. Every length is in millimetres.
"""
import bmesh
import bpy
import math
import os
import struct
import sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0] if argv else os.path.join(HERE, 'stl', 'winding_jig_cap.stl'))
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ---------------------------------------------------------------- parameters
R_HOLE = 6.0           # 12 mm hole for the 10 mm smooth rod: room for error
CS = 2.4               # 45 deg cone seat: 16.8 mm at the outer face down to the 12 mm hole
HUB_R = 10.0
PLUG_R, PW = 31.75, 1.7  # plug ring 63.5 mm OD in the 63.85 mm bore (water_vessels.py R_I), 1.7 mm wall
PLUG_L = 5.0           # plug ring height into the bore
SH_T, SH_R = 2.4, 34.4   # shoulder on the tube end, inside the 69.85 mm tube OD
SPOKE_W = 2.4
NOTCH_W, NOTCH_R0, NOTCH_R1 = 3.2, 31.5, 36.0  # lead notches through the shoulder at +y and -y
SEG = 120              # facets per circle

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)


def to_obj(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def revolve(profile, seg=SEG):
    """Closed (r, z) profile revolved about z."""
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        rings.append([bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for r, z in profile])
    n = len(profile)
    for i in range(seg):
        a, b = rings[i], rings[(i + 1) % seg]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def box(bm, x0, x1, y0, y1, z0, z1, rot=0.0):
    """Box from x0..x1, y0..y1, z0..z1, then turned by rot about z."""
    ret = bmesh.ops.create_cube(bm, size=1.0)
    c, s = math.cos(rot), math.sin(rot)
    for v in ret['verts']:
        x = x0 if v.co.x < 0 else x1
        y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
        v.co.x, v.co.y = c * x - s * y, s * x + c * y


def solid(fn, name):
    bm = bmesh.new()
    fn(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return to_obj(bm, name)


def boolean(target, tool, op):
    m = target.modifiers.new('b', 'BOOLEAN')
    m.operation, m.solver, m.object = op, 'EXACT', tool
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    target.modifiers.clear()
    target.data = me
    bpy.data.objects.remove(tool, do_unlink=True)
    return target


def make_cap():
    ri = PLUG_R - PW   # plug ring inner radius = shoulder ring inner radius
    ring = [(ri, -SH_T), (SH_R, -SH_T), (SH_R, 0), (PLUG_R, 0), (PLUG_R, PLUG_L - 1.0),
            (PLUG_R - 1.0, PLUG_L), (ri, PLUG_L)]
    ob = to_obj(revolve(ring), 'cap')
    hub = [(R_HOLE + CS, -SH_T), (HUB_R, -SH_T), (HUB_R, PLUG_L), (R_HOLE, PLUG_L), (R_HOLE, -SH_T + CS)]
    boolean(ob, to_obj(revolve(hub), 'hub'), 'UNION')
    half = SPOKE_W / 2
    boolean(ob, solid(lambda bm: [box(bm, HUB_R - 0.6, ri + 0.6, -half, half, -SH_T, PLUG_L,
                                      math.pi / 4 + k * math.pi / 2) for k in range(4)], 'spokes'), 'UNION')
    nw = NOTCH_W / 2
    boolean(ob, solid(lambda bm: [box(bm, -nw, nw, NOTCH_R0, NOTCH_R1, -SH_T - 1, 0.01),
                                  box(bm, -nw, nw, -NOTCH_R1, -NOTCH_R0, -SH_T - 1, 0.01)], 'notches'),
            'DIFFERENCE')
    return ob


cap = make_cap()
bm = bmesh.new()
bm.from_mesh(cap.data)
for v in bm.verts:   # print orientation: outer face down on the bed, plug ring up, no overhangs
    v.co.z += SH_T
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
vol = bm.calc_volume(signed=True)
if vol < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    vol = -vol
bm.normal_update()
bad = sum(1 for e in bm.edges if not e.is_manifold)
zs = [v.co.z for v in bm.verts]

with open(OUT, 'wb') as f:
    f.write(bytes(80))
    f.write(struct.pack('<I', len(bm.faces)))
    for fc in bm.faces:
        f.write(struct.pack('<3f', *fc.normal))
        for v in fc.verts:
            f.write(struct.pack('<3f', *v.co))
        f.write(bytes(2))
print(f'winding_jig_cap.stl: {len(bm.faces)} triangles, {bad} non-manifold edges, '
      f'{vol / 1000:.2f} cm3, z {min(zs):.2f} to {max(zs):.2f} mm')
bm.free()
