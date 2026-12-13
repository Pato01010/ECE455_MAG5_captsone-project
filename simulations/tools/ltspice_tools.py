"""
Shared helpers for the magnetometer control-subsystem simulations.
Author: Grace Zongo

  * Symbol pin positions are read from the local LTspice symbol library
    (AppData/Local/LTspice/lib/sym), never guessed.
  * Sch      : writes .asc schematics. Parts are placed by pin position and
               joined with real wires by a grid router; net labels are kept
               for ground, supply rails and MCU control lines (see Sch).
  * check_asc: parses any .asc, rebuilds connectivity from geometry, and
               reports floating pins, dangling wire ends, lonely labels, and
               pins that sit on the middle of a wire.
  * compare_with_ltspice: exports the netlist with LTspice itself and checks
               that its connectivity matches the geometric one pin for pin.
  * run      : batch-runs a schematic in LTspice and returns .meas results.
  * read_raw : reads LTspice .raw files (binary, transient / AC / noise).
  * svg_plot : dependency-free line plots.
"""
import math
import os
import re
import shutil
import struct
import subprocess
from collections import defaultdict

import numpy as np

LTSPICE_EXE = os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe")
SYM_ROOT = os.path.expandvars(r"%LOCALAPPDATA%\LTspice\lib\sym")
SCRATCH = os.environ.get("MAG_SIM_SCRATCH", os.path.join(os.environ.get("TEMP", "."), "mag_sim_runs"))

# ----------------------------------------------------------------------------
# symbol library
# ----------------------------------------------------------------------------
_sym_cache = {}
_sym_index = None


