import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:40])
            continue
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


# live: 当前图无怪 → 删除缓存记录
patch('live.py', [
    ("""    for p2, eid2 in mons.items():
        if p2 not in got:
            found.append((-1, p2, eid2, None))""",
     """    for p2, eid2 in mons.items():
        if p2 not in got:
            found.append((-1, p2, eid2, None))
    if not mons and not (st.get('allmobs') or []):
        drop_cache(mid)"""),
])

# 添加 drop_cache 函数
p = os.path.join(P, 'live.py')
s = open(p, encoding='utf-8').read()
if 'def drop_cache(' not in s:
    helper = '''
def drop_cache(mid):
    """当前地图没有怪了：把它从已走过缓存里删掉。"""
    try:
        path = os.path.join(HERE, "out", "map_monsters_cache.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if str(mid) in data:
            del data[str(mid)]
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, path)
    except Exception:
        pass

'''
    anchor = 'def visited_maps_of():'
    assert anchor in s
    s = s.replace(anchor, helper + '\n' + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('drop_cache added')
