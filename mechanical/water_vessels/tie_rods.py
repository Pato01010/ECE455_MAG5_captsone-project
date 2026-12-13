"""Printed tie rods and thumb nuts that clamp the two end plates onto the formers.

Run with Blender (no add-ons needed):

    blender -b --factory-startup --python tie_rods.py -- [stl_dir]

Writes tie_rod.stl and thumb_nut.stl (binary STL, millimetres) into stl_dir (default ./stl) and prints
their checks. Print 2 rods and 4 nuts. They replace the nylon rods, nuts and washers; nothing metal.

Rod: 180 mm, M6 x 1.0 thread profile on the last 18 mm of each end, plain in the middle. It fits the
end plates' 6.8 mm holes. It prints lying down on a 0.45 mm flat, so the plastic runs along the rod and
carries the clamping load; the flat only trims the thread crests on the bottom side.
Nut: 9 mm tall, 18 mm flange (the washer), 13 mm knurled grip. Prints flange down.
The nut's thread is the rod's profile grown by THREAD_CLEAR all round, for printed parts.

Coordinates while building: z is the rod or nut axis. The rod is then laid along x, flat at z = 0.
Every length is in millimetres.
"""
import bmesh
import bpy
import math
import numpy as np
import os
import struct
import sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0] if argv else os.path.join(HERE, 'stl'))
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- parameters
PITCH = 1.0            # M6 coarse
R_MAJ = 2.95           # rod crest: 5.9 mm, in the plates' 6.8 mm holes
DEPTH = 0.541 * PITCH  # ISO basic thread depth (5H/8), 60 degree flanks
R_MIN = R_MAJ - DEPTH  # rod root: 4.82 mm
THREAD_CLEAR = 0.2     # nut thread = rod profile grown 0.2 mm normal to its surface

STACK = 154.0          # end plate outer faces: 142 mm former + 2 x 6 mm plates (water_vessels.py)
ROD_L = 180.0          # 13 mm past each plate: a 9 mm nut with 4 mm to spare
THREAD_L = 18.0        # threaded from each tip: 13 mm outside the plate, 5 mm inside its hole
RUNOUT = 1.5           # the thread fades into the plain middle over this length
TIP_CH = 0.6           # 45 deg lead-in at each tip
FLAT = 0.45            # cut off the bottom of the lying rod: a 3.3 mm wide flat on the bed

NUT_H = 9.0
FLANGE_R, FLANGE_H = 9.0, 2.0   # 18 mm flange still clears the plate's flat (rod at y 48, flat at 60)
GRIP_R, LOBES, LOBE_A = 6.5, 12, 0.5
NUT_CH = 0.6           # thread entry chamfer, both faces
TOP_CH = 0.6

N_ROD, N_NUT = 72, 144  # facets per turn
DZ = PITCH / 18         # ring spacing along a thread

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)


# ---------------------------------------------------------------- thread profiles
def rod_profile(s):
    """Rod radius at thread phase s (0..1, crest centred at 0.5): ISO basic profile."""
    d = np.abs(np.mod(s, 1.0) - 0.5)
    return np.clip(R_MAJ - (d - 1 / 16) * PITCH * math.sqrt(3), R_MIN, R_MAJ)


S_GRID = np.linspace(0.0, 1.0, 4000, endpoint=False)
_rod = rod_profile(S_GRID)
_k = int(math.ceil(THREAD_CLEAR / PITCH * len(S_GRID)))
_nut = np.full_like(_rod, -1.0)
for j in range(-_k, _k + 1):           # grow the profile by a disc of radius THREAD_CLEAR
    du = j * PITCH / len(S_GRID)
    if abs(du) <= THREAD_CLEAR:
        _nut = np.maximum(_nut, np.roll(_rod, j) + math.sqrt(THREAD_CLEAR ** 2 - du ** 2))


def nut_profile(s):
    return np.interp(np.mod(s, 1.0), S_GRID, _nut, period=1.0)


def phase(theta, z):
    return z / PITCH - theta / (2 * math.pi)   # right-hand thread


# ---------------------------------------------------------------- mesh helpers
def grid_surface(bm, rings, closed_rows=True):
    """rings: list of vertex lists (one per z row, same length). Quads between neighbouring rows."""
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((a[i], a[k], b[k], b[i]))


def cap(bm, ring, centre, flip):
    c = bm.verts.new(centre)
    n = len(ring)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((ring[k], ring[i], c) if flip else (ring[i], ring[k], c))


def annulus(bm, inner, outer):
    n = len(inner)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((inner[i], inner[k], outer[k], outer[i]))


