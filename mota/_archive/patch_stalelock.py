p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 死进程锁自动清理
helper = '''
def _pid_alive(pid):
    try:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    except Exception:
        try:
            os.kill(int(pid), 0)
            return True
        except Exception:
            return False

'''
anchor = 'def acquire_lock('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(LOCK) > timeout:
                    os.remove(LOCK)
                    continue
            except OSError:
                pass"""
new = """        except FileExistsError:
            try:
                owner = open(LOCK, 'r', encoding='ascii', errors='replace').read().strip()
                if owner and not _pid_alive(owner):
                    os.remove(LOCK)
                    continue
            except OSError:
                pass
            try:
                if time.time() - os.path.getmtime(LOCK) > timeout:
                    os.remove(LOCK)
                    continue
            except OSError:
                pass"""
assert old in s, 'lock block missing'
s = s.replace(old, new, 1)

# 2) 关闭快速路径，保证每次都是完整枚举
old2 = """    quick = {}
    if not _loadout_changed:
        try:
            quick = quick_check(st, events, cur, slots, 15.0)
        except Exception:
            quick = {}"""
new2 = """    quick = {}
    if False and not _loadout_changed:
        try:
            quick = quick_check(st, events, cur, slots, 15.0)
        except Exception:
            quick = {}"""
assert old2 in s, 'quick block missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('stale lock cleanup + quick path disabled')
