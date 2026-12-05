p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """              "Where-Object { $_.CommandLine -match 'live\\\\.py|gear_watch\\\\.py' } | \""""
assert old in s, 'cleanup anchor'
new = """              "Where-Object { $_.CommandLine -match 'live\\\\.py|gear_watch\\\\.py|overlay\\\\.py' } | \""""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('stale cleanup includes overlay')
