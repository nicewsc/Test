import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

helper = '''
CACHE_SCHEMA = 'V3'
CACHE_MAX_BYTES = 4 * 1024 * 1024


def _cache_guard():
    """缓存自愈：坏行过多 / schema 不符 / 过大时清理（先备份）。"""
    path = os.path.join(IO, 'calc_cache.txt')
    if not os.path.exists(path):
        return
    try:
        size = os.path.getsize(path)
        good, bad = [], 0
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.rstrip('\\n')
                if not line:
                    continue
                parts = line.split('|')
                if len(parts) >= 8 and parts[0] == CACHE_SCHEMA and parts[-1].strip().lstrip('-').isdigit():
                    good.append(line)
                else:
                    bad += 1
        total = len(good) + bad
        need = (bad > max(50, total // 10)) or size > CACHE_MAX_BYTES
        if need:
            try:
                os.replace(path, path + '.bak')
            except OSError:
                pass
            with open(path, 'w', encoding='utf-8') as f:
                f.write('\\n'.join(good[-20000:]))
            _log('cache guard: kept %d, dropped %d (size %.1fMB)'
                 % (len(good), bad, size / 1048576.0))
    except OSError:
        pass

'''
anchor = 'def start():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """def start():
    stop()
    os.makedirs(IO, exist_ok=True)"""
new = """def start():
    stop()
    os.makedirs(IO, exist_ok=True)
    try:
        _cache_guard()
    except Exception:
        pass"""
assert old in s, 'start head missing'
s = s.replace(old, new, 1)

if 'def _log(' not in s:
    s = s.replace('CACHE_SCHEMA =', '''def _log(msg):
    try:
        with open(os.path.join(IO, 'calc_log.txt'), 'a', encoding='utf-8') as f:
            f.write(str(msg) + '\\n')
    except OSError:
        pass


CACHE_SCHEMA =''', 1)

open(p, 'w', encoding='utf-8').write(s)
print('cache guard added')
