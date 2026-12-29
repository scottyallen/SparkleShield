# v5 generators

Run these from anywhere. They are headless (kicad-cli plus KiCad's Python), so no GUI opens. Nothing here imports from `pcb/v4`; the v4 scripts were copied and adapted.

    scripts/build.sh        # footprints, symbol, schematic, project, board, then ERC, DRC and verify.py
    scripts/build.sh fab    # ... plus gerbers/drill/zip, BOM, renders, plots, fit-test.pdf

    $KPY scripts/test_verify_faults.py   # plants 17 faults one at a time and checks verify.py catches each

`KPY` is the Python that can `import pcbnew`. It defaults to `~/code/KiCAD-MCP-Server/venv/bin/python`. Everything `build.sh` writes that is not a project file goes to `build/` (git-ignored).

| Script | Writes |
|---|---|
| `led_geometry.py` | nothing: the one source of numbers for the bent WS2812D-F5 (datasheet dimensions, jig bend, pad positions, pin names) |
| `gen_led_footprint.py` | `SparkleShield.pretty/LED_WS2812D-F5_Zigzag_P2.54mm.kicad_mod` |
| `make_bent_led.py` | `SparkleShield.3dshapes/LED_WS2812D-F5_Zigzag.step`. Needs build123d: run `cad run scripts/make_bent_led.py` from `pcb/v5`. Not run by `build.sh`. |
| `gen_footprints.py` | the other footprints in `SparkleShield.pretty/`: Arduino header set at the v3 positions (v4's tall XFCN header models from `SparkleShield.3dshapes/*.stpZ`, plastic on the back), v3-size solder jumper, peg-less screw terminal, wire pad, and v4's 1206 cap with 1.6 mm wide pads for the caps beside the header plastic |
| `gen_schematic.py` | `SparkleShield.kicad_sym` (the WS2812D-F5 symbol: stock `LED:WS2812B` drawing, pins renumbered 1 DOUT, 2 VDD, 3 GND, 4 DIN; placed with the value WS2812D-F5-V6), `sym-lib-table`, `SparkleShield.kicad_sch` (with the optional caps C1-C15 and LCSC numbers) |
| `gen_project.py` | `SparkleShield.kicad_pro` from `project_template.json`, with v4's JLCPCB-class rules |
| `jlcpcb.kicad_dru` | JLCPCB's published limits as KiCad custom rules, plus v4's rule keeping capacitors 0.5 mm from the header plastic; `build.sh` copies it to `SparkleShield.kicad_dru` so every DRC checks them |
| `gen_pcb.py build/netlist.xml` | `SparkleShield.kicad_pcb`: placement read from the v3 `.brd`, the optional caps on the back, routing, pours, silk, zone fill |
| `verify.py [board]` | chain and pin-mapping, v3 positions, orientation, pad gaps, 3D-model legs; the vertical clearance of the joints over the Uno's USB-B shell and barrel jack; reports the VCC pour widths; the caps: values, nets, header-plastic gap, and a DRC of a copy with every cap removed (writes `build/nocaps/`); about 30 s on an idle machine |
| `test_verify_faults.py` | nothing kept: writes each faulty copy to `build/fault/`, runs `verify.py` on it, deletes it (about 1 minute per fault on an idle machine) |
| `drc_summary.py build/drc.json` | DRC report grouped by type |
| `fab.sh` | `fab/`, `bom.csv`, `renders/`, `fit-test.pdf` |
| `layout.py` | nothing: board-level constants (outline, LED turn, Uno keep-outs, stack height with the tall header, solder allowance, the cap list and parts, the LED part) |
| `shield_on_uno.py` | nothing on disk: the shield seated on an Uno R3 model for the cad viewer, at `layout.STACK_GAP`. Export the shield STEP first (command in its docstring), then `cad run scripts/shield_on_uno.py` from `pcb/v5`; `cad model interference <id>` checks it. Not run by `build.sh`. |

`sexpr.py` is the small s-expression reader/writer used by the footprint and schematic generators.

kicad-cli 10.0.5 on macOS has sometimes aborted inside `--refill-zones`; `build.sh` then reruns DRC on the zone fill that `gen_pcb.py` saved with the project rules (as v4's does).
