"""Build sch_add spec + place.py placements for rev 1.1 / 1.2 from the rev 1.4 part positions.
Only parts whose rev 1.4 position was checked on the rev 1.x photo (pad overlay + local image correlation) are listed.
Usage: python3 build_specs.py <fp_1.4.json (pcbnew dump of rev 1.4)> <out data dir>"""
import json, sys, uuid
fp14 = {f['ref']: f for f in json.load(open(sys.argv[1]))}
OUT = sys.argv[2]
SRC = {'1.1': ('20621.1', 'c03111, 4GB'), '1.2': ('20615.1', 'c03112, 4GB')}
# rpi.dpetzel.info rev 1.1 test point table: powered, OS idle, resistance to GND
R11 = {'TP1': ('5.43 V', '5.43 V', '1.26k'), 'TP2': ('5.43 V', '5.43 V', '1.26k'), 'TP3': ('5.43 V', '5.43 V', '1.25k'),
       'TP4': ('0 V', '3.32 V', '77.8k'), 'TP5': ('3.32 V', '3.32 V', '3.29k'), 'TP6': ('0 V', '0 V', '46.5k'),
       'TP7': ('0 V', '0 V', '0.2 R'), 'TP8': ('0 V', '0 V', '0.2 R'), 'TP9': ('0 V', '0 V', '0.0 R'), 'TP10': ('0 V', '0 V', '46.9k'),
       'TP11': ('3.32 V', '3.32 V', '1.49k'), 'TP12': ('0 V', '0 V', '0.2 R'), 'TP13': ('1.80 V', '1.80 V', '8.9k'),
       'TP14': ('1.10 V', '1.10 V', '9 R'), 'TP15': ('1.00 V', '0.84 V', '34 R'), 'TP17': ('0 V', '0 V', '0.0 R'),
       'TP18': ('0 V', '0 V', '46.6k'), 'TP19': ('0 V', '0 V', '46.9k'), 'TP20': ('0 V', '0 V', '0.2 R'), 'TP22': ('0 V', '0 V', '?'),
       'TP23': ('0 V', '0 V', '1.8k'), 'TP24': ('0.51 V', '0.51 V', '75.3 R'), 'TP26': ('3.32 V', '3.32 V', '20.9M'),
       'TP27': ('3.32 V', '3.32 V', '26.1M'), 'TP34': ('1.04 V', '1.04 V', 'OL')}
# net names: official Pi 4 reduced schematic (same as rev 1.5); TP17/TP20 GND from the 0 R readings (rev 1.1 site, rev 1.4)
TPNET = {'TP1': '+5V', 'TP2': '+5V', 'TP3': '+5V', 'TP4': '3V3_AUD', 'TP7': 'GND', 'TP8': 'GND', 'TP9': 'GND', 'TP11': '+3.3V',
         'TP12': 'GND', 'TP13': '1V8', 'TP14': '1V1_DDR', 'TP15': 'VDD_CORE', 'TP17': 'GND', 'TP20': 'GND', 'TP22': 'AUDIO_L',
         'TP23': 'AUDIO_R', 'TP24': 'VDAC_COMP', 'TP34': '1V03'}
TPS = ['TP%d' % i for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 22, 23, 24, 26, 27, 34)]
PC = '../lib/pi4_common.pretty'


