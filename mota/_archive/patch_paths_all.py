import io
import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def sub(fn, old, new, count=1):
    path = os.path.join(P, fn)
    s = open(path, encoding='utf-8').read()
    assert old in s, (fn, old[:40])
    s = s.replace(old, new, count)
    open(path, 'w', encoding='utf-8', newline='\n').write(s)
    print('patched', fn)


# cache_db.py
sub('cache_db.py',
    "HERE = os.path.dirname(os.path.abspath(__file__))\nTXT = r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io\\calc_cache.txt'",
    "HERE = os.path.dirname(os.path.abspath(__file__))\nimport paths\nTXT = os.path.join(paths.io_dir(), 'calc_cache.txt')")

# surrogate.py
sub('surrogate.py',
    "CACHE = r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io\\calc_cache.txt'",
    "import paths\nCACHE = os.path.join(paths.io_dir(), 'calc_cache.txt')")

# watchdog.py
sub('watchdog.py',
    "PYW = r'C:\\Users\\wsc\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\pythonw.exe'",
    "import paths\nPYW = paths.pythonw_exe()")
sub('watchdog.py',
    "WATCH_BEAT = r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io\\watch_beat.txt'",
    "WATCH_BEAT = os.path.join(paths.io_dir(), 'watch_beat.txt')")

# verify.py
sub('verify.py',
    "GAME = r'C:\\Users\\wsc\\Desktop\\MagicTower'\nIO = os.path.join(GAME, 'helper', 'io')\nPYW = r'C:\\Users\\wsc\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\pythonw.exe'",
    "import paths\nGAME = paths.game_dir()\nIO = paths.io_dir()\nPYW = paths.pythonw_exe()")

# test_desktop.py
sub('test_desktop.py',
    "IO = r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io'\nCALC = r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\calc\\Game.exe'",
    "import paths\nIO = paths.io_dir()\nCALC = paths.calc_exe()")

# monitor_calc_window.py
sub('monitor_calc_window.py',
    "return int(open(r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io\\calc_server.pid').read().strip())",
    "import paths\n        return int(open(os.path.join(paths.io_dir(), 'calc_server.pid')).read().strip())")

# live.py fallback
sub('live.py',
    '    cands.append(r"C:\\Users\\wsc\\Desktop\\MagicTower")',
    '    cands.append(paths.game_dir())')
sub('live.py',
    "import macro\nimport plan as P\nimport rules",
    "import macro\nimport paths\nimport plan as P\nimport rules")
