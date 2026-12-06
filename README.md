# Raspberry Pi 4 Model B board reconstruction

A KiCad 10 reconstruction of the Raspberry Pi 4 Model B board (part placement, part identification, nets traced from
real boards), published as interactive boardviews for repair work. Each board revision is reconstructed separately.

> [!WARNING]
> **Unofficial, incomplete and possibly wrong.**
> * **Not official.** Not made, endorsed or checked by Raspberry Pi Ltd, and not based on official schematics or layout
>   files. "Raspberry Pi" is a trademark of Raspberry Pi Ltd; this project is not affiliated with it.
> * **Made by a hobbyist.** Reverse engineered by an untrained hobbyist from photos and multimeter probing, not by an
>   electronics professional.
> * **Incomplete and possibly wrong.** Many parts are unidentified and most nets are untraced. Positions, values, part
>   numbers and connections may be wrong, and your board may differ.
> * **Use at your own risk.** Board-level repair can destroy hardware and can be dangerous. Check everything against
>   your own board, your own measurements and the manufacturers' datasheets before you solder or apply power. Provided
>   "as is" with no warranty of any kind; the authors and contributors accept no liability for any damage or injury.

* **View it:** <https://dpetzel.github.io/pi4-boardview/> lists the revisions, rebuilt from `main` on every push

