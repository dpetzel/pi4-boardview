"""Add stock-library footprints to a board through pcbnew (KiCad's own writer, so the file stays normalized).

Run with KiCad's Windows Python, ONE BOARD PER PROCESS (a second LoadBoard in the same process can hang):
  "/mnt/c/Program Files/KiCad/10.0/bin/python.exe" -I -u place.py <board.kicad_pcb> <placements.json>
(paths as Windows paths: wslpath -w). Close the board in KiCad first.

placements.json: [{"lib": "Package_SO", ["lib_dir": "MyDevice.pretty" (project library, relative to the board),] "fp": "Texas_PWP0020A", "ref": "PU1", "value": "TPS23754",
                   "x": 72.28, "y": 127.30, "rot": 90, "side": "F",
                   "path": "/<sheet uuid>/<symbol uuid>", "sheet": ["Sheet name", "file.kicad_sch"],
                   "nets": {"12": "VDD"}, "fields": {"Notes": "..."}, "dnp": false}, ...]
x/y are board mm (photo px / px_per_mm + ORIGIN from embed.py). path/sheet/nets/fields are optional. path links the
footprint to its schematic symbol: "/<symbol uuid>" on the root sheet, "/<sheet uuid>/<symbol uuid>" in a sub-sheet.
Net names must match what the schematic produces (use global labels for rails, or local nets get "/<sheet>/" prefixes).
"""
import json, os, sys
import pcbnew

FPL = '/usr/share/kicad/footprints'
board_path, spec = sys.argv[1], json.load(open(sys.argv[2]))
b = pcbnew.LoadBoard(board_path)
mm = pcbnew.FromMM
SILK_TEXT = None        # rpi4: keep the stock 1.0/0.15 silk text (project min_text_height 0.8)   # silkscreen text size, thickness (mm): what Ubiquiti prints; stock footprints use 1.0/0.15
# one plugin for the whole run: pcbnew.FootprintLoad() looks the plugin up per call and that lookup can come back
# as a bare SwigPyObject on the 2nd+ call ('no attribute FootprintLoad')
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
removed = []   # keep removed footprints referenced until saved: if Python frees them pcbnew's SWIG state breaks
for p in spec:
    for old in [f for f in b.GetFootprints() if f.GetReference() == p['ref'] and not p['ref'].endswith(('**', '?'))]:
        b.Remove(old); removed.append(old)                       # re-running updates instead of duplicating
        print('replaced', p['ref'], flush=True)
    lib_dir = p.get('lib_dir') or os.path.join(FPL, p['lib'] + '.pretty')   # lib_dir: project library, relative to the board
    if not os.path.isabs(lib_dir):
        lib_dir = os.path.join(os.path.dirname(os.path.abspath(board_path)), lib_dir)
    fp = IO.FootprintLoad(lib_dir, p['fp'])
    if fp is None:
        sys.exit('footprint not found: %s:%s' % (p['lib'], p['fp']))
    fp.SetReference(p['ref']); fp.SetValue(p.get('value', p['fp']))
    fp.SetFPID(pcbnew.LIB_ID(p['lib'], p['fp']))
    b.Add(fp)
    if p.get('side', 'F') == 'B':
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetPosition(pcbnew.VECTOR2I(mm(p['x']), mm(p['y'])))
    fp.SetOrientationDegrees(p.get('rot', 0))
    if p.get('dnp'):                                  # empty pads on the board
        fp.SetDNP(True)
    if p.get('path'):
        fp.SetPath(pcbnew.KIID_PATH(p['path']))
    if p.get('sheet'):
        fp.SetSheetname(p['sheet'][0]); fp.SetSheetfile(p['sheet'][1])
    for k, v in p.get('fields', {}).items():          # extra fields: hidden, on Fab (else they land visible on silk)
        fp.SetField(k, v)
        f = fp.GetField(k)
        if k not in ('Reference', 'Value'):
            f.SetVisible(False); f.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    if 'exclude_from_bom' in p:       # match the symbol's in_bom flag (schematic parity)
        fp.SetExcludedFromBOM(p['exclude_from_bom'])
    for t in (list(fp.GetFields()) + list(fp.GraphicalItems())) if SILK_TEXT else []:      # silk text at the board's printed size
        if t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and isinstance(t, (pcbnew.PCB_TEXT, pcbnew.PCB_FIELD)):
            t.SetTextSize(pcbnew.VECTOR2I(mm(SILK_TEXT[0]), mm(SILK_TEXT[0]))); t.SetTextThickness(mm(SILK_TEXT[1]))
    if p.get('ref_at'):           # [x, y, angle]: the reference where the board prints it (dense passives)
        r = fp.Reference()
        r.SetPosition(pcbnew.VECTOR2I(mm(p['ref_at'][0]), mm(p['ref_at'][1])))
        r.SetTextAngleDegrees(p['ref_at'][2] if len(p['ref_at']) > 2 else 0)
    if p.get('ref_fab'):          # dense passives: reference on Fab (visible there) instead of silk, keeps DRC clean
        fp.Reference().SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    for pad in fp.Pads():
        n = p.get('nets', {}).get(pad.GetNumber())
        if n:
            ni = b.FindNet(n)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni)
            pad.SetNet(ni)
    print('placed', p['ref'], flush=True)
pcbnew.SaveBoard(board_path, b)
print('saved', board_path, flush=True)
