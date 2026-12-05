p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = "        _adv = []\n        if _charge_ids and rows:"
new = "        _adv = []\n        if os.environ.get('DSH_CHARGE_ADV') == '1' and _charge_ids and rows:"
assert old in s, 'charge gate anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge advice disabled by default (opt-in via DSH_CHARGE_ADV=1)')
