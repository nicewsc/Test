import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()

helper = '''
PID_FILE = os.path.join(HERE, 'helper_children.json')


def _kill_pid(pid):
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x0001, False, int(pid))
        if h:
            ctypes.windll.kernel32.TerminateProcess(h, 1)
            ctypes.windll.kernel32.CloseHandle(h)
    except Exception:
        pass


def kill_orphans():
    import json
    try:
        pids = json.load(open(PID_FILE, encoding='utf-8')) or []
    except Exception:
        return
    for pid in pids:
        _kill_pid(pid)
    try:
        os.remove(PID_FILE)
    except OSError:
        pass


def save_children(procs):
    import json
    try:
        json.dump([p.pid for p in procs], open(PID_FILE, 'w', encoding='utf-8'))
    except Exception:
        pass

'''
anchor = 'def start_children():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """    import threading
    threading.Thread(target=ime_thread, daemon=True).start()"""
new = """    import threading
    threading.Thread(target=ime_thread, daemon=True).start()
    kill_orphans()"""
assert old in s
s = s.replace(old, new, 1)

old2 = """            procs.append(p)"""
new2 = """            procs.append(p)
            save_children(procs)"""
assert old2 in s
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('orphan cleanup added')
