"""Health check: helpers, heartbeat, files, calculator, cache.

Usage:
    python panel/health.py
"""

import os
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get('DSH_GAME_DIR') or r'C:\Users\wsc\Desktop\MagicTower'
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'

CREATE_NO_WINDOW = 0x08000000


def age(path):
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return None


def fmt_age(v):
    if v is None:
        return 'missing'
    if v < 120:
        return '%.1fs ago' % v
    return '%.1fmin ago' % (v / 60.0)


def py_procs():
    try:
        out = subprocess.run(
            ['powershell', '-NoProfile', '-Command',
             "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' OR Name='python.exe'\" | "
             "Select-Object -ExpandProperty CommandLine"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=20, creationflags=CREATE_NO_WINDOW).stdout.decode('utf-8', 'replace')
    except Exception:
        return []
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def count_rows(path, key_field=0):
    try:
        n = 0
        for ln in open(path, encoding='utf-8', errors='replace'):
            p = ln.strip().split('|')
            if len(p) > 1:
                n += 1
        return n
    except OSError:
        return 0


def tail(path, n=3):
    try:
        lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
        return lines[-n:]
    except OSError:
        return []


def main():
    issues = []
    print('== processes ==')
    procs = py_procs()
    for name, label in (('helper_host', 'host'), ('live.py', 'live'), ('gear_watch', 'watch')):
        hit = [p for p in procs if name in p]
        print('%-6s : %s' % (label, 'running' if hit else 'NOT RUNNING'))
        if not hit:
            issues.append(label + ' not running')

    print('\n== heartbeat ==')
    beat = age(os.path.join(IO, 'watch_beat.txt'))
    print('watch_beat : %s' % fmt_age(beat))
    if beat is None or beat > 120:
        issues.append('watcher heartbeat stale')

    print('\n== files ==')
    for label, path in (
        ('state', os.path.join(GAME, 'dsh_state.json')),
        ('panel', os.path.join(GAME, 'dsh_next.txt')),
        ('gear', os.path.join(IO, 'dsh_gear.txt')),
        ('mobcur', os.path.join(IO, 'dsh_mobcur.txt')),
        ('near', os.path.join(HERE, 'out', 'near.json')),
    ):
        a = age(path)
        print('%-7s : %s' % (label, fmt_age(a)))
    gear_age = age(os.path.join(IO, 'dsh_gear.txt'))
    state_age = age(os.path.join(GAME, 'dsh_state.json'))
    if gear_age is not None and gear_age > 180:
        if state_age is not None and state_age > 30:
            print('note: game state is paused (%.0fs old), stale gear expected' % state_age)
        else:
            issues.append('gear results stale (>3min)')

    print('\n== calculator ==')
    try:
        import calc_server
        print('pid      :', calc_server.pid())
        print('beat_age : %.1fs' % calc_server.beat_age())
        print('suspended:', os.path.exists(os.path.join(IO, 'calc_suspended.flag')))
        print('healthy  :', calc_server.healthy())
        if not calc_server.healthy() and os.path.exists(os.path.join(HERE, 'out', 'near.json')):
            issues.append('calculator unhealthy')
    except Exception as exc:
        print('error:', exc)
        issues.append('calc_server import failed')

    print('\n== results ==')
    print('gear rows :', count_rows(os.path.join(IO, 'dsh_gear.txt')))
    try:
        import json
        near = json.load(open(os.path.join(HERE, 'out', 'near.json'), encoding='utf-8'))
        print('near      :', near)
    except Exception:
        print('near      : missing')

    print('\n== sizes ==')
    for name in ('calc_cache.txt', 'calc_log.txt', 'train.jsonl'):
        path = os.path.join(IO, name) if name.startswith('calc') else os.path.join(HERE, 'out', name)
        if os.path.exists(path):
            print('%-14s : %.2f MB' % (name, os.path.getsize(path) / 1048576.0))

    print('\n== recent watcher log ==')
    for ln in tail(os.path.join(HERE, 'gear_watch.log')):
        print(' ', ln)

    print('\n== verdict ==')
    if issues:
        for it in issues:
            print('WARN:', it)
    else:
        print('OK: all checks passed')


if __name__ == '__main__':
    main()
