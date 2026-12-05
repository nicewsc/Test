"""看门狗：确保托管在跑；监听心跳停了就杀掉让托管重启。

由计划任务 RebirthHelperWatchdog 每 5 分钟调用。
"""

import os
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
IO = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Users')  # unused
import paths
PYW = paths.pythonw_exe()
HOST = os.path.join(HERE, 'helper_host.py')
WATCH_BEAT = os.path.join(paths.io_dir(), 'watch_beat.txt')

HIDE = 0x08000000


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-Command', cmd],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=30, creationflags=HIDE).stdout.decode('utf-8', 'replace')


def main():
    out = ps("Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
             "Where-Object { $_.CommandLine -match 'helper_host' } | "
             "Select-Object -ExpandProperty ProcessId")
    if not out.strip():
        subprocess.Popen([PYW, HOST], cwd=HERE, creationflags=HIDE)
        return
    # 托管在跑：检查监听心跳
    try:
        age = time.time() - os.path.getmtime(WATCH_BEAT)
    except OSError:
        age = 999
    if age > 120:
        ps("Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
           "Where-Object { $_.CommandLine -match 'gear_watch' } | "
           "Stop-Process -Force -ErrorAction SilentlyContinue")


def maybe_backup():
    """每天最多一次自动备份。"""
    import time
    stamp_file = os.path.join(HERE, 'out', 'backup_last.txt')
    try:
        last = os.path.getmtime(stamp_file)
        if time.time() - last < 24 * 3600:
            return
    except OSError:
        pass
    try:
        import backup
        backup.main()
        with open(stamp_file, 'w', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S'))
    except Exception:
        pass


if __name__ == '__main__':
    maybe_backup()
    main()
