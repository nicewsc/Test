p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helper = '''
STATE = os.path.join(GAME, 'dsh_state.json')
WORLD = os.path.join(IO, 'dsh_world.bin')


def _wait_world(timeout=3.0):
    """等世界快照追上状态文件，避免用旧快照计算。"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            st_age = os.path.getmtime(STATE)
            wd_age = os.path.getmtime(WORLD)
        except OSError:
            return
        if wd_age >= st_age - 0.5:
            return
        time.sleep(0.1)

'''
anchor = 'def _refresh_locked('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """    st = live.read_state()
    if not st:
        return []"""
new = """    st = live.read_state()
    if not st:
        return []
    _wait_world()"""
assert old in s, 'refresh head missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('world freshness wait added')
