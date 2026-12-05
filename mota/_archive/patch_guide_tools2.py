p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\GUIDE.md'
s = open(p, encoding='utf-8').read()
if 'health.py' in s:
    print('already present')
else:
    section = """
## 八、自检与回归

### 健康检查

```
python panel\\health.py
```

一次看清：进程、心跳、文件新鲜度、计算实例状态、缓存大小，
末尾给 `OK: all checks passed` 或 `WARN: ...`。

### 回归验证

记录一条「面板值 vs 游戏值」：

```
python panel\\regression.py add 92 4215 "血腥翼兽 普攻"
```

以后改完跑：

```
python panel\\regression.py run
```

会对比当前面板值和记录值，输出偏差百分比；地图/装备变了会 SKIP。

### 公式层（暂未启用）

```
验证不通过：统一评估下 top3 命中 22%~36%（目标 85%）
结论：继续用精确模拟；样本继续自动积累
```
"""
    s = s.rstrip() + '\n' + section
    open(p, 'w', encoding='utf-8').write(s)
    print('GUIDE appended')
