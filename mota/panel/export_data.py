"""把数据打包成一个 zip，方便手动传回（微信/QQ/U盘）。

用法：
    python export_data.py             # 常规（不含大数据库）
    python export_data.py --full      # 含 calc_cache.db / train.jsonl

默认内容：
    io/calc_cache.txt          伤害缓存（真源）
    io/dsh_gear.txt            最近推荐结果
    io/phase_times.json        各阶段耗时
    io/calc_log.txt            计算日志（只取尾部）
    panel/out/*.json           装备池/流派/公式等配置
    health.txt                 健康检查输出
"""

import os
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths

IO = paths.io_dir()
OUT = os.path.join(HERE, 'out')


def add(zf, path, arcname, tail=None):
    if not os.path.exists(path):
        return
    if tail:
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                lines = f.readlines()[-tail:]
            zf.writestr(arcname, ''.join(lines))
            return
        except OSError:
            return
    zf.write(path, arcname)


def main():
    full = '--full' in sys.argv
    stamp = time.strftime('%Y%m%d-%H%M%S')
    tag = os.environ.get('COMPUTERNAME') or 'device'
    dest = os.path.expanduser('~')
    if '--to' in sys.argv:
        i = sys.argv.index('--to')
        if i + 1 < len(sys.argv):
            dest = sys.argv[i + 1]
    try:
        os.makedirs(dest, exist_ok=True)
    except OSError:
        dest = os.path.expanduser('~')
    out = os.path.join(dest, 'mota-data-%s-%s.zip' % (tag, stamp))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zf:
        add(zf, os.path.join(IO, 'calc_cache.txt'), 'io/calc_cache.txt')
        add(zf, os.path.join(IO, 'dsh_gear.txt'), 'io/dsh_gear.txt')
        add(zf, os.path.join(IO, 'dsh_mobcur.txt'), 'io/dsh_mobcur.txt')
        add(zf, os.path.join(IO, 'phase_times.json'), 'io/phase_times.json')
        add(zf, os.path.join(IO, 'calc_log.txt'), 'io/calc_log.txt', tail=800)
        add(zf, os.path.join(IO, 'gear_watch.log'), 'io/gear_watch.log', tail=300)
        for name in sorted(os.listdir(OUT)):
            if name.endswith('.json'):
                add(zf, os.path.join(OUT, name), 'panel/out/' + name)
        cfg = os.path.join(HERE, 'config.json')
        add(zf, cfg, 'panel/config.json')
        if full:
            add(zf, os.path.join(OUT, 'calc_cache.db'), 'panel/out/calc_cache.db')
            add(zf, os.path.join(OUT, 'train.jsonl'), 'panel/out/train.jsonl')
        try:
            import health
            import io as _io
            from contextlib import redirect_stdout
            buf = _io.StringIO()
            with redirect_stdout(buf):
                health.main()
            zf.writestr('health.txt', buf.getvalue())
        except Exception:
            pass
    size = os.path.getsize(out) / 1024.0 / 1024.0
    print('已导出：%s（%.1f MB）' % (out, size))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
