p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\deploy.py'
s = open(p, encoding='utf-8').read()

old = """DEFAULT_GAME = r'C:\\Users\\wsc\\Desktop\\MagicTower'
CALC_DIR = os.environ.get('DSH_CALC_DIR') or r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\calc'
IO_DIR = os.environ.get('DSH_IO_DIR') or r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io'"""
assert old in s, 'deploy anchors'
new = """import paths
DEFAULT_GAME = paths.game_dir()
CALC_DIR = paths.calc_dir()
IO_DIR = paths.io_dir()"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('deploy defaults now config-driven')
