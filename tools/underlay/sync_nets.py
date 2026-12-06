"""Give every footprint pad the net the schematic gives it (the net half of KiCad's "Update PCB from Schematic").

Run with KiCad's Windows Python, one board per process:
  kicad-cli.exe sch export netlist --output <board>.net <board>.kicad_sch
  "/mnt/c/Program Files/KiCad/10.0/bin/python.exe" -I -u sync_nets.py <board.kicad_pcb> <board>.net
Pads whose component/pin is in the netlist get that net (including KiCad's own "unconnected-(...)" names, exactly as
the GUI update does); pads of footprints not in the schematic are left alone and listed.
"""
import re, sys
import pcbnew

board_path, net_path = sys.argv[1], sys.argv[2]
text = open(net_path, encoding='utf-8').read()
pin_net = {}
for m in re.finditer(r'\(net\s+\(code "\d+"\)\s+\(name "((?:[^"\\]|\\.)*)"\)(.*?)\n\t\t\)', text, re.S):
    name = m.group(1).replace('\\"', '"')
    for ref, pin in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', m.group(2)):
        pin_net[(ref, pin)] = name
refs = set(re.findall(r'\(comp\s+\(ref "([^"]+)"\)', text))

b = pcbnew.LoadBoard(board_path)
changed, orphans = 0, []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref not in refs:
        orphans.append(ref); continue
    for pad in fp.Pads():
        n = pin_net.get((ref, pad.GetNumber()))
        if n is None or pad.GetNetname() == n:
            continue
        ni = b.FindNet(n)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni)
        pad.SetNet(ni); changed += 1
pcbnew.SaveBoard(board_path, b)
print('set %d pad nets from %s%s' % (changed, net_path.split('\\')[-1],
      ('; footprints with no symbol: ' + ', '.join(sorted(orphans))) if orphans else ''), flush=True)
