p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\GUIDE.md'
s = open(p, encoding='utf-8').read()
if 'compat_check.py' not in s:
    block = """
### 版本兼容巡检

换新版本游戏后先跑：

```
python panel\\compat_check.py "新版本目录"
```

检查注入脚本、计算实例、状态字段、数据文件、IO 目录，末尾给 OK / WARN / FAIL。

### 装备效果查询

```
python panel\\equip_browser.py 护腕
python panel\\equip_browser.py --list
```

显示装备的数值系数（如 ×0.55）与触发条件。

"""
    anchor = '### 公式层（暂未启用）'
    assert anchor in s
    s = s.replace(anchor, block + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('guide updated')
else:
    print('already')
