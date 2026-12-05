import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

p = os.path.join(P, 'PORTABLE.md')
s = open(p, encoding='utf-8').read()
add = """
## 纯游戏回传（不改代码）

只要面板在跑，数据就写在本机，和改不改代码无关：

```
玩 → 双击游戏目录下「导出数据.bat」
  → 生成 mota-export\\mota-data-<设备名>-<时间>.zip
  → 把 zip 发回来即可
```

也可以手动指定输出目录：

```
python export_data.py --to "D:\\U盘\\mota"
```

## 我这边怎么用

```
解压 zip → 读 io/calc_cache.txt、io/dsh_gear.txt、panel/out/*.json
  → 合并进当前工作区的缓存/统计
  → 不需要新设备联网，也不需要 DSH
```
"""
if '纯游戏回传' not in s:
    open(p, 'w', encoding='utf-8').write(s + add)
    print('doc ok')

p2 = os.path.join(P, 'TODO.md')
s2 = open(p2, encoding='utf-8').read()
if '导出数据.bat' not in s2:
    open(p2, 'w', encoding='utf-8').write(s2 + '\n- ✅ export_data.py 支持 --to；setup_device 生成「导出数据.bat」（纯游戏也能回传）\n')
    print('todo ok')
