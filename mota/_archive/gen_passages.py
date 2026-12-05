"""从 Data/Tilesets.rxdata 生成 out/passages.json。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rmarshal  # noqa: E402

GAME = os.environ.get('DSH_GAME_DIR') or r'C:\Users\wsc\Desktop\永不复苏2.0正式版'
DATA = os.path.join(GAME, 'Data')
OUT = os.path.join(ROOT, 'panel', 'out', 'passages.json')


def main():
    tilesets = rmarshal.load(os.path.join(DATA, 'Tilesets.rxdata'))
    out = {}
    for tid, ts in enumerate(tilesets):
        if tid == 0 or ts is None:
            continue
        try:
            name = ts.attrs.get('name') or ''
            if isinstance(name, bytes):
                name = name.decode('utf-8', 'replace')
            table = ts.attrs.get('passages')
            data = list(getattr(table, 'data', []) or [])
        except Exception:
            continue
        if not data:
            continue
        out[str(tid)] = {'name': name, 'passages': data}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    print('写出 %d 个图块组 -> %s' % (len(out), OUT))


if __name__ == '__main__':
    main()
