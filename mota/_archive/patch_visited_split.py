import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
IO = r'C:\Users\wsc\Desktop\MagicTower\helper\io'


def patch_live():
    p = os.path.join(P, 'live.py')
    s = open(p, encoding='utf-8').read()

    helper = '''
VISITED_FILE = os.path.join(HERE, 'out', 'visited_maps.json')
CLEARED_FILE = os.path.join(IO, 'cleared_maps.json')


def load_cleared():
    try:
        with open(CLEARED_FILE, encoding='utf-8') as f:
            return set(int(x) for x in json.load(f))
    except Exception:
        return set()


def mark_cleared(mid):
    try:
        data = load_cleared()
        data.add(int(mid))
        tmp = CLEARED_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(sorted(data), f)
        os.replace(tmp, CLEARED_FILE)
    except Exception:
        pass


def load_visited():
    try:
        with open(VISITED_FILE, encoding='utf-8') as f:
            return set(int(x) for x in json.load(f))
    except Exception:
        return set()


def mark_visited(mid):
    try:
        data = load_visited()
        if int(mid) in data:
            return
        data.add(int(mid))
        tmp = VISITED_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(sorted(data), f)
        os.replace(tmp, VISITED_FILE)
    except Exception:
        pass

'''
    anchor = 'def visited_maps_of():'
    assert anchor in s
    s = s.replace(anchor, helper + '\n' + anchor, 1)

    old = '''def visited_maps_of():
    out = set()
    path = os.path.join(HERE, "out", "map_monsters_cache.json")
    try:
        with open(path, encoding="utf-8") as f:
            for k in json.load(f):
                try:
                    out.add(int(k))
                except ValueError:
                    continue
    except (OSError, ValueError):
        pass
    return out'''
    new = '''def visited_maps_of():
    out = set()
    path = os.path.join(HERE, "out", "map_monsters_cache.json")
    try:
        with open(path, encoding="utf-8") as f:
            for k in json.load(f):
                try:
                    out.add(int(k))
                except ValueError:
                    continue
    except (OSError, ValueError):
        pass
    out |= load_visited()
    return out'''
    assert old in s, 'visited_maps_of block missing'
    s = s.replace(old, new, 1)

    # 进入资源段时：记录当前图、跳过已清完
    old2 = '''        ss = parse_ss(st)
        seen = visited_maps_of()
        seen.add(mid)'''
    new2 = '''        ss = parse_ss(st)
        mark_visited(mid)
        if not (st.get('allmobs') or []):
            mark_cleared(mid)
        cleared = load_cleared()
        seen = visited_maps_of()
        seen.add(mid)'''
    assert old2 in s, 'resource section head missing'
    s = s.replace(old2, new2, 1)

    old3 = '''        for m2 in seen:
            rr = resources_of(m2, ss)'''
    new3 = '''        for m2 in seen:
            if m2 in cleared and m2 != mid:
                continue
            rr = resources_of(m2, ss)'''
    assert old3 in s, 'resource loop missing'
    s = s.replace(old3, new3, 1)

    open(p, 'w', encoding='utf-8').write(s)
    print('live: visited/cleared separate')


def patch_admin():
    p = os.path.join(P, 'admin.py')
    s = open(p, encoding='utf-8').read()
    if 'cleared_maps' not in s:
        old = """    key = str(int(mid))"""
        new = """    # 同时记入「已清完」列表，资源段不再展示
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
    key = str(int(mid))"""
        assert old in s
        s = s.replace(old, new, 1)
        open(p, 'w', encoding='utf-8').write(s)
        print('admin: clear-map also marks cleared')


patch_live()
patch_admin()
