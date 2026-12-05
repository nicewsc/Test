p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\overlay.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """def main():
    if tk is None:
        print('缺少 tkinter')
        return 1"""
assert old in s, 'main anchor'
new = """def _single_instance():
    \"\"\"用命名互斥体保证只开一个窗口。\"\"\"
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.CreateMutexW(None, False, 'MotaOverlaySingleInstance')
        if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            return None
        return h
    except Exception:
        return True


def main():
    if tk is None:
        print('缺少 tkinter')
        return 1
    _mutex = _single_instance()
    if _mutex is None:
        return 0"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('single-instance guard added')
