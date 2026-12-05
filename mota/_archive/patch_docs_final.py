import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:30])
            continue
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('CHANGELOG.md', [
    ('- 计算实例启动即隐藏（STARTUPINFO SW_HIDE）并把窗口移到屏幕外（-32000,-32000），彻底消除闪窗',
     '- 计算实例启动后隐藏窗口（SW_HIDE）；实测「启动即隐藏 / 移到屏幕外」会让 RGSS 卡死，已撤销'),
    ('- 撤销「隐藏输入法状态窗」改动（已确认闪窗与输入法无关）',
     '- 撤销「隐藏输入法状态窗」改动（已确认闪窗与输入法无关）\n- 阶段请求超时总预算 45 秒，超时走恢复并回退旧结果；阶段超时 15~20 秒'),
])

patch('TODO.md', [
    ('- ✅ 计算实例启动即隐藏 + 窗口移到屏幕外：闪窗问题定位为计算实例窗口，已解决',
     '- ✅ 计算实例窗口隐藏问题：结论是「启动即隐藏/移出屏幕」会让 RGSS 卡死，只能启动后再 SW_HIDE；闪窗只剩重启瞬间'),
])
