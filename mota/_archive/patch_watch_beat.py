import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print('skip', name)
        return
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('updated', name)


patch('gear_watch.py',
      """def log(msg):""",
      """BEAT = os.path.join(live.IO, 'watch_beat.txt')


def beat():
    try:
        open(BEAT, 'w').write('%.0f' % time.time())
    except OSError:
        pass


def log(msg):""")

patch('gear_watch.py',
      """        while True:""",
      """        while True:
            beat()""")
