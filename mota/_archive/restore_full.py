import zipfile

CUR = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
ZIP = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_backup\snapshot-20261124-204901.zip'

z = zipfile.ZipFile(ZIP)
snap = z.read('panel/gear_calc.py')
open(CUR, 'wb').write(snap)
print('restored gear_calc.py from snapshot, bytes', len(snap))
