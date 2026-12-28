# v4 generators

Run these from anywhere. They are headless (kicad-cli plus KiCad's Python), so no GUI opens.

    scripts/build.sh        # footprints, schematic, project, board, then ERC, DRC and verify.py
    scripts/build.sh fab    # ... plus gerbers/drill/zip, BOM, renders, plots, fit-test.pdf

`KPY` is the Python that can `import pcbnew`. It defaults to `~/code/KiCAD-MCP-Server/venv/bin/python`.

| Script | Writes |
|---|---|
| `gen_footprints.py` | `SparkleShield.pretty/`: hand-solder MINI-E, Arduino header set at the v3 positions (with pin-header 3D models pointing out of the back), peg-less screw terminal, wire pad |
| `gen_schematic.py [n_caps]` | `SparkleShield.kicad_sch` (number of 100 nF caps from `layout.py`) |
| `gen_project.py` | `SparkleShield.kicad_pro` from `project_template.json`, with JLCPCB-class rules |
| `gen_pcb.py build/netlist.xml` | `SparkleShield.kicad_pcb`: placement, routing, pours, silk, zone fill |
| `verify.py` | chain / position / net checks and the clearance figures (takes about 90 s) |
| `drc_summary.py build/drc.json` | DRC report grouped by type |
| `fab.sh` | `fab/`, `bom.csv`, `renders/`, `fit-test.pdf` |

`sexpr.py` is the small s-expression reader/writer used by the footprint and schematic generators.
