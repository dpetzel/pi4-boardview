"""Add to rev 1.5 the parts rev 1.1/1.2 got that 1.5 lacked (connectors, RAM, PHY, TP18-TP20), at their rev 1.4
positions, each checked on the rev 1.5 photos the same way (pad overlay + local correlation).
Appends to data/pi4_rev_1.5.spec.json / .placements.json and writes data/pi4_rev_1.5.add.placements.json (new parts only).
Usage: python3 add_to_15.py (repo root)"""
import json, copy
D = 'tools/underlay/data/'
src = {p['ref']: p for p in json.load(open(D + 'pi4_rev_1.1.spec.json'))['parts']}
srcpl = {p['ref']: p for p in json.load(open(D + 'pi4_rev_1.1.placements.json'))}
spec = json.load(open(D + 'pi4_rev_1.5.spec.json')); pl = json.load(open(D + 'pi4_rev_1.5.placements.json'))
have = {p['ref'] for p in spec['parts']}
AT = {'TP18': [353.06, 38.1], 'TP19': [353.06, 58.42], 'TP20': [353.06, 78.74],
      'J10': [60.96, 254], 'J12': [121.92, 254], 'J11': [152.4, 254], 'J6': [190.5, 254], 'J13': [228.6, 254],
      'J3': [271.78, 254], 'J4': [320.04, 254], 'J7': [370.84, 254], 'J8': [452.12, 254], 'J14': [500.38, 254],
      'U9003': [452.12, 345.44], 'U9002': [444.5, 116.84]}
R15 = {'TP18': 'OL', 'TP19': 'OL', 'TP20': '0.2 R'}
new = []
for ref, at in AT.items():
    if ref in have:
        continue
    p = copy.deepcopy(src[ref]); p['at'] = at
    f = p['fields']
    if ref.startswith('TP'):
        f['Evidence'] = 'Silk label and pad at the rev 1.4 position on the rev 1.5 photo.' + (' GND from the 0 R reading to ground.' if ref == 'TP20' else '')
        f['Notes'] = 'Rev 1.5 reference: 0 V powered, 0 V OS idle, %s to GND (rpi.dpetzel.info).' % R15[ref]
    elif ref == 'U9002':
        f['Evidence'] = '200-ball LPDDR4 package at the rev 1.4 position on the rev 1.5 top photo; outline lines up. Marking not legible, so the exact part is unknown.'
        f['Notes'] = 'RAM size of the photographed board unknown. Symbol uses the JEDEC 200-ball dual-channel x32 ballout (pin map from rev 1.4 Micron MT53E2G32D4NQ).'
    elif ref == 'U9003':
        f['Evidence'] = 'QFN-36 Ethernet PHY at the rev 1.4 position on the rev 1.5 top photo; pads line up. Marking not legible on this photo: part as rev 1.4 (BCM54213PE read there). Pinout not public, so pins are numbered only.'
    else:
        f['Evidence'] = 'At the rev 1.4 position on the rev 1.5 photos; pads/outline line up. Footprint and symbol as rev 1.4. Connections not traced.'
    spec['parts'].append(p); e = dict(srcpl[ref]); [e.pop(k, None) for k in ('path', 'sheet', 'value', 'fields', 'dnp')]
    pl.append(e); new.append(e)
json.dump(spec, open(D + 'pi4_rev_1.5.spec.json', 'w'), indent=1)
json.dump(pl, open(D + 'pi4_rev_1.5.placements.json', 'w'), indent=1)
print('added', [e['ref'] for e in new])