def finish(bm, name):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    vol = bm.calc_volume(signed=True)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        vol = -vol
    bm.normal_update()
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    path = os.path.join(OUT, name + '.stl')
    with open(path, 'wb') as f:
        f.write(bytes(80))
        f.write(struct.pack('<I', len(bm.faces)))
        for fc in bm.faces:
            f.write(struct.pack('<3f', *fc.normal))
            for v in fc.verts:
                f.write(struct.pack('<3f', *v.co))
            f.write(bytes(2))
    xs, ys, zs = ([v.co[i] for v in bm.verts] for i in range(3))
    print(f'{name}.stl: {len(bm.faces)} triangles, {bad} non-manifold edges, {vol / 1000:.2f} cm3, '
          f'x {min(xs):.2f}..{max(xs):.2f}, y {min(ys):.2f}..{max(ys):.2f}, z {min(zs):.2f}..{max(zs):.2f}')
    bm.free()
    return bad


# ---------------------------------------------------------------- rod
def rod_radius(theta, z):
    e = min(z, ROD_L - z)                       # distance from the nearer tip
    r = float(rod_profile(phase(theta, z)))
    if e > THREAD_L:                            # run-out, then the plain middle at the crest radius
        t = min((e - THREAD_L) / RUNOUT, 1.0)
        r = max(r, R_MIN + (R_MAJ - R_MIN) * t)
    return min(r, R_MIN - 0.1 + e)              # tip lead-in


def rod_rows():
    fine = np.arange(0.0, THREAD_L + RUNOUT + DZ, DZ)
    mid = np.linspace(THREAD_L + RUNOUT + DZ, ROD_L / 2, 12)
    half = np.concatenate([fine, mid])
    zs = np.concatenate([half, ROD_L - half[::-1]])
    return np.unique(np.round(zs, 6))


def make_rod():
    bm = bmesh.new()
    rings = []
    y_flat = R_MAJ - FLAT
    for z in rod_rows():
        ring = []
        for i in range(N_ROD):
            th = 2 * math.pi * i / N_ROD
            r = rod_radius(th, z)
            x, y = r * math.cos(th), r * math.sin(th)
            y = max(y, -y_flat)                 # the flat it lies on
            ring.append(bm.verts.new((z, x, y + y_flat)))   # laid along x, flat on z = 0
        rings.append(ring)
    grid_surface(bm, rings)
    cap(bm, rings[0], (0.0, 0.0, y_flat), True)
    cap(bm, rings[-1], (ROD_L, 0.0, y_flat), False)
    return finish(bm, 'tie_rod')


# ---------------------------------------------------------------- nut
def nut_inner_radius(theta, z):
    e = min(z, NUT_H - z)
    r_ch = float(nut_profile(0.5)) + NUT_CH - e   # 45 deg entry cone from the root radius out
    return max(float(nut_profile(phase(theta, z))), r_ch)


def nut_outer_radius(theta, z, flange):
    if flange:
        return FLANGE_R
    r = GRIP_R + LOBE_A * math.cos(LOBES * theta)
    return r - max(0.0, z - (NUT_H - TOP_CH))


def make_nut():
    bm = bmesh.new()
    inner = []
    for z in np.round(np.append(np.arange(0.0, NUT_H, DZ), NUT_H), 6):
        ring = []
        for i in range(N_NUT):
            th = 2 * math.pi * i / N_NUT
            r = nut_inner_radius(th, z)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        inner.append(ring)
    outer = []
    for z, fl in ((0.0, True), (FLANGE_H, True), (FLANGE_H, False), (NUT_H - TOP_CH, False), (NUT_H, False)):
        ring = []
        for i in range(N_NUT):
            th = 2 * math.pi * i / N_NUT
            r = nut_outer_radius(th, z, fl)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        outer.append(ring)
    grid_surface(bm, inner)
    grid_surface(bm, outer)
    annulus(bm, inner[0], outer[0])
    annulus(bm, inner[-1], outer[-1])
    return finish(bm, 'thumb_nut')


# ---------------------------------------------------------------- checks
bad = make_rod() + make_nut()
u = S_GRID * PITCH
pts_rod = np.stack([u, _rod], 1)
pts_nut = np.stack([u, nut_profile(S_GRID)], 1)
gap = min(np.min(np.hypot(*(pts_nut[i] - pts_rod).T)) for i in range(0, len(u), 10))
print(f'thread: rod {2 * R_MAJ:.2f} / {2 * R_MIN:.2f} mm, nut {2 * _nut.max():.2f} / {2 * _nut.min():.2f} mm, '
      f'engagement {R_MAJ - _nut.min():.3f} of {DEPTH:.3f} mm, least clearance {gap:.3f} mm (wanted {THREAD_CLEAR})')
print(f'rod {ROD_L:.0f} mm over a {STACK:.0f} mm stack: {(ROD_L - STACK) / 2:.1f} mm past each plate, '
      f'thread {THREAD_L - (ROD_L - STACK) / 2:.1f} mm inside each plate hole; nut {NUT_H:.0f} mm')
print('non-manifold edges in total:', bad)
