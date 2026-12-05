import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\GUIDE.md'
s = open(p, encoding='utf-8').read()

section = """
## 八、自检与回归

### 健康检查

```
python panel\\health.py
```

一次看清：进程（host/live/watch）、心跳、文件新鲜度、计算实例状态、缓存大小，
末尾会给 `OK: all checks passed` 或 `WARN: ...`。

### 回归验证

面板值和游戏对不上时，先记一条用例：

```
python panel\\regression.py add 92 4215 "血腥翼兽 普攻"
```

以后每次改动后跑：

```
python panel\\regression.py run
```

会对比当前面板值和记录的游戏值，输出偏差百分比；
地图或装备变了会提示 SKIP（上下文不同，不硬比）。

### 公式层（暂未启用）

```
现状：用样本训练近似公式来提速，验证不通过（top3 命中 22%~36%，目标 85%）
结论：继续用精确模拟；样本继续自动积累（out/train.jsonl）
```

"""

if '健康检查' not in s:
    s = s.rstrip() + '\n' + section
    open(p, 'w', encoding='utf-8').write(s)
    print('GUIDE updated')
else:
    print('already present')
