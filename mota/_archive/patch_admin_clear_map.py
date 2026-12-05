import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
p = os.path.join(P, 'admin.py')
s = open(p, encoding='utf-8').read()

if 'clear_map' not in s:
    helper = '''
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
    key = str(int(mid))
    if key in data:
        del data[key]
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(path + '.tmp', path)
        print('已从已走过缓存移除 图%s' % key)
    else:
        print('图%s 本来就不在缓存里' % key)


'''
    anchor = 'def main():'
    s = s.replace(anchor, helper + '\n' + anchor, 1)
    s = s.replace("    elif cmd == 'lock-first':", "    elif cmd == 'clear-map':\n        clear_map(sys.argv[2])\n    elif cmd == 'lock-first':", 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('admin clear-map added')
