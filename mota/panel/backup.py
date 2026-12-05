"""备份面板代码与数据到 mota/_backup/<时间戳>.zip，保留最近 10 份。"""
import os
import shutil
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BACKUP = os.path.join(ROOT, '_backup')
KEEP = 10

INCLUDE_DIRS = ['panel']
INCLUDE_FILES = [
    os.path.join('_archive', 'inject_state5.py'),
    os.path.join('_archive', 'calc_server2.rb.txt'),
    os.path.join('_archive', 'install_calc_server2.py'),
]


def main():
    os.makedirs(BACKUP, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    path = os.path.join(BACKUP, 'snapshot-%s.zip' % stamp)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for d in INCLUDE_DIRS:
            base = os.path.join(ROOT, d)
            for root, _dirs, files in os.walk(base):
                if '__pycache__' in root:
                    continue
                for f in files:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, ROOT)
                    zf.write(full, rel)
        for f in INCLUDE_FILES:
            full = os.path.join(ROOT, f)
            if os.path.exists(full):
                zf.write(full, f)
    size = os.path.getsize(path) / 1048576.0
    print('已备份：%s（%.1f MB）' % (path, size))

    snaps = sorted(
        (os.path.join(BACKUP, f) for f in os.listdir(BACKUP) if f.endswith('.zip')),
        key=os.path.getmtime, reverse=True)
    for old in snaps[KEEP:]:
        try:
            os.remove(old)
            print('清理旧备份：%s' % os.path.basename(old))
        except OSError:
            pass


if __name__ == '__main__':
    main()
