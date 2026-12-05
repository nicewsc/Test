import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()

old = """                if time.time() - last_run > 30:
                    try:
                        import calc_server
                        calc_server.suspend()
                    except Exception:
                        pass"""
new = """                if time.time() - last_run > 30 and not os.path.exists(
                        os.path.join(IO, 'calc.lock')):
                    try:
                        import calc_server
                        calc_server.suspend()
                    except Exception:
                        pass"""
assert old in s, 'suspend block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('suspend guarded by lock')

# 托管：启动时也保证 resume（避免上次挂起残留）
p2 = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
t = open(p2, encoding='utf-8').read()
if 'calc_server' not in t:
    old2 = """    log('host started')"""
    new2 = """    log('host started')
    try:
        import calc_server
        calc_server.resume()
    except Exception:
        pass"""
    assert old2 in t
    t = t.replace(old2, new2, 1)
    open(p2, 'w', encoding='utf-8').write(t)
    print('host resumes calc on start')
