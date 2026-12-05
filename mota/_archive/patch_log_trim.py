p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """def ensure():
    resume()"""
new = """LOG_MAX = 512 * 1024


def _trim_log():
    \"\"\"计算日志超过 512KB 时只保留后半段。\"\"\"
    path = os.path.join(IO, 'calc_log.txt')
    try:
        if os.path.getsize(path) <= LOG_MAX:
            return
        with open(path, 'rb') as f:
            f.seek(-LOG_MAX // 2, os.SEEK_END)
            data = f.read()
        idx = data.find(b'\\n')
        if idx >= 0:
            data = data[idx + 1:]
        with open(path, 'wb') as f:
            f.write(data)
    except OSError:
        pass


def ensure():
    _trim_log()
    resume()"""
assert old in s
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('log trim added')
