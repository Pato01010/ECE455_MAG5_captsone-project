"""Minimal LTspice .asc -> SPICE netlist converter for res/cap/ind/voltage/opamp2."""
import sys, re

PINS = {  # R0 pin offsets
    'res': [(16, 16), (16, 96)],
    'cap': [(16, 0), (16, 64)],
    'ind': [(16, 16), (16, 96)],
    'voltage': [(0, 16), (0, 96)],
    'opamp2': [(-32, 80), (-32, 48), (0, 32), (0, 96), (32, 64)],  # in+ in- v+ v- out
}

def rot(p, r):
    x, y = p
    mir = r.startswith('M')
    ang = int(r[1:])
    if mir:
        x = -x
    for _ in range(ang // 90):
        x, y = -y, x
    return x, y

def main(path):
    txt = open(path, encoding='latin-1').read().splitlines()
    wires, flags, syms, texts = [], {}, [], []
    cur = None
    for ln in txt:
        t = ln.split()
        if not t:
            continue
        if t[0] == 'WIRE':
            wires.append(tuple(map(int, t[1:5])))
        elif t[0] == 'FLAG':
            flags[(int(t[1]), int(t[2]))] = t[3]
        elif t[0] == 'SYMBOL':
            cur = {'type': t[1].split('\\')[-1], 'x': int(t[2]), 'y': int(t[3]), 'r': t[4], 'attr': {}}
            syms.append(cur)
        elif t[0] == 'SYMATTR' and cur is not None:
            cur['attr'][t[1]] = ' '.join(t[2:])
        elif t[0] == 'TEXT':
            m = re.match(r'TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+(.*)', ln)
            if m:
                texts.append(m.group(1))
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        parent[find(a)] = find(b)
    pts = set()
    for x1, y1, x2, y2 in wires:
        union((x1, y1), (x2, y2)); pts |= {(x1, y1), (x2, y2)}
    # T-junctions: endpoint lying on segment interior
    allpts = set(pts) | set(flags)
    for s in syms:
        for p in PINS.get(s['type'], []):
            dx, dy = rot(p, s['r'])
            s.setdefault('pins', []).append((s['x'] + dx, s['y'] + dy))
            allpts.add(s['pins'][-1])
    for p in allpts:
        for x1, y1, x2, y2 in wires:
            if (x1 == x2 == p[0] and min(y1, y2) < p[1] < max(y1, y2)) or \
               (y1 == y2 == p[1] and min(x1, x2) < p[0] < max(x1, x2)):
                union(p, (x1, y1))
    names = {}
    for p, n in flags.items():
        r = find(p)
        if r in names and names[r] != n:
            print(f'* WARNING: nets {names[r]} and {n} shorted', file=sys.stderr)
        names[r] = n
    cnt = [0]
    def net(p):
        r = find(p)
        if r not in names:
            cnt[0] += 1
            names[r] = f'N{cnt[0]:03d}'
        return names[r]
    out = [f'* converted from {path}']
    for s in syms:
        n = [net(p) for p in s['pins']]
        a = s['attr']; nm = a['InstName']; v = a.get('Value', '')
        if s['type'] == 'opamp2':
            out.append(f'X{nm} {" ".join(n)} {v}')
        else:
            out.append(f'{nm} {" ".join(n)} {v}')
    out.append('* directives in schematic:')
    for t in texts:
        for l in t.split('\\n'):
            out.append('* ' + l)
    print('\n'.join(out))

if __name__ == '__main__':
    main(sys.argv[1])