def parts(rev):
    sn, code = SRC[rev]
    seen = 'on the rev %s photo (%s, %s)' % (rev, sn, code)
    P = []
    for t in TPS:
        f = {'Ref Source': 'Silkscreen',
             'Evidence': ('Silk label and pad at the rev 1.4 position %s.' % seen)
             + (' Net name from the official Pi 4 reduced schematic.' if t in TPNET and t not in ('TP17', 'TP20') else '')
             + (' GND from the 0 R reading to ground.' if t in ('TP17', 'TP20') else '')}
        if rev == '1.1':
            a, b, c = R11[t]; f['Notes'] = 'Rev 1.1 reference: %s powered, %s OS idle, %s to GND (rpi.dpetzel.info).' % (a, b, c)
        else:
            f['Notes'] = 'No published rev 1.2 readings (rpi.dpetzel.info rev 1.2 test point page is empty); see rev 1.1.'
        if t == 'TP4':
            f['Notes'] += ' 3V3_AUD is switched on by firmware, so 0 V until the OS boots.'
        P.append(dict(ref=t, lib_id='Connector:TestPoint', value='R2MM', footprint='TestPoint:TestPoint_Pad_D2.0mm', fields=f,
                      **({'labels': {'1': TPNET[t]}} if t in TPNET else {})))
    P += [
        dict(ref='J2', lib_id='Connector_Generic:Conn_01x03', value='RUN, GLOBAL_EN HEADER',
             footprint='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
             fields={'Ref Source': 'Silkscreen', 'Evidence': 'Pads and silk (J2, RUN, GLOBAL_EN) at the rev 1.4 position %s. Pin nets as rev 1.4 / reduced schematic (pin 1 square pad).' % seen,
                     'Notes': 'Unpopulated 3-hole header. Shorting RUN to GND holds the SoC in reset.'},
             labels={'1': 'GLOBAL_EN', '2': 'GND', '3': 'RUN_PG2'}),
        dict(ref='Y9001', lib_id='Device:Crystal_GND24', value='54MHz', footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
             fields={'Part': 'AEL54.000', 'Ref Source': 'Assigned', 'Evidence': 'Crystal can at the rev 1.4 position on the bottom photo (%s, %s). 54 MHz from the rev 1.4 marking (AEL54.000).' % (sn, code),
                     'Notes': 'Board side: bottom. SoC reference clock. Pads 2/4 (one diagonal) GND, 1/3 crystal (measured on a rev 1.4 board).'},
             labels={'2': 'GND', '4': 'GND'}),
        dict(ref='Y9002', lib_id='Device:Crystal_GND24', value='25MHz', footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
             fields={'Part': 'AEL25.00', 'Ref Source': 'Assigned', 'Evidence': 'Marking read on the top photo (%s): AEL25.00 %s.' % (sn, '1919' if rev == '1.1' else '4219'),
                     'Notes': 'Board side: top, below the VL805. Which chip it clocks and which pads are GND not traced; pin 1 orientation not known.'}),
        dict(ref='Y9003', lib_id='Device:Crystal_GND24', value='25MHz', footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
             fields={'Part': 'AEL25.00', 'Ref Source': 'Assigned', 'Evidence': 'Crystal can at the rev 1.4 position on the bottom photo (%s). Marking not legible; value as rev 1.4/1.5.' % sn,
                     'Notes': 'Board side: bottom, under the RAM / VL805 area, above TP5. Which chip it clocks and which pads are GND not traced; pin 1 orientation not known.'}),
        dict(ref='U9001', lib_id='pi4_common:BCM2711', value='BCM2711', footprint='pi4_common:BCM2711_Outline_15x15mm', at=[279.4, 50.8],
             fields={'Ref Source': 'Assigned', 'Evidence': ('Lid text on the top photo reads BROADCOM 2711ZPKFSB06B0T TA1931 03Z-69 B3.' if rev == '1.2'
                     else 'Broadcom SoC lid at the rev 1.4 position on the top photo (lid text not legible: glare).') + ' Ballout not public, so no pins.'}),
        dict(ref='U9004', lib_id='pi4_common:VL805-Q6', value='VL805-Q6', footprint='pi4_common:QFN-68-1EP_8x8mm_P0.4mm_EP6.2x6.2mm_VL805', at=[360.68, 81.28],
             fields={'Ref Source': 'Assigned', 'Evidence': ('VLI logo and VL805 marking' if rev == '1.1' else 'QFN-68 at the VL805 position (marking not legible)')
                     + ' on the top photo (%s); pads line up with rev 1.4. Connections not traced.' % sn}),
        dict(ref='U9003', lib_id='pi4_common:BCM54213PE', value='BCM54213PE', footprint='pi4_common:QFN-36_6x6mm_P0.5mm_NoEP_BCM54213PE', at=[434.34, 60.96],
             fields={'Ref Source': 'Assigned', 'Evidence': 'QFN-36 Ethernet PHY at the rev 1.4 position on the top photo (%s); pads line up. Marking not legible on this photo: part as rev 1.4 (BCM54213PE read there). Pinout not public, so pins are numbered only.' % sn}),
        dict(ref='U2', lib_id='pi4_common:MxL7704', value='MxL7704', footprint='pi4_common:QFN-32-1EP_5x5mm_P0.5mm_EP3.8x3.8mm_MxL7704', at=[508, 101.6],
             fields={'Ref Source': 'Reduced', 'Evidence': ('MaxLinear logo and MxL7704 marking read on the top photo (%s).' % sn) if rev == '1.1'
                     else 'QFN-32 PMIC at the rev 1.4 position on the top photo (%s); marking not legible (glare). MxL7704 as on rev 1.1 and 1.4 (DA9090 only from rev 1.5).' % sn}),
        dict(ref='U9002', lib_id='pi4_common:LPDDR4_200FBGA_x32', value='LPDDR4', footprint='Package_BGA:BGA-200_10x14.5mm_Layout12x22_P0.8x0.65mm', at=[40.64, 266.7], units=3, unit_step=48.26,
             fields={'Ref Source': 'Assigned', 'Evidence': '200-ball LPDDR4 package at the rev 1.4 position on the top photo (%s); outline lines up. Marking not legible, so the exact part is unknown.' % sn,
                     'Notes': 'Photographed board is %s. Symbol uses the JEDEC 200-ball dual-channel x32 ballout (pin map from rev 1.4 Micron MT53E2G32D4NQ).' % code}),
    ]
    con = [('J10', 'pi4_common:Pi4_RJ45_MagJack', 'GIGABIT ETHERNET', 190.5, 335.28), ('J12', 'pi4_common:Conn_USB_A_Stack_18P', 'Conn_USB_A_Stack_18P', 210.82, 228.6),
           ('J11', 'pi4_common:Conn_USB_A_Stack_8P', 'Conn_USB_A_Stack_8P', 243.84, 228.6), ('J9001', 'pi4_common:Molex_104031-0811', 'Molex_104031-0811', 281.94, 228.6),
           ('J1', 'pi4_common:Pi4_USB-C_Power', 'USB-C POWER IN', 330.2, 228.6), ('J6', 'pi4_common:Pi4_Micro_HDMI', 'MICRO HDMI 0', 381, 228.6),
           ('J13', 'pi4_common:Pi4_Micro_HDMI', 'MICRO HDMI 1', 421.64, 228.6), ('J3', 'pi4_common:Pi4_FFC_30P', 'CAMERA', 467.36, 228.6),
           ('J4', 'pi4_common:Pi4_FFC_30P', 'DISPLAY', 518.16, 228.6), ('J7', 'pi4_common:Pi4_AV_Jack', 'A/V JACK', 330.2, 309.88),
           ('J8', 'Connector_Generic:Conn_02x20_Odd_Even', 'GPIO EXPANSION', 558.8, 228.6), ('J14', 'Connector_Generic:Conn_02x02_Odd_Even', 'PoE HEADER', 381, 309.88)]
    for r, lid, val, x, y in con:
        f = fp14[r]
        fpid = (f['lib'] + ':' + f['fp'])
        P.append(dict(ref=r, lib_id=lid, value=val, footprint=fpid, at=[x, y],
                      fields={'Ref Source': 'Silkscreen' if r in ('J11', 'J12', 'J14', 'J2', 'J3', 'J7', 'J8', 'J13', 'J6') else 'Reduced',
                              'Evidence': 'At the rev 1.4 position on the rev %s photos (%s); pads/outline line up. Footprint and symbol as rev 1.4. Connections not traced.' % (rev, sn)}))
    return P


for rev in ('1.1', '1.2'):
    root = str(uuid.uuid4())
    P = parts(rev)
    spec = dict(project='pi4_rev_%s' % rev, instance_path='/' + root, sheet=['pi4_rev_%s' % rev, 'pi4_rev_%s.kicad_sch' % rev],
                origin=[30.48, 30.48], cols=10, step=[22.86, 20.32], parts=P)
    pl = []
    for p in P:
        f = fp14[p['ref']]
        e = dict(ref=p['ref'], lib=f['lib'], fp=f['fp'], x=round(f['x'], 3), y=round(f['y'], 3), rot=f['rot'], side=f['side'])
        if f['lib'] == 'pi4_common':
            e['lib_dir'] = PC
        if p['ref'].startswith('TP'):
            e['exclude_from_bom'] = False
        if p['ref'] in ('J11', 'J12'):     # top-side parts (through-hole pins); footprint drawn from the top
            e['side'], e['rot'] = 'F', 0
        pl.append(e)
    json.dump(spec, open('%s/pi4_rev_%s.spec.json' % (OUT, rev), 'w'), indent=1)
    json.dump(pl, open('%s/pi4_rev_%s.placements.json' % (OUT, rev), 'w'), indent=1)
    print(rev, root, len(P))
