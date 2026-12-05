import sys, zlib
arc = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
sys.path.insert(0, arc)
import inject_state5 as m

import os
calc = os.path.join(os.environ.get('DSH_CALC_DIR') or r'C:\Users\wsc\Desktop\never-revive-calc',
                    'Data', 'Scripts.rxdata')
src = open(arc + r'\calc_main3.rb.txt', encoding='utf-8').read().encode('utf-8')
_, obj = m.load_raw(calc)
obj = [e for e in obj if e[1] != b'CALC']
obj.insert(len(obj) - 1, [99990002, b'CALC', zlib.compress(src)])
open(calc, 'wb').write(m.dump(obj))
print('written')
