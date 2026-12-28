#!/bin/bash
# DRC with retries: kicad-cli 10.0.5 on this Mac sometimes dies at random in a
# Swift layer ("SwiftNativeNSArray ... Array index out of range") before it
# reads the board; the same file passes on a re-run.
cd "$(dirname "$0")/.."
export FONTCONFIG_FILE=/dev/null
for i in 1 2 3 4 5 6; do
  rm -f build/drc.json
  nice kicad-cli pcb drc --refill-zones --severity-all --format json -o build/drc.json DensityStudy.kicad_pcb >/dev/null 2>&1
  [ -s build/drc.json ] && break
  echo "kicad-cli crashed (attempt $i), retrying" >&2
done
python3 - <<'PY'
import json, collections
d = json.load(open('build/drc.json'))
print('DRC violations', len(d['violations']), 'unconnected', len(d['unconnected_items']))
print(dict(collections.Counter((v['type'], v['severity']) for v in d['violations'])))
for v in d['violations'][:12]:
    print(' ', v['type'], '|', v['description'], '|', [(i['description'][:60], i['pos']) for i in v['items']])
for v in d['unconnected_items'][:12]:
    print('  U', [(i['description'][:60], i['pos']) for i in v['items']])
PY
