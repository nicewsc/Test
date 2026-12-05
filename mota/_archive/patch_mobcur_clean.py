p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 1) 去掉 _emit_current 里的 IPC 重算
start = s.find("        # 优先用游戏内真实求值（带猎手/光环，与地图红字一致）")
assert start != -1, 'ipc block start'
end = s.find("        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),", start)
assert end != -1, 'ipc block end'
s = s[:start] + s[end:]

# 2) 停用动态校准
s = s.replace("            _cal.update({str(k): v for k, v in _DYN_CAL.items()})", "            pass", 1)
s = s.replace("                    _cal3.update({str(k): v for k, v in _DYN_CAL.items()})", "                    pass", 1)
s = s.replace("        _DYN_CAL.clear()", "        _DYN_CAL.clear()\n        if False:", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('panel: no IPC recompute, dynamic calibration off')
