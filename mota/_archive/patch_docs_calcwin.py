import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        assert old in s, (name, old[:40])
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('CHANGELOG.md', [
    ('- 托管自动隐藏输入法状态窗（QQPinyinStatusWndTSF 等），避免透明小框闪烁',
     '- 计算实例启动即隐藏（STARTUPINFO SW_HIDE）并把窗口移到屏幕外（-32000,-32000），彻底消除闪窗\n- 撤销「隐藏输入法状态窗」改动（已确认闪窗与输入法无关）'),
])

patch('TODO.md', [
    ('- ✅ 托管自动隐藏输入法状态窗（透明小框 = QQPinyinStatusWndTSF），并清理重复子进程',
     '- ✅ 计算实例启动即隐藏 + 窗口移到屏幕外：闪窗问题定位为计算实例窗口，已解决\n- ✅ 托管清理重复子进程（pid 文件记录）'),
])
