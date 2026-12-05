p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    loop = "--loop" in sys.argv
    while True:
        st = read_state()"""
new = """    loop = "--loop" in sys.argv
    _last_force = 0.0
    while True:
        # 自愈：结果文件超过 90 秒没更新，就远程触发一次强制刷新
        try:
            _age = time.time() - os.path.getmtime(os.path.join(IO, 'dsh_gear.txt'))
            if _age > 90 and time.time() - _last_force > 60:
                open(os.path.join(IO, 'force_refresh.flag'), 'w').write('1')
                _last_force = time.time()
        except Exception:
            pass
        st = read_state()"""
assert old in s, 'main loop head missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('live self-heals stalled calc')