def _read_text(path):
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or (len(raw) > 1 and raw[1:2] == b"\x00"):
        return raw.decode("utf-16", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _find_symbol_file(name, extra_dirs=()):
    global _sym_index
    rel = name.replace("\\", os.sep) + ".asy"
    for d in list(extra_dirs) + [SYM_ROOT]:
        p = os.path.join(d, rel)
        if os.path.isfile(p):
            return p
    if _sym_index is None:
        _sym_index = {}
        for root, _, files in os.walk(SYM_ROOT):
            for f in files:
                if f.lower().endswith(".asy"):
                    _sym_index.setdefault(f[:-4].lower(), os.path.join(root, f))
    base = name.replace("\\", "/").split("/")[-1].lower()
    if base in _sym_index:
        return _sym_index[base]
    raise FileNotFoundError(f"symbol {name!r} not found under {SYM_ROOT}")


def load_symbol(name, extra_dirs=()):
    key = (name.lower(), tuple(extra_dirs))
    if key in _sym_cache:
        return _sym_cache[key]
    path = _find_symbol_file(name, extra_dirs)
    pins, prefix, cur = [], None, None
    gxs, gys = [], []
    for line in _read_text(path).splitlines():
        t = line.strip().split()
        if not t:
            continue
        if t[0] in ("LINE", "RECTANGLE", "CIRCLE", "ARC") and len(t) >= 6:
            nums = [int(v) for v in t[2:] if re.fullmatch(r"-?\d+", v)]
            gxs += nums[0::2]
            gys += nums[1::2]
        if t[0] == "PIN":
            cur = {"x": int(t[1]), "y": int(t[2]), "name": None, "order": None}
            pins.append(cur)
        elif t[0] == "PINATTR" and cur is not None:
            if t[1] == "PinName":
                cur["name"] = line.strip().split(None, 2)[2]
            elif t[1] == "SpiceOrder":
                cur["order"] = int(t[2])
        elif t[0] == "SYMATTR" and t[1] == "Prefix":
            prefix = t[2]
    for i, p in enumerate(pins):
        if p["order"] is None:
            p["order"] = i + 1
    gxs += [p["x"] for p in pins]
    gys += [p["y"] for p in pins]
    bbox = (min(gxs), min(gys), max(gxs), max(gys)) if gxs else (0, 0, 0, 0)
    sym = {"path": path, "pins": pins, "prefix": prefix, "bbox": bbox}
    _sym_cache[key] = sym
    return sym


def xform(x, y, rot):
    """LTspice symbol orientation transform (screen coordinates, y down)."""
    return {
        "R0": (x, y), "R90": (-y, x), "R180": (-x, -y), "R270": (y, -x),
        "M0": (-x, y), "M90": (-y, -x), "M180": (x, -y), "M270": (y, x),
    }[rot]


# ----------------------------------------------------------------------------
# schematic writer
# ----------------------------------------------------------------------------
class Sch:
    """Schematic writer with a grid wire router.

    Every pin gets a short stub (so wires leave the symbol cleanly).  Nets are then
    joined with real wires by a Manhattan router that never overlaps or touches another
    net (it may only cross one at right angles, never bending or ending on it).
    Net labels are used only for
      * ground (the LTspice ground symbol) and the nets in `label_nets` (power rails),
      * parts of a net the router could not join with a short, clean wire, and
      * one name tag on nets that directives / expressions refer to (V(COIL_N) etc.).
    """
    STUB = 32
    G = 16                      # LTspice grid
    DEFAULT_LABEL_NETS = {"0", "VP5", "VN5", "V3A", "3V3A", "BLANK", "BLANK2", "SAMP"}

    def __init__(self, sheet=(3200, 2400), label_nets=None, max_detour=2.0, max_len=70):
        self.sheet = sheet
        self.symbols = []   # dicts
        self.texts = []     # (x,y,text,is_directive,size)
        self.intended = {}  # inst -> {pin: net}
        self.pins = []      # dict(inst, pin, net, p=(x,y), e=(x,y))
        self.label_nets = set(self.DEFAULT_LABEL_NETS if label_nets is None else label_nets)
        self.max_detour = max_detour
        self.max_len = max_len
        self.wires = []
        self.flags = []
        self.route_report = {}

    def _snap(self, v):
        return int(round(v / self.G)) * self.G

    def part(self, sym, inst, x, y, nets, value=None, rot="R0", spiceline=None,
             value2=None, stub=None, stubs=None, win_off=True, dirs=None):
        """nets: {pinname: netname}. Every pin of the symbol must be listed.
        dirs: optional {pinname: 'L'|'R'|'U'|'D'} to force a stub direction (absolute)."""
        x, y = self._snap(x), self._snap(y)
        s = load_symbol(sym)
        names = [p["name"] for p in s["pins"]]
        missing = [n for n in names if n not in nets]
        extra = [n for n in nets if n not in names]
        if missing or extra:
            raise ValueError(f"{inst} ({sym}): missing pins {missing}, unknown pins {extra}; symbol pins are {names}")
        cx = sum(p["x"] for p in s["pins"]) / len(s["pins"])
        cy = sum(p["y"] for p in s["pins"]) / len(s["pins"])
        xs = [p["x"] for p in s["pins"]]
        ys = [p["y"] for p in s["pins"]]
        for p in s["pins"]:
            px, py = xform(p["x"], p["y"], rot)
            # stub points outward from the pin's edge of the symbol; centroid rule otherwise
            if len(s["pins"]) > 2 and p["x"] == min(xs) and min(xs) != max(xs):
                ux, uy = -1, 0
            elif len(s["pins"]) > 2 and p["x"] == max(xs) and min(xs) != max(xs):
                ux, uy = 1, 0
            elif len(s["pins"]) > 2 and p["y"] == min(ys) and min(ys) != max(ys):
                ux, uy = 0, -1
            elif len(s["pins"]) > 2 and p["y"] == max(ys) and min(ys) != max(ys):
                ux, uy = 0, 1
            else:
                ux, uy = p["x"] - cx, p["y"] - cy
            dx, dy = xform(ux, uy, rot)
            if dirs and p["name"] in dirs:
                dx, dy = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}[dirs[p["name"]]]
            L = (stubs or {}).get(p["name"], stub or self.STUB)
            if abs(dx) >= abs(dy):
                ex, ey = px + (L if dx >= 0 else -L), py
            else:
                ex, ey = px, py + (L if dy >= 0 else -L)
            self.pins.append(dict(inst=inst, pin=p["name"], net=nets[p["name"]],
                                  p=(x + px, y + py), e=(x + ex, y + ey)))
        bx0, by0, bx1, by1 = s["bbox"]
        c = [xform(bx0, by0, rot), xform(bx1, by1, rot)]
        box = (x + min(c[0][0], c[1][0]), y + min(c[0][1], c[1][1]),
               x + max(c[0][0], c[1][0]), y + max(c[0][1], c[1][1]))
        self.symbols.append(dict(sym=sym, inst=inst, x=x, y=y, rot=rot, value=value,
                                 value2=value2, spiceline=spiceline, box=box))
        self.intended[inst] = dict(nets)

    # two-terminal shortcuts: a = first pin, b = second pin
    def R(self, inst, x, y, a, b, val, rot="R0", **kw):
        self.part("res", inst, x, y, {"A": a, "B": b}, val, rot, **kw)

    def C(self, inst, x, y, a, b, val, rot="R0", **kw):
        self.part("cap", inst, x, y, {"A": a, "B": b}, val, rot, **kw)

    def L(self, inst, x, y, a, b, val, rot="R0", **kw):
        self.part("ind", inst, x, y, {"A": a, "B": b}, val, rot, **kw)

    def V(self, inst, x, y, p, n, val, rot="R0", **kw):
        self.part("voltage", inst, x, y, {"+": p, "-": n}, val, rot, **kw)

    def I(self, inst, x, y, p, n, val, rot="R0", **kw):
        self.part("current", inst, x, y, {"+": p, "-": n}, val, rot, **kw)

    def B(self, inst, x, y, p, n, expr, rot="R0", **kw):
        self.part("bv", inst, x, y, {"+": p, "-": n}, expr, rot, **kw)

    def D(self, inst, x, y, anode, cathode, model, sym="diode", rot="R0", **kw):
        self.part(sym, inst, x, y, {"+": anode, "-": cathode}, model, rot, **kw)

    def E(self, inst, x, y, p, n, cp, cn, gain, rot="R0", **kw):
        self.part("e", inst, x, y, {"+": p, "-": n, "P": cp, "N": cn}, gain, rot, **kw)

    def NMOS(self, inst, x, y, d, g, s, model, rot="R0", **kw):
        self.part("nmos", inst, x, y, {"D": d, "G": g, "S": s}, model, rot, **kw)

    def SW(self, inst, x, y, a, b, cp, cn, model, rot="R0", **kw):
        self.part("sw", inst, x, y, {"A": a, "B": b, "NC+": cp, "NC-": cn}, model, rot, **kw)

    # ---- placement by pin position (h* = left-to-right, v* = top-to-bottom)
    def hR(self, inst, x, y, a, b, val, **kw):        # A at (x, y), B at (x+80, y)
        self.part("res", inst, x - 16, y + 16, {"A": a, "B": b}, val, "R270", **kw)

    def hL(self, inst, x, y, a, b, val, **kw):
        self.part("ind", inst, x - 16, y + 16, {"A": a, "B": b}, val, "R270", **kw)

    def hC(self, inst, x, y, a, b, val, **kw):        # A at (x, y), B at (x+64, y)
        self.part("cap", inst, x, y + 16, {"A": a, "B": b}, val, "R270", **kw)

    def hD(self, inst, x, y, anode, cathode, model, sym="diode", **kw):   # anode left, cathode at x+64
        self.part(sym, inst, x, y + 16, {"+": anode, "-": cathode}, model, "R270", **kw)

    def hV(self, inst, x, y, p, n, val, sym="voltage", **kw):   # + at (x, y), - at (x+80, y)
        self.part(sym, inst, x - 16, y, {"+": p, "-": n}, val, "R270", **kw)

    def hBI(self, inst, x, y, p, n, expr, **kw):     # current source: + at (x, y), - at (x+80, y)
        self.part("bi", inst, x, y, {"+": p, "-": n}, expr, "R270", **kw)

    def vR(self, inst, x, y, a, b, val, **kw):        # A at (x, y), B at (x, y+80)
        self.part("res", inst, x - 16, y - 16, {"A": a, "B": b}, val, "R0", **kw)

    def vL(self, inst, x, y, a, b, val, **kw):
        self.part("ind", inst, x - 16, y - 16, {"A": a, "B": b}, val, "R0", **kw)

    def vC(self, inst, x, y, a, b, val, **kw):        # A at (x, y), B at (x, y+64)
        self.part("cap", inst, x - 16, y, {"A": a, "B": b}, val, "R0", **kw)

    def vD(self, inst, x, y, top, bottom, model, sym="diode", cathode_top=False, **kw):
        """Vertical diode, top pin at (x, y), bottom pin at (x, y+64)."""
        if cathode_top:
            self.part(sym, inst, x + 16, y + 64, {"+": bottom, "-": top}, model, "R180", **kw)
        else:
            self.part(sym, inst, x - 16, y, {"+": top, "-": bottom}, model, "R0", **kw)

    def vV(self, inst, x, y, top, bottom, val, sym="voltage", plus_top=True, **kw):
        """Vertical source, top pin at (x, y), bottom pin at (x, y+80)."""
        if plus_top:
            self.part(sym, inst, x, y - 16, {"+": top, "-": bottom}, val, "R0", **kw)
        else:
            self.part(sym, inst, x, y + 96, {"+": bottom, "-": top}, val, "R180", **kw)

    def vBI(self, inst, x, y, p, n, expr, **kw):     # + at (x, y), - at (x, y+80)
        self.part("bi", inst, x, y, {"+": p, "-": n}, expr, "R0", **kw)

    def vE(self, inst, x, y, p, n, cp, cn, gain, **kw):   # + (x,y), - (x,y+80), P (x-48,y+16), N (x-48,y+64)
        self.part("e", inst, x, y - 16, {"+": p, "-": n, "P": cp, "N": cn}, gain, "R0", **kw)

    def nmos_at_drain(self, inst, x, y, d, g, s_, model, **kw):  # D (x,y), G (x-48,y+80), S (x,y+96)
        self.part("nmos", inst, x - 48, y, {"D": d, "G": g, "S": s_}, model, "R0", **kw)

    def opamp5(self, sym, inst, x, y, inp, inn, out, vp, vn, value=None, **kw):
        """5-pin op-amp placed by its In- pin at (x, y): In+ (x, y+32), V+ (x+32, y-16),
        V- (x+32, y+48), OUT (x+64, y+16)."""
        self.part(sym, inst, x + 32, y - 48, {"In+": inp, "In-": inn, "V+": vp, "V-": vn, "OUT": out},
                  value or sym.split("\\")[-1], "R0", **kw)

    def directive(self, text, x, y, size=2):
        self.texts.append((x, y, text, True, size))

    def comment(self, text, x, y, size=2):
        self.texts.append((x, y, text, False, size))

    # ------------------------------------------------------------------ routing
    def _cells(self, a, b):
        g = self.G
        (x0, y0), (x1, y1) = (a[0] // g, a[1] // g), (b[0] // g, b[1] // g)
        n = max(abs(x1 - x0), abs(y1 - y0))
        return [(x0 + (x1 - x0) * k // max(n, 1), y0 + (y1 - y0) * k // max(n, 1)) for k in range(n + 1)]

    def collisions(self):
        """Stubs / pins of two different nets on the same grid point are a short."""
        owner, bad = {}, []
        for p in self.pins:
            for c in self._cells(p["p"], p["e"]):
                prev = owner.get(c)
                if prev and prev[0] != p["net"]:
                    bad.append(f"{(c[0]*self.G, c[1]*self.G)}: {p['inst']}.{p['pin']} ({p['net']}) "
                               f"touches {prev[1]} ({prev[0]})")
                else:
                    owner[c] = (p["net"], f"{p['inst']}.{p['pin']}")
        return bad

    def _route(self):
        import heapq
        G = self.G
        blocked, near = set(), set()
        for s in self.symbols:
            x0, y0, x1, y1 = s["box"]
            for gx in range(-(-x0 // G), x1 // G + 1):
                for gy in range(-(-y0 // G), y1 // G + 1):
                    blocked.add((gx, gy))
            for gx in range(-(-x0 // G) - 1, x1 // G + 2):
                for gy in range(-(-y0 // G) - 1, y1 // G + 2):
                    near.add((gx, gy))
        stub_inner = {}       # cell -> net, for pin stub cells other than the stub end
        occ = {}          # cell -> {net: {"dirs": set, "hard": bool}}

        def put(c, net, d, hard):
            e = occ.setdefault(c, {}).setdefault(net, {"dirs": set(), "hard": False})
            if d:
                e["dirs"].add(d)
            e["hard"] = e["hard"] or hard

        by_net = {}
        for p in self.pins:
            cells = self._cells(p["p"], p["e"])
            d = "H" if p["p"][1] == p["e"][1] else "V"
            for c in cells:
                put(c, p["net"], d, True)          # stubs: never crossed by other nets
            for c in cells[:-1]:
                stub_inner[c] = p["net"]
            by_net.setdefault(p["net"], []).append(p)

        text_blob = " ".join([t[2] for t in self.texts] +
                             [str(s.get("value") or "") + " " + str(s.get("spiceline") or "") for s in self.symbols]).upper()

        wires, flags = [], []
        for p in self.pins:
            wires.append((*p["p"], *p["e"]))

        def span(net):
            ps = by_net[net]
            xs = [q["e"][0] for q in ps]
            ys = [q["e"][1] for q in ps]
            return (max(xs) - min(xs)) + (max(ys) - min(ys))

        dirs = {(1, 0): "H", (-1, 0): "H", (0, 1): "V", (0, -1): "V"}
        report = {}
        for net in sorted(by_net, key=span):
            terms = by_net[net]
            max_len = self.max_len
            if net in self.label_nets:
                if net != "0":
                    for q in terms:
                        flags.append((*q["e"], net))
                    report[net] = "label (rail)"
                    continue
                max_len = 4          # ground: join only pins that sit right next to each other
            if len(terms) == 1:
                flags.append((*terms[0]["e"], net))
                report[net] = "single pin, label"
                continue
            own = {}                                        # cell -> tree id
            trees = []
            order = [terms[0]]
            rest = terms[1:]
            tid = 0
            def add_own(q, t):
                own[self._cells(q["p"], q["e"])[-1]] = t
            add_own(terms[0], 0)
            trees.append([terms[0]])
            while rest:
                # nearest remaining terminal to anything already drawn for this net
                def dist(q):
                    ex, ey = q["e"][0] // G, q["e"][1] // G
                    return min(abs(ex - a) + abs(ey - b) for (a, b) in own)
                rest.sort(key=dist)
                q = rest.pop(0)
                d0 = dist(q)
                start = (q["e"][0] // G, q["e"][1] // G)
                path = None
                if start in own:                       # terminals already touch
                    trees[own[start]].append(q)
                    continue
                my_stub = set(self._cells(q["p"], q["e"])[:-1])
                if d0 <= max_len:
                    xs = [a for a, _ in own] + [start[0]]
                    ys = [b for _, b in own] + [start[1]]
                    lo_x, hi_x = min(xs) - 12, max(xs) + 12
                    lo_y, hi_y = min(ys) - 12, max(ys) + 12
                    limit = self.max_detour * d0 + 16
                    pq = [(0, start, None, None)]
                    best = {(start, None): 0}
                    prev = {}
                    while pq:
                        cost, c, dvec, lock = heapq.heappop(pq)
                        if cost > limit:
                            break
                        if c != start and c in own and not (set(occ.get(c, {})) - {net}):
                            # reached this net; back-track
                            path = [c]
                            key = (c, dvec)
                            while key in prev:
                                key = prev[key]
                                path.append(key[0])
                            path.reverse()
                            break
                        for v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if lock and v != dvec:
                                continue
                            n = (c[0] + v[0], c[1] + v[1])
                            if not (lo_x <= n[0] <= hi_x and lo_y <= n[1] <= hi_y):
                                continue
                            others = {k: e for k, e in occ.get(n, {}).items() if k != net}
                            if n in my_stub or stub_inner.get(n) == net:
                                continue
                            if n in blocked and n not in own:
                                continue
                            nlock = False
                            step = 1
                            if others:
                                if len(others) > 1 or any(e["hard"] for e in others.values()):
                                    continue
                                od = next(iter(others.values()))["dirs"]
                                if od != ({"V"} if dirs[v] == "H" else {"H"}):
                                    continue
                                nlock = True          # must go straight through a crossing
                                step += 4
                            if dvec is not None and v != dvec:
                                step += 3
                            if n in near and n not in own:
                                step += 2
                            if c == start and dvec is None:
                                # leave the stub end in the stub's own direction when possible
                                sd = (q["e"][0] - q["p"][0], q["e"][1] - q["p"][1])
                                sv = ((sd[0] > 0) - (sd[0] < 0), (sd[1] > 0) - (sd[1] < 0))
                                if v != sv:
                                    step += 2
                            nc = cost + step
                            key = (n, v)
                            if nc < best.get(key, 1e18):
                                best[key] = nc
                                prev[key] = (c, dvec)
                                heapq.heappush(pq, (nc, n, v, nlock))
                if path:
                    t = own[path[-1]]
                    trees[t].append(q)
                    add_own(q, t)
                    # record cells and wire segments
                    pts = [path[0]]
                    for i in range(1, len(path) - 1):
                        a, b, cc = path[i - 1], path[i], path[i + 1]
                        if (b[0] - a[0], b[1] - a[1]) != (cc[0] - b[0], cc[1] - b[1]):
                            pts.append(b)
                    pts.append(path[-1])
                    for i in range(len(path)):
                        c = path[i]
                        if i > 0:
                            d = dirs[(c[0] - path[i-1][0], c[1] - path[i-1][1])]
                            put(c, net, d, c in pts)
                            put(path[i-1], net, d, path[i-1] in pts)
                        own[c] = t
                    for a, b in zip(pts[:-1], pts[1:]):
                        wires.append((a[0] * G, a[1] * G, b[0] * G, b[1] * G))
                else:
                    tid = len(trees)
                    trees.append([q])
                    add_own(q, tid)
            named = re.search(r"(?<![A-Z0-9_])" + re.escape(net.upper()) + r"(?![A-Z0-9_])", text_blob)
            if net == "0" or len(trees) > 1 or named:
                for tr in trees:
                    q = tr[0]
                    flags.append((*q["e"], net))
            report[net] = f"{len(terms)} pins, {len(trees)} wired group(s)" + (", named" if named else "")
        self.wires, self.flags, self.route_report = wires, flags, report

    def save(self, path):
        bad = self.collisions()
        if bad:
            raise ValueError("schematic collision:\n  " + "\n  ".join(bad[:20]))
        self._route()
        ys = [w[1] for w in self.wires] + [w[3] for w in self.wires] + [s["box"][3] for s in self.symbols]
        xs = [w[0] for w in self.wires] + [w[2] for w in self.wires] + [s["box"][2] for s in self.symbols]
        texts = self.texts
        if texts:
            shift = self._snap(max(ys) + 96) - min(t[1] for t in texts)     # notes go right below the drawing
            texts = [(x, y + shift, t, d, sz) for x, y, t, d, sz in texts]
        sheet_w = max(self.sheet[0], self._snap(max(xs) + 400))
        sheet_h = max(self.sheet[1], self._snap(max([y for _, y, *_ in texts] + ys) + 200))
        out = ["Version 4.1", f"SHEET 1 {sheet_w} {sheet_h}"]
        for w in self.wires:
            out.append("WIRE %d %d %d %d" % w)
        for x, y, n in self.flags:
            out.append(f"FLAG {x} {y} {n}")
        for s in self.symbols:
            out.append(f"SYMBOL {s['sym']} {s['x']} {s['y']} {s['rot']}")
            out.append(f"SYMATTR InstName {s['inst']}")
            if s["value"] is not None:
                out.append(f"SYMATTR Value {s['value']}")
            if s["value2"] is not None:
                out.append(f"SYMATTR Value2 {s['value2']}")
            if s["spiceline"] is not None:
                out.append(f"SYMATTR SpiceLine {s['spiceline']}")
        for x, y, t, d, size in texts:
            body = t.replace("\n", "\\n")
            out.append(f"TEXT {x} {y} Left {size} {'!' if d else ';'}{body}")
        with open(path, "w", newline="\r\n", encoding="latin-1") as f:
            f.write("\n".join(out) + "\n")
        return path


# ----------------------------------------------------------------------------
# geometric checker
# ----------------------------------------------------------------------------
def parse_asc(path):
    txt = _read_text(path)
    wires, flags, syms, cur = [], [], [], None
    for line in txt.splitlines():
        t = line.strip().split()
        if not t:
            continue
        if t[0] == "WIRE":
            wires.append(tuple(int(v) for v in t[1:5]))
        elif t[0] == "FLAG":
            flags.append((int(t[1]), int(t[2]), t[3]))
        elif t[0] == "SYMBOL":
            cur = {"sym": t[1], "x": int(t[2]), "y": int(t[3]), "rot": t[4], "inst": None, "value": None}
            syms.append(cur)
        elif t[0] == "SYMATTR" and cur is not None:
            parts = line.strip().split(None, 2)
            if parts[1] == "InstName":
                cur["inst"] = parts[2]
            elif parts[1] == "Value":
                cur["value"] = parts[2] if len(parts) > 2 else ""
    return wires, flags, syms


def _on_segment(px, py, w):
    x1, y1, x2, y2 = w
    if (px, py) in ((x1, y1), (x2, y2)):
        return False
    if x1 == x2 == px:
        return min(y1, y2) < py < max(y1, y2)
    if y1 == y2 == py:
        return min(x1, x2) < px < max(x1, x2)
    if (x2 - x1) * (py - y1) == (y2 - y1) * (px - x1):   # diagonal wire
        return min(x1, x2) < px < max(x1, x2) and min(y1, y2) < py < max(y1, y2)
    return False


def check_asc(path, extra_sym_dirs=()):
    wires, flags, syms = parse_asc(path)
    extra = list(extra_sym_dirs) + [os.path.dirname(os.path.abspath(path))]
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    endpoints = defaultdict(int)
    for w in wires:
        a, b = (w[0], w[1]), (w[2], w[3])
        union(a, b)
        endpoints[a] += 1
        endpoints[b] += 1
    # T-junctions: a wire end on the interior of another wire
    tee = set()
    for w in wires:
        for e in ((w[0], w[1]), (w[2], w[3])):
            for o in wires:
                if o is not w and _on_segment(e[0], e[1], o):
                    union(e, (o[0], o[1]))
                    tee.add(e)
    pins = []  # (inst, pinname, order, point, sym prefix)
    for s in syms:
        sym = load_symbol(s["sym"], extra)
        for p in sym["pins"]:
            dx, dy = xform(p["x"], p["y"], s["rot"])
            pt = (s["x"] + dx, s["y"] + dy)
            pins.append((s["inst"], p["name"], p["order"], pt, sym["prefix"], s["sym"]))
            find(pt)
    pin_pts = defaultdict(list)
    for pn in pins:
        pin_pts[pn[3]].append(pn)
    flag_pts = defaultdict(list)
    for x, y, n in flags:
        flag_pts[(x, y)].append(n)
        find((x, y))
    # pins touching each other connect
    # labels with the same name connect
    byname = defaultdict(list)
    for x, y, n in flags:
        byname[n].append((x, y))
    for n, pts in byname.items():
        for p in pts[1:]:
            union(pts[0], p)

    problems = []
    pin_mid_wire = []
    for inst, pname, order, pt, pre, sname in pins:
        touches = endpoints[pt] + len(flag_pts[pt]) + (len(pin_pts[pt]) - 1)
        if touches == 0:
            if any(_on_segment(pt[0], pt[1], w) for w in wires):
                pin_mid_wire.append(f"{inst}.{pname} at {pt} sits on the middle of a wire")
            else:
                problems.append(f"FLOATING PIN {inst}.{pname} at {pt}")
    for pt, cnt in endpoints.items():
        others = cnt - 1 + len(flag_pts[pt]) + len(pin_pts[pt]) + (1 if pt in tee else 0)
        if others == 0:
            problems.append(f"DANGLING WIRE END at {pt}")
    for (x, y), names in flag_pts.items():
        if endpoints[(x, y)] == 0 and not pin_pts[(x, y)] and len(byname[names[0]]) < 2:
            problems.append(f"LONELY LABEL {names[0]} at {(x, y)}")

    # name nets
    root_names = defaultdict(set)
    for x, y, n in flags:
        root_names[find((x, y))].add(n)
    for r, ns in root_names.items():
        if len(ns) > 1:
            problems.append(f"SHORT: labels {sorted(ns)} are on the same net")
    netname, auto = {}, 0
    conn = {}
    for inst, pname, order, pt, pre, sname in pins:
        r = find(pt)
        if r not in netname:
            ns = root_names.get(r)
            if ns:
                netname[r] = sorted(ns)[0]
            else:
                auto += 1
                netname[r] = f"_n{auto}"
        conn.setdefault(inst, {})[pname] = netname[r]
    return {
        "file": path, "symbols": len(syms), "pins": len(pins), "wires": len(wires),
        "wire_ends": sum(endpoints.values()), "flags": len(flags),
        "problems": problems, "warnings": pin_mid_wire, "conn": conn,
        "pin_order": {p[0]: None for p in pins},
        "_pins": pins,
    }


def export_netlist(asc_path):
    """Use LTspice itself to netlist the schematic. Returns the .net text."""
    work = os.path.join(SCRATCH, "netlist")
    os.makedirs(work, exist_ok=True)
    base = os.path.splitext(os.path.basename(asc_path))[0]
    dst = os.path.join(work, base + ".asc")
    shutil.copy(asc_path, dst)
    net = os.path.join(work, base + ".net")
    if os.path.exists(net):
        os.remove(net)
    subprocess.run([LTSPICE_EXE, "-netlist", dst], check=False, timeout=120)
    return _read_text(net)


def _parse_net_elements(net_text):
    elems = {}
    lines = []
    for raw in net_text.splitlines():
        if raw.startswith("+") and lines:
            lines[-1] += " " + raw[1:]
        else:
            lines.append(raw)
    for l in lines:
        s = l.strip().replace(SECT, "")
        if not s or s[0] in "*.;":
            continue
        tok = s.split()
        elems[tok[0].lower().replace(SECT, "")] = tok[1:]
    return elems


def compare_with_ltspice(asc_path, report=None):
    """Check LTspice's own netlist against the geometric connectivity."""
    report = report or check_asc(asc_path)
    elems = _parse_net_elements(export_netlist(asc_path))
    mism, mapping = [], {}
    by_inst = defaultdict(list)
    for inst, pname, order, pt, pre, sname in report["_pins"]:
        by_inst[inst].append((order, pname, pre))
    for inst, plist in by_inst.items():
        plist.sort()
        pre = (plist[0][2] or "").lower()
        key = inst.lower()
        cand = [key, pre + key] if not key.startswith(pre) else [key]
        tok = next((elems[c] for c in cand if c in elems), None)
        if tok is None:
            mism.append(f"{inst}: not found in LTspice netlist")
            continue
        for i, (order, pname, _) in enumerate(plist):
            lt = tok[order - 1]      # LTspice fills skipped SpiceOrder slots with MP_xx pins
            mine = report["conn"][inst][pname]
            if mine.startswith("_n"):
                if mapping.setdefault(mine, lt) != lt:
                    mism.append(f"{inst}.{pname}: {lt} vs {mapping[mine]}")
            elif lt.lower() != mine.lower():
                mism.append(f"{inst}.{pname}: LTspice says {lt}, geometry says {mine}")
    return mism


def verify(asc_path, intended=None):
    r = check_asc(asc_path)
    mism = compare_with_ltspice(asc_path, r)
    if intended:
        # nets joined only by wires have no name in the drawing (_nX); they must map one-to-one
        fwd, back = {}, {}
        for inst, nets in intended.items():
            for pin, net in nets.items():
                got = r["conn"].get(inst, {}).get(pin)
                if got is not None and got.startswith("_n"):
                    if fwd.setdefault(net, got) != got or back.setdefault(got, net) != net:
                        mism.append(f"INTENT {inst}.{pin}: wanted {net}, drawing joins it to {got} "
                                    f"(already {back.get(got)} / {fwd.get(net)})")
                elif got != net:
                    mism.append(f"INTENT {inst}.{pin}: wanted {net}, got {got}")
    r["netlist_mismatches"] = mism
    r["ok"] = not r["problems"] and not mism
    return r


def summary_line(r):
    return (f"{os.path.basename(r['file'])}: {r['symbols']} symbols, {r['pins']} pins, "
            f"{r['wires']} wires ({r['wire_ends']} wire ends), {r['flags']} labels -> "
            f"{len(r['problems'])} connection problems, {len(r['warnings'])} warnings, "
            f"{len(r.get('netlist_mismatches', []))} netlist mismatches")


# ----------------------------------------------------------------------------
# running LTspice
# ----------------------------------------------------------------------------
def run(sim_path, copy_back_log=True, timeout=1800):
    """Batch-run an .asc or .cir in a scratch copy. Returns dict with meas, log text, raw path."""
    folder = os.path.dirname(os.path.abspath(sim_path))
    tag = os.path.basename(folder)
    work = os.path.join(SCRATCH, "run", tag)
    os.makedirs(work, exist_ok=True)
    for f in os.listdir(folder):
        if f.lower().endswith((".asc", ".cir", ".net", ".lib", ".sub", ".txt", ".asy", ".pwl", ".inc")):
            shutil.copy(os.path.join(folder, f), work)
    base, ext = os.path.splitext(os.path.basename(sim_path))
    target = os.path.join(work, base + ext)
    if ext.lower() == ".asc":
        net = os.path.join(work, base + ".net")
        if os.path.exists(net):
            os.remove(net)
        subprocess.run([LTSPICE_EXE, "-netlist", target], check=False, timeout=120)
        target = net
    for suffix in (".log", ".raw", ".op.raw"):
        p = os.path.join(work, base + suffix)
        if os.path.exists(p):
            os.remove(p)
    timed_out = False
    try:
        subprocess.run([LTSPICE_EXE, "-b", target], check=False, timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
    logp = os.path.join(work, base + ".log")
    log = _read_text(logp) if os.path.exists(logp) else ""
    if copy_back_log and log:
        with open(os.path.join(folder, base + ".log"), "w", encoding="utf-8") as f:
            f.write(log)
    return {"log": log, "meas": parse_meas(log), "raw": os.path.join(work, base + ".raw"),
            "steps": step_params(log), "timed_out": timed_out,
            "errors": [l for l in log.splitlines() if re.search(r"error|fatal|singular|timestep too small|failed", l, re.I)]}


SECT = "\u00a7"  # LTspice inserts this between prefix and instance name
def step_params(log):
    """List of {param: value} per .step run, in run order, read from the LTspice log."""
    out = []
    for l in log.splitlines():
        if l.startswith(".step "):
            d = {}
            for kv in l[6:].split():
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    try:
                        d[k.lower()] = float(v)
                    except ValueError:
                        d[k.lower()] = _spice_num(v)
            out.append(d)
    return out


def steps_for(sim_path):
    """Run parameters for a simulation, read from the .log saved next to it."""
    return step_params(_read_text(os.path.splitext(sim_path)[0] + ".log"))


def _spice_num(v):
    m = re.match(r"([-+]?[\d.]+(?:e[-+]?\d+)?)(meg|[fpnumk])?", v.lower())
    if not m:
        return v
    mult = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "meg": 1e6}.get(m.group(2), 1)
    return float(m.group(1)) * mult


_num = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _meas_value(v):
    """Numeric value of one .meas result; AC results '(x dB, y deg)' become linear magnitude."""
    m = re.search(r"\((" + _num + r")dB,(" + _num + r")", v)
    if m:
        return 10 ** (float(m.group(1)) / 20)
    m = re.search(r"=\s*(" + _num + ")", v) or re.search(r"(" + _num + ")", v)
    return float(m.group(1)) if m else float("nan")


def parse_meas(log):
    """Returns {name: value} for single runs, {name: [values...]} for .step runs."""
    res = {}
    lines = log.splitlines()
    i = 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^Measurement:\s*(\S+)", l)
        if m:
            name = m.group(1).lower()
            vals = []
            i += 1
            while i < len(lines) and not lines[i].strip():   # copied-back logs double their newlines
                i += 1
            i += 1                                           # the "step  AVG(...)  FROM  TO" header
            while i < len(lines):
                if not lines[i].strip():
                    i += 1
                    continue
                if not re.match(r"^\s+\d+\s", lines[i]):
                    break
                parts = lines[i].split("\t")
                v = parts[1].strip() if len(parts) > 1 else ""
                vals.append(_meas_value(v))
                i += 1
            res[name] = vals
            continue
        m = re.match(r"^(\w+):\s.*=", l)
        if m and not l.startswith(("Measurement", "Total", "Direct", "Files", "Start")):
            name = m.group(1).lower()
            rhs = l.split(":", 1)[1]
            # LTspice writes " AT <time>" (upper case) for WHEN measurements, where the time is the
            # result, and " at <x>" (lower case) for FIND, where the value before it is the result.
            at = re.search(r"\sAT\s+(" + _num + ")", rhs)
            if at and name not in ("options", "warning"):
                res[name] = float(at.group(1))
                i += 1
                continue
            core = re.split(r"\s(?:FROM|AT|TO)\s", rhs)[0]
            if name not in ("options", "warning"):
                res[name] = _meas_value(core.split("=")[-1] if "=" in core else core)
        elif re.match(r"^(\w+):\s.*FAILED", l) or re.match(r"^(\w+):.*not found", l):
            res[l.split(":")[0].lower()] = float("nan")
        i += 1
    return res


# ----------------------------------------------------------------------------
# raw file reader
# ----------------------------------------------------------------------------
def read_raw(path, max_points=None):
    """max_points decimates while reading: the binary body is memory-mapped and only every
    stride-th point is copied, so a multi-gigabyte transient can be plotted on a small machine.
    Use it for slow signals only; a decimated record must not be used for spectra."""
    # header is UTF-16LE up to "Binary:\n"
    marker = "Binary:\n".encode("utf-16-le")
    with open(path, "rb") as fh:
        head = fh.read(1 << 20)
    idx = head.find(marker)
    if idx < 0:
        raise ValueError("only binary raw files are supported")
    header = head[:idx].decode("utf-16-le")
    body_off = idx + len(marker)
    h = {}
    varlines, invars = [], False
    for line in header.splitlines():
        if invars:
            if line.startswith("\t") or re.match(r"^\s+\d+", line):
                varlines.append(line.split())
                continue
            invars = False
        if line.startswith("Variables:"):
            invars = True
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            h[k.strip()] = v.strip()
    nvars = int(h["No. Variables"])
    npts = int(h["No. Points"])
    flags = h.get("Flags", "").lower()
    names = [v[1] for v in varlines[:nvars]]
    steps = None
    stride = max(1, -(-npts // max_points)) if max_points else 1
    if "complex" in flags:
        arr = np.memmap(path, dtype=np.complex128, mode="r", offset=body_off,
                        shape=(npts, nvars))[::stride]
        cols = {n: np.asarray(arr[:, i]) for i, n in enumerate(names)}
        cols[names[0]] = cols[names[0]].real
    else:
        if "double" in flags:
            arr = np.memmap(path, dtype=np.float64, mode="r", offset=body_off,
                            shape=(npts, nvars))[::stride]
            cols = {n: np.asarray(arr[:, i]) for i, n in enumerate(names)}
        else:
            rec = np.dtype([("t", "<f8")] + [(f"v{i}", "<f4") for i in range(1, nvars)])
            arr = np.memmap(path, dtype=rec, mode="r", offset=body_off, shape=(npts,))[::stride]
            cols = {names[0]: np.abs(np.asarray(arr["t"]))}
            for i in range(1, nvars):
                cols[names[i]] = np.asarray(arr[f"v{i}"]).astype(np.float64)
    if "complex" not in flags and h.get("Offset"):
        cols[names[0]] = cols[names[0]] + float(h["Offset"])
    x = cols[names[0]]
    # split .step runs where the sweep variable restarts
    if "stepped" in flags and len(x) > 1:
        d = np.diff(x)
        if "complex" in flags or h.get("Plotname", "").lower().startswith(("ac", "noise")):
            starts = [0] + list(np.where(d < 0)[0] + 1)
        else:
            starts = [0] + list(np.where(d < 0)[0] + 1)
        steps = starts
    return {"names": names, "cols": cols, "header": h, "steps": steps, "x": x}


def step_slices(raw):
    n = len(raw["x"])
    s = raw["steps"] or [0]
    s = list(s) + [n]
    return [slice(s[i], s[i + 1]) for i in range(len(s) - 1)]


def col(raw, name):
    for k, v in raw["cols"].items():
        if k.lower() == name.lower():
            return v
    raise KeyError(f"{name} not in {raw['names']}")


# ----------------------------------------------------------------------------
# SVG plotting (no third-party dependencies, no metadata)
# ----------------------------------------------------------------------------
PALETTE = ["#1f5fa8", "#c2410c", "#15803d", "#7c3aed", "#b91c1c", "#0e7490", "#a16207", "#4b5563", "#be185d"]


def _nice_ticks(lo, hi, n=6):
    if hi <= lo:
        hi = lo + 1
    span = hi - lo
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    first = math.ceil(lo / step) * step
    ticks = []
    v = first
    while v <= hi + step * 1e-9:
        ticks.append(0.0 if abs(v) < step * 1e-9 else v)
        v += step
    return ticks


def _fmt(v):
    a = abs(v)
    if a == 0:
        return "0"
    if a >= 1e4 or a < 1e-3:
        return f"{v:.3g}"
    return f"{v:.6g}"


def svg_plot(path, series, title, xlabel, ylabel, logx=False, logy=False,
             xlim=None, ylim=None, width=860, height=480, hlines=(), vlines=(), note=None):
    """series: list of (label, x, y). Writes a standalone SVG."""
    L, R, T, B = 78, 24, 44, 64
    W, H = width - L - R, height - T - B
    xs = np.concatenate([np.asarray(s[1], float) for s in series])
    ys = np.concatenate([np.asarray(s[2], float) for s in series])
    ok = np.isfinite(xs) & np.isfinite(ys)
    if logx:
        ok &= xs > 0
    if logy:
        ok &= ys > 0
    x0, x1 = xlim if xlim else (xs[ok].min(), xs[ok].max())
    y0, y1 = ylim if ylim else (ys[ok].min(), ys[ok].max())
    if not ylim and not logy:
        pad = 0.05 * (y1 - y0 or 1)
        y0, y1 = y0 - pad, y1 + pad
    fx = (lambda v: math.log10(v)) if logx else (lambda v: v)
    fy = (lambda v: math.log10(v)) if logy else (lambda v: v)
    X0, X1, Y0, Y1 = fx(x0), fx(x1), fy(y0), fy(y1)

    def px(v):
        return L + (fx(v) - X0) / (X1 - X0) * W

    def py(v):
        return T + H - (fy(v) - Y0) / (Y1 - Y0) * H

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif" font-size="12">',
         f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
         f'<text x="{L}" y="24" font-size="15" font-weight="bold" fill="#111">{_esc(title)}</text>']
    # grid
    if logx:
        xt = [10 ** k for k in range(math.floor(X0), math.ceil(X1) + 1) if X0 - 1e-9 <= k <= X1 + 1e-9]
        minor = [m * 10 ** k for k in range(math.floor(X0), math.ceil(X1) + 1) for m in range(2, 10)
                 if X0 <= math.log10(m * 10 ** k) <= X1]
        for v in minor:
            o.append(f'<line x1="{px(v):.1f}" y1="{T}" x2="{px(v):.1f}" y2="{T+H}" stroke="#eee"/>')
    else:
        xt = _nice_ticks(x0, x1)
    yt = ([10 ** k for k in range(math.floor(Y0), math.ceil(Y1) + 1) if Y0 - 1e-9 <= k <= Y1 + 1e-9]
          if logy else _nice_ticks(y0, y1))
    for v in xt:
        o.append(f'<line x1="{px(v):.1f}" y1="{T}" x2="{px(v):.1f}" y2="{T+H}" stroke="#ddd"/>')
        o.append(f'<text x="{px(v):.1f}" y="{T+H+18}" text-anchor="middle" fill="#333">{_fmt(v)}</text>')
    for v in yt:
        o.append(f'<line x1="{L}" y1="{py(v):.1f}" x2="{L+W}" y2="{py(v):.1f}" stroke="#ddd"/>')
        o.append(f'<text x="{L-6}" y="{py(v)+4:.1f}" text-anchor="end" fill="#333">{_fmt(v)}</text>')
    for v, lab in hlines:
        if y0 <= v <= y1:
            o.append(f'<line x1="{L}" y1="{py(v):.1f}" x2="{L+W}" y2="{py(v):.1f}" stroke="#555" stroke-dasharray="5,4"/>')
            o.append(f'<text x="{L+W-4}" y="{py(v)-4:.1f}" text-anchor="end" fill="#555">{_esc(lab)}</text>')
    for v, lab in vlines:
        if x0 <= v <= x1:
            o.append(f'<line x1="{px(v):.1f}" y1="{T}" x2="{px(v):.1f}" y2="{T+H}" stroke="#555" stroke-dasharray="5,4"/>')
            o.append(f'<text x="{px(v)+4:.1f}" y="{T+14}" fill="#555">{_esc(lab)}</text>')
    o.append(f'<rect x="{L}" y="{T}" width="{W}" height="{H}" fill="none" stroke="#333"/>')
    o.append(f'<clipPath id="c"><rect x="{L}" y="{T}" width="{W}" height="{H}"/></clipPath>')
    for i, (lab, x, y) in enumerate(series):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        m = np.isfinite(x) & np.isfinite(y)
        if logx:
            m &= x > 0
        if logy:
            m &= y > 0
        x, y = x[m], y[m]
        if len(x) > 4000:  # decimate with min/max envelope to keep files small
            n = 2000
            edges = np.linspace(0, len(x), n + 1).astype(int)
            xx, yy = [], []
            for a, b in zip(edges[:-1], edges[1:]):
                if b <= a:
                    continue
                seg = y[a:b]
                j0, j1 = a + int(np.argmin(seg)), a + int(np.argmax(seg))
                for j in sorted((j0, j1)):
                    xx.append(x[j]); yy.append(y[j])
            x, y = np.array(xx), np.array(yy)
        pts = " ".join(f"{px(a):.1f},{py(min(max(b, y0 if not logy else y0), y1)):.1f}" for a, b in zip(x, y))
        c = PALETTE[i % len(PALETTE)]
        o.append(f'<polyline clip-path="url(#c)" fill="none" stroke="{c}" stroke-width="1.6" points="{pts}"/>')
    # legend
    ly = T + 8
    for i, (lab, _, _) in enumerate(series):
        if not lab:
            continue
        c = PALETTE[i % len(PALETTE)]
        o.append(f'<line x1="{L+W-190}" y1="{ly+6+i*16}" x2="{L+W-170}" y2="{ly+6+i*16}" stroke="{c}" stroke-width="3"/>')
        o.append(f'<text x="{L+W-165}" y="{ly+10+i*16}" fill="#222">{_esc(lab)}</text>')
    o.append(f'<text x="{L+W/2}" y="{height-18}" text-anchor="middle" fill="#111">{_esc(xlabel)}</text>')
    o.append(f'<text transform="translate(18 {T+H/2}) rotate(-90)" text-anchor="middle" fill="#111">{_esc(ylabel)}</text>')
    if note:
        o.append(f'<text x="{L}" y="{height-4}" fill="#666" font-size="11">{_esc(note)}</text>')
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(o))
    return path


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
