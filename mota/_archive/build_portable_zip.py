import os
import zipfile

ROOT = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota'
PANEL = os.path.join(ROOT, 'panel')
ARCH = os.path.join(ROOT, '_archive')
OUT = r'C:\Users\wsc\Desktop\mota-panel-portable.zip'

panel_keep = []
for name in sorted(os.listdir(PANEL)):
    p = os.path.join(PANEL, name)
    if not os.path.isfile(p):
        continue
    if name.endswith(('.py', '.md')):
        if name in ('config.json',):
            continue
        panel_keep.append((p, 'panel/' + name))

# out 下的小 json
for name in sorted(os.listdir(os.path.join(PANEL, 'out'))):
    p = os.path.join(PANEL, 'out', name)
    if os.path.isfile(p) and name.endswith('.json') and os.path.getsize(p) < 3 * 1024 * 1024:
        panel_keep.append((p, 'panel/out/' + name))

arch_keep = []
for name in ('inject_state5.py', 'rebuild_calc_scripts.py', 'install_calc3.py',
             'calc_server2.rb.txt'):
    p = os.path.join(ARCH, name)
    if os.path.exists(p):
        arch_keep.append((p, '_archive/' + name))

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zf:
    for src, arc in panel_keep + arch_keep:
        zf.write(src, arc)
    # 配置样例
    sample = ('{\n'
              '  "game_dir": "D:\\\\Games\\\\MagicTower",\n'
              '  "io_dir": "D:\\\\Games\\\\MagicTower\\\\helper\\\\io",\n'
              '  "calc_dir": "D:\\\\Games\\\\MagicTower\\\\helper\\\\calc",\n'
              '  "data_dir": "D:\\\\Games\\\\MagicTower\\\\helper\\\\io"\n'
              '}\n')
    zf.writestr('panel/config.example.json', sample)
    zf.writestr('使用说明.txt',
                '1. 装 Python 3（勾选 tcl/tk）\n'
                '2. 把 panel 和 _archive 放到游戏目录旁边\n'
                '3. 进 panel 目录执行：python setup_device.py "游戏目录"\n'
                '4. 双击游戏目录下「启动面板.bat」\n'
                '5. 玩完双击「导出数据.bat」，把 mota-export 里的 zip 发回来\n')

size = os.path.getsize(OUT) / 1024.0 / 1024.0
print('zip:', OUT, '%.1f MB' % size)
print('files:', len(panel_keep) + len(arch_keep) + 2)
