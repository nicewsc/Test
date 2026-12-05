p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

s = s.replace("        raise SystemExit  # 动态校准已停用\n", "", 1)
s = s.replace("_cal.update({str(k): v for k, v in _DYN_CAL.items()})", "_cal.update({str(k): v for k, v in _DYN_CAL.items()})", 1)
# 之前被替换成 pass 的两处恢复
s = s.replace("            _cal = _json2.load(_cf).get('factors') or {}\n            pass",
              "            _cal = _json2.load(_cf).get('factors') or {}\n            _cal.update({str(k): v for k, v in _DYN_CAL.items()})", 1)
s = s.replace("                    _cal3 = _json3.load(_cf3).get('factors') or {}\n                    pass",
              "                    _cal3 = _json3.load(_cf3).get('factors') or {}\n                    _cal3.update({str(k): v for k, v in _DYN_CAL.items()})", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('dynamic calibration re-enabled')
