"""Schematic-first part entry: add symbols to a schematic sheet and link them to the board placements.

The project is driven from the schematic: every part gets a symbol (with its Footprint field) BEFORE its footprint is
put on the board, and the footprint carries the symbol's path, like KiCad's "Update PCB from Schematic" does.
kicad-cli can't run that update, so the scripted flow is:
  1. sch_add.py   -> symbols on the sheet + "path"/"sheet" written into the board's placements.json
  2. place.py     -> footprints at the photo positions, linked to those symbols (re-running replaces by reference)
Check with `kicad-cli pcb drc --schematic-parity` (no missing/extra footprints expected).

Usage: python3 sch_add.py <sheet.kicad_sch> <spec.json> [placements.json]
       (an empty "parts" list just re-syncs placements.json from the sheet after editing symbols in KiCad)
spec.json: {"project": "11-02946-05", "instance_path": "/<root uuid>[/<sheet uuid>]", "sheet": ["Sheet name", "file"],
            "origin": [x, y], "cols": 6, "step": [20.32, 17.78],
            "parts": [{"ref": "C3", "lib_id": "Device:C", "value": "C", "footprint": "Capacitor_SMD:C_1206_3216Metric",
                       "fields": {"Notes": "..."}, "dnp": false, "at": [x, y], "labels": {"1": "+54V"}}, ...]}
labels: a 5.08 mm wire stub from each pin with a global label at its end (nets as traced; global so the PCB net
names match). Never put a label directly on a pin end: KiCad then grabs the label and the pin can't be wired.
instance_path: "/<root uuid>" for the root sheet, "/<root uuid>/<sheet uuid>" for a sub-sheet. Symbols already on the
sheet (same reference) are skipped. Library symbols come from KiCad's stock libraries or the project's sym-lib-table;
symbols that `extends` another are not supported (pick the base symbol and set Value). Multi-unit symbols: "units": N
places all N units side by side ("unit_step" mm apart); the footprint links to unit 1.
Unwired symbols are fine for a stub: nets are drawn as they are traced.
"""
import json, os, re, sys, uuid

STOCK = '/usr/share/kicad/symbols'
u = lambda: str(uuid.uuid4())
FONT = '(effects (font (size 1.27 1.27)))'
HIDE = '(hide yes) (effects (font (size 1.27 1.27)))'


def lib_file(lib, sheet_dir):
    if os.environ.get('SYMLIB_' + lib):          # override: an upgraded copy of a hand-written library
        return os.environ['SYMLIB_' + lib]
    t = os.path.join(sheet_dir, 'sym-lib-table')
    if os.path.exists(t):
        m = re.search(r'\(name "%s"\)\s*\(type "[^"]*"\)\s*\(uri "([^"]+)"\)' % re.escape(lib), open(t).read())
        if m:
            return m.group(1).replace('${KIPRJMOD}', sheet_dir)
    return os.path.join(STOCK, lib + '.kicad_sym')


def symbol_def(lib_id, sheet_dir):
    lib, name = lib_id.split(':', 1)
    s = open(lib_file(lib, sheet_dir), encoding='utf-8').read()
    m = re.search(r'\n\t\(symbol "%s"\n' % re.escape(name), s)
    if not m:
        sys.exit('symbol not found: ' + lib_id)
    i = m.start() + 1
    j = s.find('\n\t(symbol "', i + 5)
    j = s.rfind('\n\t)', i, j if j > 0 else len(s)) + 3
    blk = s[i:j]
    if '(extends ' in blk:
        sys.exit('%s extends another symbol: use the base symbol' % lib_id)
    pins, unit_pins = {}, {}
    # unit sub-symbols "<name>_<unit>_<style>"; unit 0 = common to all units
    for um in re.finditer(r'\(symbol "%s_(\d+)_\d+"' % re.escape(name), blk):
        nxt = re.search(r'\(symbol "%s_\d+_\d+"' % re.escape(name), blk[um.end():])
        sub = blk[um.end(): um.end() + nxt.start() if nxt else len(blk)]
        for x, y, a, n in re.findall(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"', sub, re.S):
            pins[n] = (float(x), float(y), int(a))                      # number -> pin end (symbol coords, y up)
            unit_pins.setdefault(int(um.group(1)), []).append(n)
    return blk.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1), pins, unit_pins


