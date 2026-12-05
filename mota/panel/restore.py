"""Restore a snapshot made by backup.py.

Usage:
    python panel/restore.py            # list snapshots
    python panel/restore.py <zip>      # restore (makes a safety copy first)
"""

import os
import shutil
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BACKUP = os.path.join(ROOT, '_backup')


def main():
    if len(sys.argv) < 2:
        if not os.path.isdir(BACKUP):
            print('no backups yet')
            return
        for name in sorted(os.listdir(BACKUP)):
            if name.startswith('snapshot-') and name.endswith('.zip'):
                p = os.path.join(BACKUP, name)
                print('%s  %.1f MB' % (name, os.path.getsize(p) / 1048576.0))
        return

    name = sys.argv[1]
    path = name if os.path.isabs(name) else os.path.join(BACKUP, name)
    if not os.path.exists(path):
        print('not found:', path)
        return

    safety = os.path.join(BACKUP, 'before-restore-%s.zip'
                          % time.strftime('%Y%m%d-%H%M%S'))
    try:
        import backup
        backup.main()
        latest = sorted(f for f in os.listdir(BACKUP)
                        if f.startswith('snapshot-'))[-1]
        shutil.copy(os.path.join(BACKUP, latest), safety)
    except Exception as exc:
        print('safety copy skipped:', exc)

    with zipfile.ZipFile(path) as zf:
        zf.extractall(ROOT)
    print('restored:', path)
    print('safety:', safety)


if __name__ == '__main__':
    main()
