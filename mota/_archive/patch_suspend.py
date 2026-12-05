p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

helper = '''
SUSP_FLAG = os.path.join(IO, 'calc_suspended.flag')


def _nt(handle, name):
    try:
        import ctypes
        fn = getattr(ctypes.windll.ntdll, name)
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = ctypes.c_long
        return fn(ctypes.c_void_p(handle)) == 0
    except Exception:
        return False


def suspend():
    p = pid()
    if not p or os.path.exists(SUSP_FLAG):
        return False
    try:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x0800, False, p)  # PROCESS_SUSPEND_RESUME
        if not h:
            return False
        ok = _nt(h, 'NtSuspendProcess')
        ctypes.windll.kernel32.CloseHandle(h)
        if ok:
            open(SUSP_FLAG, 'w').write('1')
        return ok
    except Exception:
        return False


def resume():
    if not os.path.exists(SUSP_FLAG):
        return
    p = pid()
    try:
        import ctypes
        if p:
            h = ctypes.windll.kernel32.OpenProcess(0x0800, False, p)
            if h:
                _nt(h, 'NtResumeProcess')
                ctypes.windll.kernel32.CloseHandle(h)
        os.remove(SUSP_FLAG)
    except Exception:
        pass

'''
anchor = 'def ensure():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """def ensure():
    p = pid()
    if p:"""
new = """def ensure():
    resume()
    p = pid()
    if p:"""
assert old in s, 'ensure head missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('suspend/resume added')

# watcher：空闲 30 秒挂起
p2 = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
t = open(p2, encoding='utf-8').read()
old2 = """                if time.time() - last_run > 120:
                    last_sig = None"""
new2 = """                if time.time() - last_run > 30:
                    try:
                        import calc_server
                        calc_server.suspend()
                    except Exception:
                        pass
                if time.time() - last_run > 120:
                    last_sig = None"""
assert old2 in t, 'watcher periodic block missing'
t = t.replace(old2, new2, 1)
open(p2, 'w', encoding='utf-8').write(t)
print('watcher suspends idle calc')
