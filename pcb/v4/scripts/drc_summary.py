"""Summarise a kicad-cli DRC JSON report: counts by type, then the first few of each."""
import collections
import json
import sys

d = json.load(open(sys.argv[1]))
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 3
for key in ('violations', 'unconnected_items', 'schematic_parity'):
    items = d.get(key, [])
    by = collections.defaultdict(list)
    for v in items:
        by[(v['severity'], v['type'])].append(v)
    print('== %s: %d' % (key, len(items)))
    for (sev, typ), vs in sorted(by.items()):
        print('  %s %s x%d' % (sev, typ, len(vs)))
        for v in vs[:limit]:
            print('     ', v['description'], '|', ' / '.join('%s @(%.2f,%.2f)' % (i['description'][:60], i['pos']['x'] * 100 - 100 if i['pos']['x'] < 10 else i['pos']['x'], i['pos']['y'] * 100 - 50 if i['pos']['y'] < 10 else i['pos']['y']) for i in v['items']))
