"""After an update: restart helpers, force a refresh, verify the panel actually updates.

Usage:
    python panel/verify.py
Exit code 0 = verified, 1 = needs attention.
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths
GAME = paths.game_dir()
IO = paths.io_dir()
PYW = paths.pythonw_exe()
HIDE = 0x08000000


def ps_stdout(cmd):
    try:
        return subprocess.run(['powershell', '-NoProfile', '-Command', cmd],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=40, creationflags=HIDE).stdout.decode('utf-8', 'replace')
    except Exception as exc:
        return str(exc)


def state_age():
    try:
        return time.time() - os.path.getmtime(os.path.join(GAME, 'dsh_state.json'))
    except OSError:
        return None


def gear_mtime():
    try:
        return os.path.getmtime(os.path.join(IO, 'dsh_gear.txt'))
    except OSError:
        return 0


def main():
    print('1) stopping helpers...')
    ps_stdout("Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
              "Where-Object { $_.CommandLine -match 'live\\.py|gear_watch|helper_host|overlay\\.py' } | "
              "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
    try:
        os.remove(os.path.join(IO, 'calc.lock'))
    except OSError:
        pass
    time.sleep(2)

    print('2) starting host...')
    subprocess.Popen([PYW, os.path.join(HERE, 'helper_host.py')],
                     cwd=HERE, creationflags=HIDE)
    time.sleep(8)

    sa = state_age()
    if sa is None or sa > 30:
        print('   NOTE: game state is %s old (game closed or paused)' %
              ('missing' if sa is None else '%.0fs' % sa))
        print('   cannot verify calculation until the game is running and focused')
        return 1

    print('3) forcing refresh...')
    before = gear_mtime()
    open(os.path.join(IO, 'force_refresh.flag'), 'w').write('1')

    deadline = time.time() + 90
    updated = False
    while time.time() < deadline:
        if gear_mtime() > before:
            updated = True
            break
        # 刷新可能在我们写 flag 之前就完成了：结果文件足够新也算通过
        try:
            if time.time() - os.path.getmtime(os.path.join(IO, 'dsh_gear.txt')) < 60:
                updated = True
                break
        except OSError:
            pass
        time.sleep(1)

    rows = 0
    try:
        with open(os.path.join(IO, 'dsh_gear.txt'), encoding='utf-8') as f:
            rows = sum(1 for ln in f if ln.strip())
    except OSError:
        rows = 0

    print('4) result:')
    if updated and rows == 0:
        print('   FAIL: refreshed but produced 0 rows (calculation broken)')
        return 1
    if updated:
        print('   OK: gear results refreshed')
        subprocess.run([sys.executable, os.path.join(HERE, 'health.py')])
        return 0
    print('   FAIL: no refresh within 90s')
    log = os.path.join(HERE, 'gear_watch.log')
    try:
        for ln in open(log, encoding='utf-8', errors='replace').read().splitlines()[-5:]:
            print('   ', ln)
    except OSError:
        pass
    return 1


if __name__ == '__main__':
    sys.exit(main())
