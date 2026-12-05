p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\GUIDE.md'
s = open(p, encoding='utf-8').read()
if 'restore.py' not in s:
    block = """
### 备份与恢复

```
python panel\\backup.py     手动备份一份
python panel\\restore.py    列出所有快照
python panel\\restore.py snapshot-20261123-134054.zip   恢复
```

看门狗每天自动备份一次（保留 10 份，位于 mota/_backup/）。
恢复前会自动再做一份安全备份。

"""
    anchor = '### 公式层（暂未启用）'
    if anchor in s:
        s = s.replace(anchor, block + anchor, 1)
    else:
        s = s.rstrip() + '\n' + block
    open(p, 'w', encoding='utf-8').write(s)
    print('guide updated')
else:
    print('already')
