import zipfile

CUR = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
ZIP = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_backup\snapshot-20261124-204901.zip'

z = zipfile.ZipFile(ZIP)
snap = z.read('panel/gear_calc.py').decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
cur = open(CUR, 'rb').read().decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

C_START = '    # 阶段 C：带最优技能再枚举装备'
D_START = '    # 阶段 D：装备前 5 × 技能前 5 交叉验证'

s_c = snap.index(C_START)
s_d = snap.index(D_START)
snap_c = snap[s_c:s_d]

c_c = cur.index(C_START)
c_d = cur.index(D_START)

fixed = cur[:c_c] + snap_c + cur[c_d:]
open(CUR, 'wb').write(fixed.encode('utf-8', 'surrogateescape'))
print('phase C restored from snapshot, len', len(fixed))
