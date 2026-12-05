"""Regression cases: record panel-vs-game damage, re-check after changes.

Usage:
    python panel/regression.py list
    python panel/regression.py add <eid> <game_value> [note]
    python panel/regression.py run
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
CASES = os.path.join(HERE, 'out', 'regression_cases.json')


def load_cases():
    try:
        with open(CASES, encoding='utf-8') as f:
            return json.load(f) or []
    except Exception:
        return []


def save_cases(cases):
    tmp = CASES + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CASES)


def read_rows():
    rows = {}
    try:
        with open(os.path.join(IO, 'dsh_gear.txt'), encoding='utf-8', errors='replace') as f:
            for line in f:
                p = line.strip().split('|')
                if len(p) < 4:
                    continue
                try:
                    rows[int(p[0])] = (int(p[1]), int(p[3]))
                except ValueError:
                    continue
    except OSError:
        pass
    return rows


def cmd_list():
    cases = load_cases()
    if not cases:
        print('no cases yet')
        return
    for i, c in enumerate(cases):
        print('%2d  eid=%-4s game=%-8s panel=%-8s %s' % (
            i, c.get('eid'), c.get('game'), c.get('panel'), c.get('note', '')))


def cmd_add(args):
    if len(args) < 2:
        print('usage: add <eid> <game_value> [note]')
        return
    eid = int(args[0])
    game = int(args[1])
    note = ' '.join(args[2:])
    rows = read_rows()
    panel = rows.get(eid, (None, None))[0]
    ctx = {}
    try:
        import live
        st = live.read_state()
        ctx = {'map': st.get('map'), 'equips': st.get('equips'),
               'level': st.get('level'), 'atk': st.get('atk')}
    except Exception:
        pass
    cases = load_cases()
    cases.append({'eid': eid, 'game': game, 'panel': panel, 'note': note,
                  'ctx': ctx, 'at': time.strftime('%Y-%m-%d %H:%M')})
    save_cases(cases)
    print('added eid=%d game=%d panel=%s' % (eid, game, panel))


def cmd_run():
    cases = load_cases()
    if not cases:
        print('no cases yet')
        return
    rows = read_rows()
    cur_vals = {}
    try:
        with open(os.path.join(IO, 'dsh_mobcur.txt'), encoding='utf-8') as f:
            for ln in f:
                p2 = ln.strip().split('|')
                if len(p2) >= 4 and p2[0].isdigit():
                    try:
                        cur_vals[int(p2[0])] = int(float(p2[3]))
                    except ValueError:
                        continue
    except OSError:
        pass
    cur_eids = set(cur_vals)
    for _e, (_b, _d) in rows.items():
        cur_vals.setdefault(_e, _b)
    ctx_now = {}
    try:
        import live
        st = live.read_state()
        ctx_now = {'map': st.get('map'), 'equips': st.get('equips'),
                   'level': st.get('level'), 'atk': st.get('atk')}
    except Exception:
        pass
    bad = 0
    for c in cases:
        eid = c['eid']
        cur = cur_vals.get(eid)
        game = c.get('game')
        if cur is None:
            if cur_eids and eid not in cur_eids:
                print('eid %-4s  SKIP (monster not on current map)' % eid)
                continue
            print('eid %-4s  panel missing (用例记录的 panel=%s, game=%s)'
                  % (eid, c.get('panel'), game))
            bad += 1
            continue
        cctx = c.get('ctx') or {}
        if cctx and ctx_now and (cctx.get('map') != ctx_now.get('map')
                                 or cctx.get('equips') != ctx_now.get('equips')):
            print('eid %-4s  SKIP (context changed: map %s->%s)' %
                  (eid, cctx.get('map'), ctx_now.get('map')))
            continue
        diff = cur - game
        rel = (float(diff) / abs(game) * 100) if game else 0
        flag = 'OK' if abs(rel) <= 10 else 'DIFF'
        if flag != 'OK':
            bad += 1
        print('eid %-4s  panel=%-9s game=%-9s diff=%-+8s (%+.1f%%) %s %s'
              % (eid, cur, game, diff, rel, flag, c.get('note', '')))
    print('\n%d/%d cases within 10%%' % (len(cases) - bad, len(cases)))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    cmd = args[0]
    if cmd == 'list':
        cmd_list()
    elif cmd == 'add':
        cmd_add(args[1:])
    elif cmd == 'run':
        cmd_run()
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
