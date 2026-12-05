p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 停用动态校准：不再把 DYN_CAL 合并进系数
s = s.replace("_cal.update({str(k): v for k, v in _DYN_CAL.items()})", "pass", 1)
s = s.replace("_cal3.update({str(k): v for k, v in _DYN_CAL.items()})", "pass", 1)

# 不再计算 DYN_CAL（保留代码但跳过）
s = s.replace("        _DYN_CAL.clear()", "        _DYN_CAL.clear()\n        raise SystemExit  # 动态校准已停用", 1)
s = s.replace("    except Exception:\n        pass\n\n    # 普攻打不动的怪", "    except BaseException:\n        pass\n\n    # 普攻打不动的怪", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('dynamic calibration disabled')
