p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """    try:
        time.sleep(1.2)
        _park_behind(p.pid)"""
new = """    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x0200 | 0x0100, False, p.pid)  # SET_QUOTA | SET_INFORMATION
        if h:
            k32.SetPriorityClass(h, 0x4000)  # BELOW_NORMAL_PRIORITY_CLASS
            try:
                n = k32.GetActiveProcessorCount(0) or 1
                if n > 1:
                    k32.SetProcessAffinityMask(h, 1 << (n - 1))
            except Exception:
                pass
            k32.CloseHandle(h)
    except Exception:
        pass
    try:
        time.sleep(1.2)
        _park_behind(p.pid)"""
assert old in s, 'start park block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc low priority + separate core')
