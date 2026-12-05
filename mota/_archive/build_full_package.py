import os
import shutil
import zipfile

GAME = r'C:\Users\wsc\Desktop\MagicTower'
TOOL = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota'
STAGE = r'C:\Users\wsc\mota-pkg'
ZIP = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota-full.zip'

SKIP_GAME = {'helper'}
SKIP_FILES = {'dsh_job.txt', 'dsh_next.txt', 'dsh_opt_beat.txt', 'dsh_panel_error.txt',
              'dsh_state.json', 'dsh_cmd.txt', 'dsh_cmd_token.txt'}

if os.path.exists(STAGE):
    shutil.rmtree(STAGE)
os.makedirs(os.path.join(STAGE, 'Games', 'MagicTower', 'helper', 'io'))
os.makedirs(os.path.join(STAGE, 'tool'))

dst_game = os.path.join(STAGE, 'Games', 'MagicTower')
for name in os.listdir(GAME):
    if name in SKIP_GAME or name in SKIP_FILES:
        continue
    src = os.path.join(GAME, name)
    dst = os.path.join(dst_game, name)
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)

# 预置缓存
cache_txt = os.path.join(GAME, 'helper', 'io', 'calc_cache.txt')
if os.path.exists(cache_txt):
    shutil.copy2(cache_txt, os.path.join(dst_game, 'helper', 'io', 'calc_cache.txt'))

dst_panel = os.path.join(STAGE, 'tool', 'panel')
os.makedirs(dst_panel)
for name in os.listdir(os.path.join(TOOL, 'panel')):
    src = os.path.join(TOOL, 'panel', name)
    dst = os.path.join(dst_panel, name)
    if os.path.isdir(src):
        if name in ('__pycache__',):
            continue
        shutil.copytree(src, dst)
        continue
    if name.endswith('.log') or name == 'config.json':
        continue
    shutil.copy2(src, dst)

# 数据库与训练集（可选大文件）
for name in ('calc_cache.db', 'train.jsonl'):
    src = os.path.join(TOOL, 'panel', 'out', name)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(dst_panel, 'out', name))

dst_arch = os.path.join(STAGE, 'tool', '_archive')
os.makedirs(dst_arch)
for name in ('inject_state5.py', 'rebuild_calc_scripts.py', 'install_calc3.py',
             'calc_server2.rb.txt'):
    shutil.copy2(os.path.join(TOOL, '_archive', name), os.path.join(dst_arch, name))

bat = '\r\n'.join([
    '@echo off',
    'chcp 65001 >nul',
    'echo === 安装面板到游戏目录 ===',
    'set PY=',
    'where python >nul 2>nul && set PY=python',
    'if "%PY%"=="" (',
    '  echo 没有找到 python，请先安装 Python 3 并勾选 tcl/tk',
    '  pause',
    '  exit /b 1',
    ')',
    '"%PY%" "%~dp0tool\\panel\\setup_device.py" "%~dp0Games\\MagicTower"',
    'if errorlevel 1 (',
    '  echo 安装失败，请确认游戏已关闭',
    '  pause',
    '  exit /b 1',
    ')',
    'echo.',
    'echo 完成！双击 Games\\MagicTower\\启动面板.bat 开始使用。',
    'pause',
])
with open(os.path.join(STAGE, '安装.bat'), 'w', encoding='gbk') as f:
    f.write(bat)

readme = '\r\n'.join([
    '# 使用说明',
    '',
    '## 一、准备',
    '- 新电脑需要安装 Python 3（安装时勾选 tcl/tk，面板窗口需要）',
    '- 把整个包解压到任意目录，例如 D:\\mota-full',
    '',
    '## 二、安装（只需一次，游戏关闭时）',
    '1. 双击根目录的「安装.bat」',
    '2. 它会：写配置 → 注入脚本 → 重建计算实例 → 生成启动脚本',
    '',
    '## 三、日常使用',
    '1. 双击 Games\\MagicTower\\启动面板.bat',
    '2. 打开 Games\\MagicTower\\Game.exe，读档',
    '3. 面板会自动出现，并随游戏启停',
    '',
    '## 四、导出数据',
    '玩完后双击 Games\\MagicTower\\导出数据.bat',
    '生成 mota-export\\mota-data-*.zip，把 zip 发回即可',
    '',
    '## 已包含',
    '- 游戏本体（Data 已注入）与存档',
    '- 伤害缓存（calc_cache.txt / calc_cache.db / train.jsonl）',
])
with open(os.path.join(STAGE, '使用说明.txt'), 'w', encoding='utf-8') as f:
    f.write(readme)

print('zip...')
if os.path.exists(ZIP):
    os.remove(ZIP)
with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
    for root, dirs, files in os.walk(STAGE):
        for fn in files:
            p = os.path.join(root, fn)
            zf.write(p, os.path.relpath(p, STAGE))
print('DONE', ZIP, round(os.path.getsize(ZIP) / 1024 / 1024, 1), 'MB')
