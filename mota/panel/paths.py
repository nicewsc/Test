"""路径解析：环境变量 → panel/config.json → 默认值。

所有脚本统一走这里，换设备只改 config.json。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, 'config.json')


def _cfg():
    try:
        with open(CFG, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _find_game(c=None):
    env = os.environ.get('DSH_GAME_DIR') or os.environ.get('MOTA_GAME')
    if env:
        return env
    c = _cfg() if c is None else c
    if c.get('game_dir'):
        return str(c['game_dir'])
    for base in (os.path.dirname(HERE), os.getcwd()):
        for name in ('Game.exe',):
            if os.path.exists(os.path.join(base, name)):
                return base
    return os.path.dirname(HERE)


def game_dir():
    return _find_game()


def io_dir():
    env = os.environ.get('DSH_IO_DIR')
    if env:
        return env
    c = _cfg()
    if c.get('io_dir'):
        return str(c['io_dir'])
    return os.path.join(game_dir(), 'helper', 'io')


def calc_dir():
    env = os.environ.get('DSH_CALC_DIR')
    if env:
        return env
    c = _cfg()
    if c.get('calc_dir'):
        return str(c['calc_dir'])
    return os.path.join(game_dir(), 'helper', 'calc')


def calc_exe():
    env = os.environ.get('DSH_CALC_EXE')
    if env:
        return env
    return os.path.join(calc_dir(), 'Game.exe')


def python_exe():
    return os.environ.get('DSH_PY') or sys.executable


def pythonw_exe():
    env = os.environ.get('DSH_PYW')
    if env:
        return env
    exe = python_exe()
    cand = exe.replace('python.exe', 'pythonw.exe')
    return cand if os.path.exists(cand) else exe


def data_dir():
    env = os.environ.get('DSH_DATA_DIR')
    if env:
        return env
    c = _cfg()
    if c.get('data_dir'):
        return str(c['data_dir'])
    return os.path.join(HERE, 'out')