def main(sch, spec_path, placements=None):
    spec = json.load(open(spec_path))
    sheet_dir = os.path.dirname(os.path.abspath(sch))
    s = open(sch, encoding='utf-8').read()
    have = set(re.findall(r'\(property "Reference" "([^"]+)"', s.split('(lib_symbols', 1)[1].split('\n\t)\n', 1)[1]))
    ox, oy = spec.get('origin', [30.48, 50.8]); cols = spec.get('cols', 6); sx, sy = spec.get('step', [20.32, 17.78])
    body, libs, links, n = '', {}, {}, 0
    for p in spec['parts']:
        if p['ref'] in have:
            print('skip (already on sheet):', p['ref']); continue
        blk, pins, unit_pins = symbol_def(p['lib_id'], sheet_dir)
        if p['lib_id'] not in libs and '(symbol "%s"' % p['lib_id'] not in s:
            libs[p['lib_id']] = blk
        x, y = p.get('at') or (ox + (n % cols) * sx, oy + (n // cols) * sy); n += 1
        sid = u()
        nu = p.get('units', 1)        # multi-unit symbols: place every unit side by side, unit 1 at "at"
        for k in range(1, nu + 1):
            ux = x + (k - 1) * p.get('unit_step', 15.24)
            props = [('Reference', p['ref'], (ux + 2.54, y - 2.54), False), ('Value', p.get('value', ''), (ux + 2.54, y + 2.54), False),
                     ('Footprint', p.get('footprint', ''), (ux, y), True), ('Datasheet', p.get('datasheet', ''), (ux, y), True)]
            props += [(kk, v, (ux, y), True) for kk, v in p.get('fields', {}).items()]
            upins = pins if nu == 1 else unit_pins.get(0, []) + unit_pins.get(k, [])
            body += ('\t(symbol (lib_id "%s") (at %g %g 0) (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s) (uuid "%s")\n'
                     % (p['lib_id'], ux, y, k, 'yes' if re.search(r'\(in_bom yes\)', blk) else 'no', 'yes' if p.get('dnp') else 'no',
                        sid if k == 1 else u())
                     + ''.join('\t\t(property "%s" "%s" (at %g %g 0) %s)\n' % (kk, v.replace('"', "'"), a, b, HIDE if h else FONT)
                               for kk, v, (a, b), h in props)
                     + ''.join('\t\t(pin "%s" (uuid "%s"))\n' % (pn, u()) for pn in dict.fromkeys(upins))
                     + '\t\t(instances (project "%s" (path "%s" (reference "%s") (unit %d))))\n\t)\n'
                     % (spec['project'], spec['instance_path'], p['ref'], k))
        sub = spec['instance_path'].split('/')[2:]                     # board path drops the root sheet uuid
        for pn, net in p.get('labels', {}).items():                   # short wire stub + global label, never ON the pin:
            px, py, a = pins[pn]                                       # a label on a pin end blocks wiring to that pin
            ex, ey = x + px, y - py                                    # pin end in sheet coords (unrotated symbol)
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]   # direction away from the body
            lx, ly = ex + dx * 5.08, ey + dy * 5.08
            body += '\t(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s"))\n' % (ex, ey, lx, ly, u())
            ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
            body += ('\t(global_label "%s" (shape passive) (at %g %g %d) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))\n'
                     % (net, lx, ly, ang, 'right' if ang in (180, 270) else 'left', u()))
        links[p['ref']] = '/' + '/'.join(sub + [sid])
    if libs:
        lb = ''.join('\n'.join('\t' + l for l in b.split('\n')) + '\n' for b in libs.values())
        s = re.sub(r'\t\(lib_symbols\n', lambda m: m.group(0) + lb, s, count=1)
    # insert before the sheet's own top-level (sheet_instances / (embedded_fonts: whole lines only, because library
    # symbols contain their own, deeper-indented (embedded_fonts
    m = re.search(r'^\t\((?:sheet_instances|embedded_fonts)\b', s, re.M)
    at = m.start() if m else s.rstrip().rfind(')')               # else just before the closing bracket
    s = s[:at] + body + s[at:]
    open(sch, 'w', encoding='utf-8', newline='\n').write(s)
    print('added %d symbols to %s' % (len(links), os.path.basename(sch)))
    if placements:
        sync(s, spec, placements)


STD = ('Reference', 'Footprint')


def sync(s, spec, placements):
    """The schematic is the source: copy each symbol's path, value, fields and DNP flag on this sheet into the
    matching placements (by reference), so place.py builds footprints that match their symbols."""
    sub = spec['instance_path'].split('/')[2:]
    syms = {}
    # placed symbols, in both this script's one-line header and KiCad's own multi-line format
    for m in re.finditer(r'^\t\(symbol\b(?:(?!^\t\)).)*?^\t\)\n', s, re.S | re.M):
        b = m.group(0)
        sid, dnp = re.search(r'\(uuid "([^"]+)"\)', b), re.search(r'\(dnp (yes|no)\)', b)
        props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', b))
        unit = re.search(r'\(unit (\d+)\)', b)
        if unit and unit.group(1) != '1':     # multi-unit: the footprint links to unit 1's uuid
            continue
        if '(lib_id' in b and sid and props.get('Reference'):
            syms[props['Reference']] = (sid.group(1), bool(dnp) and dnp.group(1) == 'yes', props)
    d = json.load(open(placements)); n = 0
    for e in d:
        if e['ref'] not in syms:
            continue
        sid, dnp, props = syms[e['ref']]
        e['path'] = '/' + '/'.join(sub + [sid])
        if spec.get('sheet'):
            e['sheet'] = spec['sheet']
        e['value'] = props.get('Value', e.get('value'))
        e['fields'] = {k: v for k, v in props.items() if k not in STD + ('Value',) and v}
        e['dnp'] = dnp
        if e['fields'].get('Footprint'):
            del e['fields']['Footprint']
        n += 1
    json.dump(d, open(placements, 'w'), indent=1)
    missing = sorted(set(syms) - {e['ref'] for e in d})
    print('synced %d placements from the sheet%s' % (n, ('; symbols not on the board yet: ' + ', '.join(missing)) if missing else ''))


if __name__ == '__main__':
    main(*sys.argv[1:4])
