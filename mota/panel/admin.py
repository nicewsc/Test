"""维护命令：清黑名单 / 清缓存 / 强制刷新。

用法：
    python admin.py refresh
    python admin.py clear-blacklist
    python admin.py clear-cache
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
IO_DIR = IO
BLACK = os.path.join(IO, 'dsh_blacklist.txt')
CACHE = os.path.join(IO, 'calc_cache.txt')
FORCE = os.path.join(IO, 'force_refresh.flag')
LOCKFIRST = os.path.join(IO, 'lock_first.flag')


def refresh():
    for p2 in (os.path.join(IO, 'last_full.json'), os.path.join(IO, 'last_loadout.txt')):
        try:
            os.remove(p2)
        except OSError:
            pass
    with open(FORCE, 'w', encoding='ascii') as f:
        f.write('1')
    print('已请求强制刷新（监听会在 1 秒内重算）')


def clear_blacklist():
    n = 0
    try:
        with open(BLACK, encoding='utf-8') as f:
            n = sum(1 for ln in f if ln.strip())
        os.remove(BLACK)
    except OSError:
        pass
    print('已清空黑名单（原有 %d 条）' % n)


def clear_cache():
    size = 0
    try:
        size = os.path.getsize(CACHE)
        os.remove(CACHE)
    except OSError:
        pass
    print('已清空缓存（%.1f MB）' % (size / 1048576.0))


def lock_first(action='toggle'):
    if action == 'on':
        open(LOCKFIRST, 'w').write('1')
        print('已锁定第一格（只搜索第二格）')
    elif action == 'off':
        try:
            os.remove(LOCKFIRST)
        except OSError:
            pass
        print('已解锁第一格（完整搜索）')
    else:
        if os.path.exists(LOCKFIRST):
            os.remove(LOCKFIRST)
            print('已解锁第一格（完整搜索）')
        else:
            open(LOCKFIRST, 'w').write('1')
            print('已锁定第一格（只搜索第二格）')



def clear_map(mid):
    """把某张图从「已走过」缓存里删掉（已清完不想再看到）。"""
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out',
                        'map_monsters_cache.json')
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        print('读不到缓存')
        return
    # 同时记入「已清完」列表，资源段不再展示
    try:
        cf = os.path.join(IO, 'cleared_maps.json')
        data2 = []
        if os.path.exists(cf):
            data2 = json.load(open(cf, encoding='utf-8')) or []
        if int(mid) not in data2:
            data2.append(int(mid))
            open(cf + '.tmp', 'w', encoding='utf-8').write(json.dumps(sorted(data2)))
            os.replace(cf + '.tmp', cf)
    except Exception:
        pass
    key = str(int(mid))
    if key in data:
        del data[key]
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(path + '.tmp', path)
        print('已从已走过缓存移除 图%s' % key)
    else:
        print('图%s 本来就不在缓存里' % key)



def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == 'refresh':
        refresh()
    elif cmd == 'clear-blacklist':
        clear_blacklist()
    elif cmd == 'clear-cache':
        clear_cache()
    elif cmd == 'clear-map':
        clear_map(sys.argv[2])
    elif cmd == 'lock-first':
        lock_first(sys.argv[2] if len(sys.argv) > 2 else 'toggle')
    else:
        print('未知命令：%s' % cmd)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
