import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print('skip', name)
        return
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('updated', name)


patch('compat_check.py',
      "    for name in ('calc_req.txt', 'calc_resp.txt', 'calc_cache.txt'):",
      "    for name in ('calc_req.txt', 'calc_cache.txt'):")

patch('GUIDE.md',
      ('### 公式层（暂未启用）', """### 版本兼容巡检

换新版本游戏后先跑：

```
python panel\\compat_check.py "新版本目录"
```

检查注入脚本、计算实例、状态字段、数据文件、IO 目录；
末尾给 OK / WARN / FAIL 结论。

### 装备效果查询

```
python panel\\equip_browser.py 护腕
python panel\\equip_browser.py --list
```

显示装备的数值系数（如 ×0.55）和触发条件。

### 公式层（暂未启用）"""))