| Revision | Viewer | Downloads (always the latest build) | Status |
|---|---|---|---|
| 1.1 | [pi4-boardview/1.1/](https://dpetzel.github.io/pi4-boardview/1.1/) | [HTML](https://dpetzel.github.io/pi4-boardview/1.1/pi4_rev_1.1-boardview.html) · [.brd](https://dpetzel.github.io/pi4-boardview/1.1/pi4_rev_1.1.brd) | Started from photos only: connectors, ICs, crystals, test points (rail nets), J2 at rev 1.4 positions checked on the photo. See [Rev 1.1 and 1.2](#rev-11-and-12) |
| 1.2 | [pi4-boardview/1.2/](https://dpetzel.github.io/pi4-boardview/1.2/) | [HTML](https://dpetzel.github.io/pi4-boardview/1.2/pi4_rev_1.2-boardview.html) · [.brd](https://dpetzel.github.io/pi4-boardview/1.2/pi4_rev_1.2.brd) | Started from photos only: connectors, ICs, crystals, test points (rail nets), J2 at rev 1.4 positions checked on the photo. See [Rev 1.1 and 1.2](#rev-11-and-12) |
| 1.4 | [pi4-boardview/1.4/](https://dpetzel.github.io/pi4-boardview/1.4/) | [HTML](https://dpetzel.github.io/pi4-boardview/1.4/pi4_rev_1.4-boardview.html) · [.brd](https://dpetzel.github.io/pi4-boardview/1.4/pi4_rev_1.4.brd) | In progress. 50 parts (passives, FB12, Q1, Q2) that are in the schematic but not yet located on the photos are set to "Exclude from board" (no footprint) until their position is known. One example: R85 vs FB12 near the VL805 is ambiguous on the photos |
| 1.5 | [pi4-boardview/1.5/](https://dpetzel.github.io/pi4-boardview/1.5/) | [HTML](https://dpetzel.github.io/pi4-boardview/1.5/pi4_rev_1.5-boardview.html) · [.brd](https://dpetzel.github.io/pi4-boardview/1.5/pi4_rev_1.5.brd) | Started: DA9090 PMIC, C13, test points (linked, rail nets), J2, crystals, BCM2711, VL805, connectors, RAM, Ethernet PHY |

The HTML viewer is self-contained and works offline; the `.brd` is for
[OpenBoardView](https://github.com/OpenBoardView/OpenBoardView). To find a board's revision, run `grep Revision /proc/cpuinfo` on it:
the last digit of the code is the revision (`c03111` = rev 1.1, `c03112` = rev 1.2, `c03114` = rev 1.4, `c03115` = rev 1.5).

## Repository

| Path | What |
|---|---|
| `1.1/`, `1.2/`, `1.4/`, `1.5/` | One KiCad project per board revision (`pi4_rev_<rev>.kicad_pcb`, `.kicad_pro`, `.kicad_sch`). Top and bottom photos are embedded in each board as reference images (Eco1.User = top, Eco2.User = bottom) |
| `1.4/*.kicad_sch`, `1.4/pi4_rev_1.4.kicad_sym` | Rev 1.4 schematic (root sheet plus `board_only` and `top_ics` sub-sheets) and its symbols |
| `1.5/pi4_rev_1.5.kicad_sch` | Rev 1.5 schematic: DA9090 PMIC, C13, test points with rail nets, J2, 54/25 MHz crystals, BCM2711, VL805, connectors, RAM, Ethernet PHY |
| `1.1/pi4_rev_1.1.kicad_sch`, `1.2/pi4_rev_1.2.kicad_sch` | Rev 1.1 / 1.2 schematics: one sheet each, built from `tools/underlay/data/pi4_rev_<rev>.spec.json` |
| `tools/underlay/` | Scripts that add symbols (`sch_add.py`), place their footprints (`place.py`) and copy schematic nets to pads (`sync_nets.py`); `data/*.placements.json` holds the board positions |
| `tools/underlay/olderrevs/` | Rev 1.1 / 1.2 build: `build_specs.py` (parts and positions from rev 1.4), `skeleton.py` (empty project), `embed_underlays.py` (photo warp + embed); `data/pi4_rev_<rev>.underlay.json` holds the hole-ring fits and the resulting photo transforms |
| `lib/pi4_common.pretty/`, `lib/pi4_common.kicad_sym` | Footprints and symbols shared by all revisions (`${KIPRJMOD}/../lib` in each revision's lib tables), including both PMICs: MxL7704 (rev 1.4 and earlier) and DA9090 (rev 1.5) |
| `boardview.toml` | Boardview settings: title, landing-page intro, repo link, disclaimer |
| `.github/workflows/boardview.yml` | CI: builds the boardviews with [kicad-boardview](https://github.com/dpetzel/kicad-boardview) and deploys them to Pages |

The boardview files are build output and not committed.

### Adding a revision

Make a folder named after the revision (e.g. `1.2/`) holding one KiCad project, `pi4_rev_1.2.kicad_pcb` with the
board photos embedded as reference images. Scale and place the photos so the mounting holes land where rev 1.4's do (top-left
hole at (103.5, 78.5) mm, 58 x 49 mm pattern): all revisions then share one coordinate frame and parts can be copied
between them. The build picks up every top-level folder named like a version number,
so the new revision appears on the site and in every viewer's revision switcher on the next push. Add it to the table
above.

## Rev 1.1 and 1.2

Built from photos only. No rev 1.1 or 1.2 board is on hand, so nothing on these two was measured.

* **Photos.**
  * Rev 1.1: top and bottom of 20621.1 (`c03111`, 4GB).
  * Rev 1.2: top and bottom of 20615.1 (`c03112`, 4GB).
  * These are the same photos the rpi.dpetzel.info component pages use. They are hand-held listing shots at about 30 px/mm.
* **Underlays.** Each photo is perspective-warped onto the rev 1.4 frame through the four mounting-hole rings. Each ring centre comes from a circle fit to the ring's outer edge. The warp is exact at the holes, and 50/50 blends with the rev 1.4 underlays show no doubling. Tall parts (ports, headers, the SoC lid) lean a little in these photos (parallax), so their photo outline can sit up to about 0.5 mm off their pads. Better photos can replace these later: rerun `embed_underlays.py` with the new photos' ring fits.
* **Parts.** Every part is at its rev 1.4 position. A part was entered only after two checks on that revision's photo:
  * the rev 1.4 pads drawn over the photo landed on the part;
  * a local image correlation against rev 1.4 found no shift above 0.3 mm on the bottom side, and nothing beyond parallax on the top.
* **What was entered.**
  * Connectors: J1, J3, J4, J6, J7, J8, J9001, J10–J14.
  * J2.
  * BCM2711, VL805, BCM54213PE, MxL7704 and the LPDDR4.
  * The three crystals.
  * All silkscreened test points.
* **Where values come from.**
  * Read on the photos:
    * rev 1.1 MxL7704 logo and marking;
    * rev 1.2 SoC lid (`2711ZPKFSB06B0T`);
    * AEL25.00 on Y9002 on both revisions.
  * Not legible: the RAM, the PHY, and the rev 1.2 PMIC. Their values follow rev 1.4 and say so in `Evidence`.
* **Test points.**
  * Net names come from the official reduced schematic, the same as rev 1.5.
  * TP17 and TP20 are GND, from their 0 Ω readings.
  * Rev 1.1 test points carry the rpi.dpetzel.info readings in `Notes`. Rev 1.2 has no published readings.
* **Left out.**
  * Passives, including the USB-C CC resistors, which differ on rev 1.1.
  * D1 and R9001: not clearly visible at their rev 1.4 positions on these photos.
* **Shared symbols.** The rev 1.4 connector and RAM symbols were copied into `lib/pi4_common.kicad_sym` under generic names:
  * `Pi4_USB-C_Power`, `Pi4_FFC_30P`, `Pi4_Micro_HDMI`, `Pi4_AV_Jack`, `Pi4_RJ45_MagJack` and `LPDDR4_200FBGA_x32`;
  * the A/V jack's unmapped pins are numbered A, B and G to match its footprint pads;
  * the USB-C shell pins are marked as jumpered (one shell).
* **Also added to rev 1.5.** The same connectors, the RAM, the Ethernet PHY and TP18–TP20, with the same checks on the rev 1.5 photos (`olderrevs/add_to_15.py`). Rev 1.5 already had J1 and the SD socket.
* **USB stacks on top.** J11 and J12 are top-side parts with through-hole pins, like J10. Their footprints are drawn from the top, and they sit on F.Cu on every revision that has them (1.1, 1.2, 1.4, 1.5). Every pad stayed on its hole when they were moved (`olderrevs/usb_to_top.py`).
* **Checks.** Schematic parity is 0 on both boards. ERC shows only unconnected-pin warnings, plus one library-mismatch warning that KiCad raises for jumpered pins.

## Contributing

Edit a board in KiCad 10 and open a pull request. Part details go in footprint fields: `Function`, `Part`, `Notes`,
`Replacement`, and `Source` (`Source2`, `Source3`, … for more links). Fields holding a URL show as links in the
viewer. References ending in `**` or `?` (`REF**`, `R?`) are shown as unidentified parts.

Every pull request builds the boardviews. Download the `boardview` artifact from the PR's workflow run to check
your change before it's merged.

### Building locally

The boardviews are built by [kicad-boardview](https://github.com/dpetzel/kicad-boardview), which needs KiCad's
`pcbnew` Python module. Clone it next to this repo, then with Docker:

```sh
docker run --rm -v "$PWD/..":/w -w /w/pi4-boardview kicad/kicad:10.0 python3 ../kicad-boardview/boardview.py site
```

or with the Python bundled with KiCad (on Windows, `"C:\Program Files\KiCad\10.0\bin\python.exe"`):

```sh
python3 ../kicad-boardview/boardview.py site                                # all revisions -> _site/, as CI builds it
python3 ../kicad-boardview/boardview.py export 1.4/pi4_rev_1.4.kicad_pcb   # one board -> 1.4/boardview/
```

The revision switcher only shows when the site is served over http(s), e.g. `python3 -m http.server -d _site`. KiCad
exports the last *saved* board, so save before building. See kicad-boardview's README for the options and board
conventions.

## License

[CC-BY-SA-4.0](LICENSE): share and adapt with attribution, and publish adaptations under the same license.
The license's disclaimer of warranties and limitation of liability apply in full.
