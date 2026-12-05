import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
IO = r'C:\Users\wsc\Desktop\MagicTower\helper\io'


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


# 1) admin: lock-first 开关
patch('admin.py', [
    ("FORCE = os.path.join(IO, 'force_refresh.flag')",
     "FORCE = os.path.join(IO, 'force_refresh.flag')\nLOCKFIRST = os.path.join(IO, 'lock_first.flag')"),
    ("""def main():""",
     """def lock_first(action='toggle'):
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


def main():"""),
    ("""    elif cmd == 'clear-cache':
        clear_cache()""",
     """    elif cmd == 'clear-cache':
        clear_cache()
    elif cmd == 'lock-first':
        lock_first(sys.argv[2] if len(sys.argv) > 2 else 'toggle')"""),
])

# 2) gear_calc: 读取锁并限制组合
patch('gear_calc.py', [
    ("""def build_combos(st):""",
     """LOCKFIRST = os.path.join(IO, 'lock_first.flag')


def first_locked():
    return os.path.exists(LOCKFIRST)


def build_combos(st):"""),
    ("""    if slots == 2:
        for a in items:
            for b in items:
                if a == b and a != 0:
                    continue
                if a > b:
                    continue
                combos.append([a, b])""",
     """    if slots == 2:
        if first_locked():
            a0 = cur[0] if cur else 0
            for b in items:
                if b == a0 and b != 0:
                    continue
                combos.append([a0, b])
        else:
            for a in items:
                for b in items:
                    if a == b and a != 0:
                        continue
                    if a > b:
                        continue
                    combos.append([a, b])"""),
    ("""                for slot in range(len(cur_ids)):""",
     """                _slots_iter = range(len(cur_ids))
                if first_locked():
                    _slots_iter = range(1, len(cur_ids))
                for slot in _slots_iter:"""),
])

# 3) live: G 行显示（锁定）
patch('live.py', [
    ('''    return (1, "最优: " + _label, str(d), "", ci_for(st, d), tag)''',
     '''    _lock = ""
    try:
        if os.path.exists(os.path.join(IO, "lock_first.flag")):
            _lock = "（锁定）"
    except Exception:
        pass
    return (1, "最优" + _lock + ": " + _label, str(d), "", ci_for(st, d), tag)'''),
])

print('lock-first implemented')
