p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

for fname in ('dsh_mobcur.txt', 'dsh_mobexact.txt'):
    old = "    path = os.path.join(IO, '%s')\n    try:" % fname
    assert old in s, fname
    new = ("    path = os.path.join(IO, '%s')\n"
           "    try:\n"
           "        if time.time() - os.path.getmtime(path) > 60:\n"
           "            return []\n"
           "    except OSError:\n"
           "        return []\n"
           "    try:") % fname
    s = s.replace(old, new, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('stale exact files ignored')
