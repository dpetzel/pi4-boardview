"""Move the USB stacks J11/J12 from B.Cu to F.Cu (they are top-side parts with through-hole pins), keeping every pad
on its hole: replace each with the mirrored library footprint on the top side at the same position, copying
reference, value, fields, symbol link and pad nets. Checks that every pad lands where it was.
Usage: python3 -I usb_to_top.py <board.kicad_pcb>"""
import sys, pcbnew
board_path = sys.argv[1]
b = pcbnew.LoadBoard(board_path)
io = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
import os
LIB = os.path.join(os.path.dirname(os.path.abspath(board_path)), '..', 'lib', 'pi4_common.pretty')
keep = []
for ref in ('J11', 'J12'):
    old = b.FindFootprintByReference(ref)
    if old is None or not old.IsFlipped():
        print(ref, 'not on bottom, skipped'); continue
    pads = {}
    for p in old.Pads():
        pads.setdefault(p.GetNumber(), []).append((p.GetPosition(), p.GetNetname()))
    new = io.FootprintLoad(LIB, str(old.GetFPID().GetLibItemName()))
    new.SetFPID(old.GetFPID())
    new.SetPosition(old.GetPosition()); new.SetOrientationDegrees(0)
    new.SetReference(old.GetReference()); new.SetValue(old.GetValue())
    for f in old.GetFields():
        if f.GetName() in ('Reference', 'Value', 'Footprint'):
            continue
        new.SetField(f.GetName(), f.GetText())
        nf = new.GetField(f.GetName()); nf.SetVisible(False); nf.SetLayer(pcbnew.F_Fab)
    new.SetExcludedFromBOM(old.IsExcludedFromBOM())
    new.SetPath(old.GetPath()); new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
    new.SetAttributes(old.GetAttributes()); new.SetDNP(old.IsDNP())
    # pad matching: each library pad number must land on one of the old pads with that number; try the 4 orientations
    def score():
        w = 0
        for p in new.Pads():
            w = max(w, min((p.GetPosition() - c[0]).EuclideanNorm() for c in pads[p.GetNumber()]))
        return w
    best = min((new.SetOrientationDegrees(a) or score(), a) for a in (0, 90, 180, 270))
    new.SetOrientationDegrees(best[1]); worst = best[0]
    print(ref, 'old orientation %g, new %g' % (old.GetOrientationDegrees(), best[1]))
    for p in new.Pads():
        d, (pos, net) = min(((p.GetPosition() - c[0]).EuclideanNorm(), c) for c in pads[p.GetNumber()])
        if net:
            p.SetNet(b.FindNet(net))
    print(ref, 'worst pad shift %.4f mm' % pcbnew.ToMM(worst))
    assert pcbnew.ToMM(worst) < 0.001, 'pads moved'
    b.Remove(old); keep.append(old); b.Add(new)
pcbnew.SaveBoard(board_path, b)
print('saved', board_path)
