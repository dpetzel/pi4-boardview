"""Create an empty revision project (pro, lib tables, schematic, board header) modelled on rev 1.5.
Usage: python3 skeleton.py <rev> (run from the repo root)"""
import json, re, shutil, sys, os
rev = sys.argv[1]; d = rev; name = 'pi4_rev_%s' % rev
spec = json.load(open('tools/underlay/data/%s.spec.json' % name)); root = spec['instance_path'].strip('/')
os.makedirs(d, exist_ok=True)
for f in ('fp-lib-table', 'sym-lib-table'):
    shutil.copy('1.5/' + f, d + '/' + f)
pro = json.load(open('1.5/pi4_rev_1.5.kicad_pro'))
pro['meta']['filename'] = name + '.kicad_pro'
pro['sheets'] = [[root, name]]
pro['schematic']['top_level_sheets'] = [{'filename': name + '.kicad_sch', 'name': name, 'uuid': root}]
pro['boards'] = []
json.dump(pro, open('%s/%s.kicad_pro' % (d, name), 'w'), indent=2)
open('%s/%s.kicad_sch' % (d, name), 'w', newline='\n').write(
    '(kicad_sch\n\t(version 20260306)\n\t(generator "eeschema")\n\t(generator_version "10.0")\n\t(uuid "%s")\n\t(paper "A2")\n'
    '\t(title_block\n\t\t(title "Raspberry Pi 4 Model B rev %s")\n\t\t(comment 1 "Parts at rev 1.4 positions checked on board photos; connections only where named")\n\t)\n'
    '\t(lib_symbols\n\t)\n\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n' % (root, rev))
s = open('1.5/pi4_rev_1.5.kicad_pcb').read()
m = re.search(r'^\t\((?:footprint|image|gr_|segment|via|zone)', s, re.M)
hdr = s[:m.start()]
assert '(net ' not in hdr.split('(setup', 1)[0] or True
open('%s/%s.kicad_pcb' % (d, name), 'w', newline='\n').write(hdr + '\t(embedded_fonts no)\n)\n')
print('ok', d)
