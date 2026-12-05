"""Browse equipment effects extracted from game scripts.

Usage:
    python panel/equip_browser.py <名称或id>
    python panel/equip_browser.py --list
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')


def load(name, default):
    try:
        with open(os.path.join(OUT, name), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    eff = load('equip_effects.json', {})
    coeff = load('equip_coeffs.json', {})
    db = load('database.json', {})

    names = {}
    for i, w in enumerate(db.get('Weapons') or []):
        if w and w.get('name'):
            names[str(i)] = ('weapon', w['name'])
    for i, a in enumerate(db.get('Armors') or []):
        if a and a.get('name'):
            names.setdefault(str(i), ('armor', a['name']))

    if args[0] == '--list':
        for k in sorted(names, key=lambda x: int(x)):
            kind, nm = names[k]
            flag = '*' if k in coeff else ' '
            print('%s %4s %-6s %s' % (flag, k, kind, str(nm)[:40]))
        return

    q = args[0]
    hits = []
    if q.isdigit() and q in names:
        hits = [q]
    else:
        for k, (_kind, nm) in names.items():
            if q in str(nm):
                hits.append(k)

    if not hits:
        print('no match:', q)
        return

    for k in hits[:5]:
        kind, nm = names[k]
        print('\n=== id %s  %s  %s ===' % (k, kind, nm))
        c = coeff.get(k)
        if c:
            for e in c['effects'][:12]:
                print('  %-2s %-10s %-10s %-14s %s'
                      % (e['op'], e['target'], e['value'], e['ref'], e['cond']))
        else:
            print('  (no numeric coefficients)')
        raw = eff.get(k) or []
        for it in raw[:3]:
            print('  [脚本%d:%d] %s' % (it['script'], it['line'], it['code'][:110]))


if __name__ == '__main__':
    main()
