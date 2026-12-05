p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    procs = []
    last_seen = 0.0
    try:
        while True:
            if game_running():"""
assert old in s, 'loop anchor'
new = """    procs = []
    last_seen = 0.0
    play_only = os.path.join(HOTKEY_IO, 'play_only.flag')
    try:
        while True:
            if os.path.exists(play_only):
                if procs:
                    stop_children(procs)
                    stop_calc()
                    procs = []
                    log('play_only: children stopped')
                time.sleep(3)
                continue
            if game_running():"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('play_only mode added to helper host')
