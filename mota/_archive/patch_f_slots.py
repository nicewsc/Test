p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            pairs = []
            for i in range(10):
                for j in range(i + 1, 10):"""
new = """            pairs = []
            try:
                _sk = int(os.environ.get('DSH_SKILL_SLOTS', '2'))
            except ValueError:
                _sk = 2
            for i in range(max(1, min(_sk, 10))):
                for j in range(i + 1, max(1, min(_sk, 10))):"""
assert old in s, 'F pairs loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('F pairs limited to real skill slots')
