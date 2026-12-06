"""Warp a revision's top/bottom photos onto the shared rev 1.4 frame (perspective fit to the four mounting-hole rings)
and embed them in its board: Eco1.User = top, Eco2.User = bottom as seen through the top. 8-bit palette PNG, 10 px/mm,
254 dpi, transparent outside the board, same as the kicad-reveng-setup embed.py.
Usage: python3 embed_underlays.py <rev> <top photo> <bottom photo>   (hole rings from data/pi4_rev_<rev>.underlay.json)
Needs opencv, numpy, Pillow."""
import base64, io, json, os, re, sys, uuid
import cv2, numpy as np
from PIL import Image, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
O, SZ, PPM, EMB, DPI = (97.0, 72.5), (93.0, 61.0), 20, 10, 254       # rev 1.4 canvas: (97, 72.5) mm, 93 x 61 mm
HOLES = {'TL': (103.5, 78.5), 'TR': (161.5, 78.5), 'BL': (103.5, 127.5), 'BR': (161.5, 127.5)}
ORDER = {'top': ['TL', 'TR', 'BL', 'BR'], 'bottom': ['TR', 'TL', 'BR', 'BL']}   # photo order TL,TR,BL,BR; raw bottom is mirrored
OUTLINE = [(100, 75), (188.5, 75), (188.5, 132.5), (100, 132.5)]          # board + port overhang (mm)


def warp(photo, rings, side):
    src = np.array([r[:2] for r in rings], np.float32)
    dst = np.array([((HOLES[k][0] - O[0]) * PPM, (HOLES[k][1] - O[1]) * PPM) for k in ORDER[side]], np.float32)
    M = cv2.getPerspectiveTransform(src, dst)
    im = np.array(ImageOps.exif_transpose(Image.open(photo)).convert('RGB'))[:, :, ::-1].copy()
    return cv2.warpPerspective(im, M, (int(SZ[0] * PPM), int(SZ[1] * PPM)), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)), M


def block(bgr, layer):
    im = cv2.resize(bgr, None, fx=EMB / PPM, fy=EMB / PPM, interpolation=cv2.INTER_AREA)
    k = im.shape[1] / SZ[0]
    rgb = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    q = rgb.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    pal = q.getpalette()[:255 * 3] + [255, 255, 255]; q.putpalette(pal)
    mask = np.zeros(im.shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.round([((x - O[0]) * k, (y - O[1]) * k) for x, y in OUTLINE]).astype(np.int32)], 255)
    r = int(round(1.5 * k)); mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    a = np.asarray(q).copy(); a[mask == 0] = 255
    out = Image.fromarray(a, 'P'); out.putpalette(pal); buf = io.BytesIO()
    out.save(buf, 'PNG', optimize=True, transparency=255, dpi=(DPI, DPI))
    data = base64.b64encode(buf.getvalue()).decode(); lines = [data[i:i + 76] for i in range(0, len(data), 76)]
    scale = (1 / k) / (25.4 / DPI)
    return ('\t(image\n\t\t(at %.4f %.4f)\n\t\t(layer "%s")\n\t\t(scale %.6f)\n\t\t(data "%s"\n' % (O[0] + SZ[0] / 2, O[1] + SZ[1] / 2, layer, scale, lines[0])
            + ''.join('\t\t\t"%s"\n' % l for l in lines[1:]) + '\t\t)\n\t\t(uuid "%s")\n\t)\n' % uuid.uuid4())


def main(rev, top, bottom):
    meta = json.load(open(os.path.join(HERE, '..', 'data', 'pi4_rev_%s.underlay.json' % rev)))
    pcb = os.path.join(ROOT, rev, 'pi4_rev_%s.kicad_pcb' % rev); s = open(pcb).read()
    for side, layer, photo in (('top', 'Eco1.User', top), ('bottom', 'Eco2.User', bottom)):
        im, M = warp(photo, meta[side]['rings_px'], side)
        cv2.imwrite(os.path.join(ROOT, rev, '%s.jpg' % side), im, [cv2.IMWRITE_JPEG_QUALITY, 92])   # archival, git-ignored
        meta[side]['homography'] = M.tolist()
        blk = block(im, layer)
        m = re.search(r'\t\(image\n\t\t\(at [^\n]*\n\t\t\(layer "%s"\).*?\n\t\)\n' % re.escape(layer), s, re.S)
        s = s[:m.start()] + blk + s[m.end():] if m else re.sub(r'^\t\(embedded_fonts', lambda x: blk + x.group(0), s, count=1, flags=re.M)
    open(pcb, 'w', newline='\n').write(s)
    json.dump(meta, open(os.path.join(HERE, '..', 'data', 'pi4_rev_%s.underlay.json' % rev), 'w'), indent=1)
    print(rev, 'embedded', os.path.getsize(pcb) // 1024, 'kB')


if __name__ == '__main__':
    main(*sys.argv[1:4])
