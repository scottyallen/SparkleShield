# v4 generators

Run these from anywhere. They are headless (kicad-cli plus KiCad's Python), so no GUI opens.

    scripts/build.sh        # footprints, schematic, project, board, then ERC, DRC and verify.py
    scripts/build.sh fab    # ... plus gerbers/drill/zip, BOM, renders, plots, fit-test.pdf

    SS_VARIANT=v4-long scripts/build.sh fab   # the same for the long board, written to ../v4-long

The long board was explored and not shipped (v4 uses taller pin headers instead), so `pcb/v4-long` is not in this repository; the command above regenerates it.

`layout.py` holds the variants. The long one is the base board with `GRID_SHIFT = BOARD_EXT = 10.5` mm: the LED grid and everything routed off it move toward the D0 end and the outline grows there, while the headers, JP1 and the USB end stay put. The few parts that differ between the two (DO pad, SJ1, C8, C11, the silkscreen) are picked with `layout.LONG` in `gen_pcb.py`. Every script writes into the variant's directory, so there is one copy of the code.

`KPY` is the Python that can `import pcbnew`. It defaults to `~/code/KiCAD-MCP-Server/venv/bin/python`.

| Script | Writes |
|---|---|
| `gen_footprints.py` | `SparkleShield.pretty/`: hand-solder MINI-E (3.64 x 3.40 mm cutout sized for JLCPCB slot tolerance, from `layout.LED_CUT_*`), Arduino header set at the v3 positions (with the tall-header 3D models pointing out of the back, and the header plastic drawn on B.Fab and B.CrtYd), peg-less screw terminal, wire pad, 1206 cap with 1.6 mm wide pads |
| `make_tall_header.py` | `SparkleShield.3dshapes/`: STEP models (gzip-compressed `.stpZ`) of the XFCN PZ254V-21-40-A60-1500 tall header; run with `uv run --no-project --with build123d python -I scripts/make_tall_header.py SparkleShield.3dshapes` from `pcb/v4`. Not run by `build.sh`. |
| `gen_schematic.py [n_caps]` | `SparkleShield.kicad_sch` (number of 100 nF caps from `layout.py`) |
| `gen_project.py` | `SparkleShield.kicad_pro` from `project_template.json`, with JLCPCB-class rules, and `SparkleShield.kicad_dru`: capacitors clear of the header plastic, JLCPCB's 2-layer 1 oz limits (each quoting JLCPCB's capabilities page, read 2026-12-28), then this project's tighter copper rules restated, because a custom rule overrides the board setup and netclass values |
| `gen_pcb.py build/netlist.xml` | `SparkleShield.kicad_pcb`: placement, routing, pours, silk, zone fill |
| `verify.py` | chain / position / net checks, the clearance figures, the LED cutout against the LED body (nominal and at JLCPCB's slot tolerance), Uno keep-outs and header-plastic clearance (takes 90 s to a few minutes) |
| `drc_summary.py build/drc.json` | DRC report grouped by type |
| `fab.sh` | `fab/`, `bom.csv`, `renders/`, `fit-test.pdf` |

`sexpr.py` is the small s-expression reader/writer used by the footprint and schematic generators.
