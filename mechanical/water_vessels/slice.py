"""Slice the water vessels for a Bambu Lab P2S (0.4 mm nozzle, textured PEI plate), once per filament.

    python slice.py <Bambu Studio folder> [PLA] [ASA] [PETG] [formers_x2] [end_plates_x2]
                       [winding_jig_caps_x2] [tie_rods_x2_nuts_x4]

<Bambu Studio folder> holds bambu-studio.exe and resources/ (the installed program or the portable
zip from github.com/bambulab/BambuStudio/releases). With no filament named, all three are sliced;
with no plate named, every plate is.
Reads ./stl, writes ./print/<plate>_<filament>.gcode.3mf. No filament colour is set: the AMS slot is
chosen on the printer.

Bambu Studio's command line does not follow a system profile's "inherits" chain, so this script
merges each profile with its parents first, applies the overrides below, slices each plate, and sets
the P2S model id (N7) in the result, which the command line leaves empty.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
BS_DIR = os.path.abspath(sys.argv[1])
STL = os.path.join(HERE, 'stl')
OUT = os.path.join(HERE, 'print')
PROFILES = os.path.join(BS_DIR, 'resources', 'profiles', 'BBL')

MACHINE = 'Bambu Lab P2S 0.4 nozzle'
PROCESS = '0.20mm Standard @BBL P2S'
FILAMENTS = {                      # brand-neutral PLA and ASA: any spool of that type can be mapped
    'PLA': ('Generic PLA @BBL P2S', {}),
    'ASA': ('Generic ASA @BBL P2S', {'brim_type': 'outer_only', 'brim_width': '5'}),  # ASA warps
    'PETG': ('Bambu PETG HF @BBL P2S 0.4 nozzle', {}),
}
CHOSEN = [a.upper() for a in sys.argv[2:] if a.upper() in FILAMENTS] or list(FILAMENTS)
MODEL_ID = 'N7'          # resources/profiles/BBL/machine/Bambu Lab P2S.json
BED = 'Textured PEI Plate'

PLATES = [
    # output name, part (or a list of (part, copies)), copies, process overrides
    ('formers_x2', 'former.stl', 2, {
        'wall_loops': '4',                 # the 3 mm tube wall and the flanges print solid
        'wall_generator': 'arachne',       # fills the 3 mm wall exactly, no gap fill
        'sparse_infill_density': '25%',
        'brim_type': 'outer_only',         # the tube stands on a 2.2 mm ring, 142 mm tall
        'brim_width': '5',
        'enable_support': '0',             # every overhang is 45 degrees or less
    }),
    ('end_plates_x2', 'end_plate.stl', 2, {
        'wall_loops': '3',
        'wall_generator': 'arachne',
        'sparse_infill_density': '25%',
        'enable_support': '0',
    }),
    ('winding_jig_caps_x2', 'winding_jig_cap.stl', 2, {   # the two caps that hold a former on the winder
        'layer_height': '0.28',            # draft: a jig, not a finished part
        'wall_loops': '2',
        'wall_generator': 'arachne',
        'sparse_infill_density': '10%',
        'top_shell_layers': '2',
        'bottom_shell_layers': '2',
        'enable_support': '0',             # outer face down, every wall vertical
        '_filament': {'filament_max_volumetric_speed': ['22']},  # PLA at 22 mm3/s: fast, rougher walls
    }),
    ('tie_rods_x2_nuts_x4', [('tie_rod.stl', 2), ('thumb_nut.stl', 4)], None, {  # clamp the end plates
        '_process': '0.08mm High Quality @BBL P2S',   # fine layers for the M6 threads
        'wall_loops': '4',                 # the lying rod is mostly walls along its length
        'sparse_infill_density': '100%',   # solid
        'sparse_infill_pattern': 'zig-zag',
        'infill_direction': '0',           # along the rods (they lie along x)
        'brim_type': 'outer_only',         # each rod stands on a 3.3 mm flat
        'brim_width': '3',
        'enable_support': '0',
    }),
]


PLATE_ARGS = [a for a in sys.argv[2:] if a.upper() not in FILAMENTS]
PLATES = [p for p in PLATES if p[0] in PLATE_ARGS] if PLATE_ARGS else PLATES
if PLATE_ARGS and len(PLATES) != len(PLATE_ARGS):
    sys.exit(f'unknown plate in {PLATE_ARGS}')


def index(kind):
    out = {}
    for p in glob.glob(os.path.join(PROFILES, kind, '**', '*.json'), recursive=True):
        try:
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and 'name' in d:
            out.setdefault(d['name'], p)
    return out


def flatten(idx, name):
    with open(idx[name], encoding='utf-8') as f:
        d = json.load(f)
    merged = flatten(idx, d['inherits']) if d.get('inherits') else {}
    for inc in d.get('include', []) or []:
        with open(idx[inc], encoding='utf-8') as f:
            t = json.load(f)
        merged.update({k: v for k, v in t.items() if k not in ('name', 'type', 'from', 'instantiation', 'setting_id')})
    merged.update({k: v for k, v in d.items() if k not in ('inherits', 'include')})
    return merged


def user_preset(idx, name, new_name=None, overrides=None, compatible=None):
    cfg = flatten(idx, name)
    cfg.update({'name': new_name or name, 'inherits': name, 'from': 'User'})
    if compatible is not None:
        cfg['compatible_printers'] = compatible
    for k, v in (overrides or {}).items():
        cfg[k] = [v] * len(cfg[k]) if isinstance(cfg.get(k), list) else v
    return cfg


def set_model_id(path):
    tmp = path + '.tmp'
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w') as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == 'Metadata/slice_info.config':
                data = data.replace(b'key="printer_model_id" value=""',
                                    f'key="printer_model_id" value="{MODEL_ID}"'.encode())
            zout.writestr(item, data)
    os.replace(tmp, path)


def main():
    exe = os.path.join(BS_DIR, 'bambu-studio.exe')
    os.makedirs(OUT, exist_ok=True)
    work = tempfile.mkdtemp(prefix='wv_slice_')
    machines, processes, filaments = index('machine'), index('process'), index('filament')
    machine_path = os.path.join(work, 'machine.json')
    with open(machine_path, 'w', encoding='utf-8') as f:
        json.dump(user_preset(machines, MACHINE), f, indent=4)
    summary = []
    for tag in CHOSEN:
        fil_name, fil_over = FILAMENTS[tag]
        fil_path = os.path.join(work, f'filament_{tag}.json')
        with open(fil_path, 'w', encoding='utf-8') as f:
            json.dump(user_preset(filaments, fil_name, compatible=[MACHINE]), f, indent=4)
        for plate_name, part, copies, over in PLATES:
            out_name = f'{plate_name}_{tag}'
            over = dict(over)
            fil_plate = over.pop('_filament', None)   # per-plate filament overrides (the fast jig caps)
            proc_name = over.pop('_process', PROCESS)  # per-plate base process (the fine tie rods)
            fil_use = fil_path
            if fil_plate:
                fil_use = os.path.join(work, f'filament_{out_name}.json')
                with open(fil_use, 'w', encoding='utf-8') as f:
                    json.dump(user_preset(filaments, fil_name, overrides=fil_plate, compatible=[MACHINE]), f, indent=4)
            proc = user_preset(processes, proc_name, f'{proc_name} - {out_name}', {**over, **fil_over},
                               compatible=[MACHINE])
            proc_path = os.path.join(work, f'process_{out_name}.json')
            with open(proc_path, 'w', encoding='utf-8') as f:
                json.dump(proc, f, indent=4)
            run_dir = os.path.join(work, out_name)
            os.makedirs(run_dir)
            cmd = [exe, '--datadir', os.path.join(work, 'datadir'),
                   '--load-settings', f'{machine_path};{proc_path}', '--load-filaments', fil_use,
                   '--curr-bed-type', BED, '--arrange', '1', '--orient', '0', '--slice', '0',
                   '--outputdir', run_dir, '--export-3mf', out_name + '.3mf']
            parts = part if isinstance(part, list) else [(part, copies)]
            cmd += [os.path.join(STL, f) for f, n in parts for _ in range(n)]
            subprocess.run(cmd, cwd=run_dir, timeout=1800)
            with open(os.path.join(run_dir, 'result.json'), encoding='utf-8') as f:
                res = json.load(f)
            if res.get('return_code') != 0:
                sys.exit(f'{out_name}: {res.get("error_string")}')
            plate = res['sliced_plates'][0]
            dst = os.path.join(OUT, out_name + '.gcode.3mf')
            shutil.copyfile(os.path.join(run_dir, out_name + '.3mf'), dst)
            set_model_id(dst)
            summary.append({'file': os.path.basename(dst),
                            'minutes': round(plate['total_predication'] / 60),
                            'grams': round(sum(f['total_used_g'] for f in plate['filaments']), 1),
                            'warning': plate.get('warning_message', ''),
                            'objects': [{k: round(v, 2) for k, v in o['bbox'].items()} for o in plate['objects']]})
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
