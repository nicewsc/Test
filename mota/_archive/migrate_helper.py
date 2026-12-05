"""把计算实例与 IO 目录迁移到游戏目录下的 helper/。"""
import os
import shutil
import subprocess
import sys

GAME = r'C:\Users\wsc\Desktop\MagicTower'
HELPER = os.path.join(GAME, 'helper')
CALC = os.path.join(HELPER, 'calc')
IO = os.path.join(HELPER, 'io')
OLD_IO = r'C:\Users\wsc\Desktop\rebirth-calc-io'

COPY_DIRS = ['Data', 'Save', 'AutoSave', 'Info']
COPY_FILES = ['Game.exe', 'Game.ini', 'Config.dat']
JUNCTION_DIRS = ['Graphics', 'Audio', 'Magpie']


def build():
    os.makedirs(HELPER, exist_ok=True)
    os.makedirs(IO, exist_ok=True)
    os.makedirs(CALC, exist_ok=True)
    for f in COPY_FILES:
        src = os.path.join(GAME, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(CALC, f))
    for f in os.listdir(GAME):
        if f.lower().endswith('.dll'):
            shutil.copy2(os.path.join(GAME, f), os.path.join(CALC, f))
    for d in COPY_DIRS:
        src = os.path.join(GAME, d)
        dst = os.path.join(CALC, d)
        if os.path.isdir(src) and not os.path.exists(dst):
            shutil.copytree(src, dst)
    for d in JUNCTION_DIRS:
        src = os.path.join(GAME, d)
        dst = os.path.join(CALC, d)
        if os.path.isdir(src) and not os.path.exists(dst):
            subprocess.check_call(['cmd', '/c', 'mklink', '/J', dst, src],
                                  stdout=subprocess.DEVNULL)
    print('calc built:', CALC)


def move_io():
    moved = 0
    if os.path.isdir(OLD_IO):
        for f in os.listdir(OLD_IO):
            src = os.path.join(OLD_IO, f)
            dst = os.path.join(IO, f)
            if os.path.isfile(src):
                try:
                    shutil.move(src, dst)
                    moved += 1
                except OSError:
                    pass
    print('io files moved:', moved)


if __name__ == '__main__':
    build()
    move_io()
