"""测试：把计算实例启动到一个隐藏的 Windows 桌面，看看能否正常计算。"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import time

user32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

import paths
IO = paths.io_dir()
CALC = paths.calc_exe()
DESK = 'DSHCalcDesk'


def main():
    user32.CreateDesktopW.restype = wt.HANDLE
    hdesk = user32.CreateDesktopW(DESK, None, None, 0, 0x10000000, None)
    print('desktop handle', hdesk)
    if not hdesk:
        print('CreateDesktop failed', k32.GetLastError())
        return

    si = subprocess.STARTUPINFO()
    si.lpDesktop = DESK
    env = dict(os.environ)
    env['CALC_IO'] = IO
    p = subprocess.Popen([CALC], cwd=os.path.dirname(CALC), env=env, startupinfo=si)
    print('pid', p.pid)
    time.sleep(4)
    req = os.path.join(IO, 'calc_req.txt')
    resp = os.path.join(IO, 'calc_resp.txt')
    with open(req, 'w', encoding='ascii') as f:
        f.write('SEQ %d\n49|7,10|2|49' % time.time_ns())
    try:
        os.remove(resp)
    except OSError:
        pass
    t0 = time.time()
    while time.time() - t0 < 20:
        if os.path.exists(resp):
            break
        time.sleep(0.1)
    if os.path.exists(resp):
        print('OK', open(resp, encoding='utf-8').read().strip())
    else:
        print('NO RESP')
    print('log tail:')
    try:
        lines = open(os.path.join(IO, 'calc_log.txt'), encoding='utf-8', errors='replace').read().splitlines()
        print('\n'.join(lines[-4:]))
    except OSError:
        pass
    p.terminate()
    user32.CloseDesktop(hdesk)


if __name__ == '__main__':
    main()
