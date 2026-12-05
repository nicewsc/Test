p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """CHILDREN = [
    ['live.py', '--loop'],
    ['gear_watch.py'],
]"""
assert old in s, 'children anchor'
new = """CHILDREN = [
    ['live.py', '--loop'],
    ['gear_watch.py'],
    ['overlay.py'],
]"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('overlay added to managed children')
