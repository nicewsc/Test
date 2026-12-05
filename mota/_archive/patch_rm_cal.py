import re

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 删掉「地图红字比例缩放」块
start = s.find("            # 用地图红字 / 模型值 的比例校正推荐显示（光环等外部加成）")
if start != -1:
    end = s.find("            # 实测校准系数", start)
    if end != -1:
        s = s[:start] + s[end:]

# 删掉两个「实测校准系数」块（含 json 读取 + 应用）
pattern = re.compile(r"\n(?:\s*)# 实测校准系数\n(?:\s*)try:\n.*?\n(?:\s*)except Exception:\n(?:\s*)pass\n", re.S)
s, n = pattern.subn("\n", s)
print('removed calibration blocks:', n)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
