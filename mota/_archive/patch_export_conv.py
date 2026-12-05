import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# 1) export_data.py: 支持 --to 目录 + 固定 latest 名
p = os.path.join(P, 'export_data.py')
s = open(p, encoding='utf-8').read()
old = """    full = '--full' in sys.argv
    stamp = time.strftime('%Y%m%d-%H%M%S')
    tag = os.environ.get('COMPUTERNAME') or 'device'
    out = os.path.join(os.path.expanduser('~'), 'mota-data-%s-%s.zip' % (tag, stamp))"""
assert old in s, 'export args anchor'
new = """    full = '--full' in sys.argv
    stamp = time.strftime('%Y%m%d-%H%M%S')
    tag = os.environ.get('COMPUTERNAME') or 'device'
    dest = os.path.expanduser('~')
    if '--to' in sys.argv:
        i = sys.argv.index('--to')
        if i + 1 < len(sys.argv):
            dest = sys.argv[i + 1]
    try:
        os.makedirs(dest, exist_ok=True)
    except OSError:
        dest = os.path.expanduser('~')
    out = os.path.join(dest, 'mota-data-%s-%s.zip' % (tag, stamp))"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)

# 2) setup_device.py: 生成「导出数据.bat」
p2 = os.path.join(P, 'setup_device.py')
s2 = open(p2, encoding='utf-8').read()
old2 = """    print('已生成启动脚本：', bat)"""
assert old2 in s2, 'bat anchor'
new2 = """    print('已生成启动脚本：', bat)

    bat2 = os.path.join(game, '导出数据.bat')
    with open(bat2, 'w', encoding='gbk', errors='replace') as f:
        f.write('@echo off\\r\\n')
        f.write('cd /d "%s"\\r\\n' % HERE)
        f.write('"%s" export_data.py --to "%%~dp0mota-export"\\r\\n' % sys.executable)
        f.write('pause\\r\\n')
    print('已生成导出脚本：', bat2)"""
s2 = s2.replace(old2, new2, 1)
open(p2, 'w', encoding='utf-8', newline='\n').write(s2)
print('export convenience added')
