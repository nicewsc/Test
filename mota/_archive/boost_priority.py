import ctypes
import os

k32 = ctypes.windll.kernel32
GAME_EXE = r'C:\Users\wsc\Desktop\MagicTower\Game.exe'

PROCESS_SET_INFORMATION = 0x0200
ABOVE_NORMAL = 0x00008000
HIGH = 0x00000080

applied = 0
for pid in _pids():
    h = k32.OpenProcess(PROCESS_SET_INFORMATION, False, pid)
    if not h:
        continue
    if k32.SetPriorityClass(h, ABOVE_NORMAL):
        print('set above-normal pid', pid)
        applied += 1
    k32.CloseHandle(h)
print('applied', applied)
