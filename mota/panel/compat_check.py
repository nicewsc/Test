"""Version compatibility check for a game folder.

Usage:
    python panel/compat_check.py [game_dir]
"""

import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ARC = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'mota', '_archive')
DEFAULT_GAME = r'C:\Users\wsc\Desktop\MagicTower'
DEFAULT_IO = r'C:\Users\wsc\Desktop\MagicTower\helper\io'

STATE_ID = 99990001
CALC_ID = 99990002

REQUIRED_STATE_KEYS = ['map', 'x', 'y', 'equips', 'slots', 'skills', 'combo',
                       'atk', 'defv', 'hp', 'maxhp', 'allmobs']


def check(cond, msg, warns, fails):
    if cond:
        print('  OK   ', msg)
    else:
        print('  FAIL ', msg)
        fails.append(msg)


def warn(cond, msg, warns):
    if cond:
        print('  OK   ', msg)
    else:
        print('  WARN ', msg)
        warns.append(msg)


def load_scripts(path):
    sys.path.insert(0, ARC)
    import inject_state5 as m
    try:
        _, obj = m.load_raw(path)
        return obj
    except Exception as exc:
        return exc


def main():
    game = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GAME
    io = os.environ.get('DSH_IO_DIR') or DEFAULT_IO
    print('game dir:', game)
    warns, fails = [], []

    print('\n== files ==')
    for rel in ('Game.exe', 'Game.ini', os.path.join('Data', 'Scripts.rxdata'),
                os.path.join('Data', 'Enemies.rxdata')):
        check(os.path.exists(os.path.join(game, rel)), rel, warns, fails)

    print('\n== injected scripts ==')
    obj = load_scripts(os.path.join(game, 'Data', 'Scripts.rxdata'))
    if isinstance(obj, Exception):
        fails.append('read Scripts.rxdata: %s' % obj)
        print('  FAIL 读取失败:', obj)
    else:
        ids = [e[0] for e in obj]
        check(STATE_ID in ids, 'contains state exporter id %d' % STATE_ID, warns, fails)
        check(CALC_ID not in ids, 'player copy has no CALC script', warns, fails)
        print('  info  scripts:', len(obj))

    print('\n== calculator copy ==')
    calc = os.path.join(game, 'helper', 'calc', 'Data', 'Scripts.rxdata')
    if os.path.exists(calc):
        cobj = load_scripts(calc)
        if isinstance(cobj, Exception):
            warn(False, 'read calc scripts: %s' % cobj, warns)
        else:
            ids = [e[0] for e in cobj]
            warn(CALC_ID in ids, 'contains CALC script', warns)
    else:
        warn(False, 'calculator copy missing', warns)

    print('\n== exported state ==')
    state_path = os.path.join(game, 'dsh_state.json')
    if os.path.exists(state_path):
        try:
            st = json.load(open(state_path, encoding='utf-8'))
        except Exception as exc:
            st = {}
            warn(False, 'state json parse: %s' % exc, warns)
        for key in REQUIRED_STATE_KEYS:
            warn(key in st, 'state key "%s"' % key, warns)
    else:
        warn(False, 'dsh_state.json missing (game not run yet?)', warns)

    print('\n== data files ==')
    for rel in ('out/database.json', 'out/enemy_skills.json',
                'out/skill_types.json', 'out/map_monsters_cache.json'):
        warn(os.path.exists(os.path.join(HERE, rel)), rel, warns)

    print('\n== io dir ==')
    warn(os.path.isdir(io), 'io dir exists: %s' % io, warns)
    for name in ('calc_req.txt', 'calc_cache.txt'):
        warn(os.path.exists(os.path.join(io, name)), name, warns)

    print('\n== verdict ==')
    if fails:
        print('FAIL:', len(fails), 'issue(s) - injection or paths broken')
        for f in fails:
            print('  -', f)
        return 2
    if warns:
        print('WARN:', len(warns), 'issue(s) - may need re-inject/rebuild')
        for w in warns:
            print('  -', w)
        return 1
    print('OK: compatible')
    return 0


if __name__ == '__main__':
    sys.exit(main())
