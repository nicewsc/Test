p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = 'def read_state('
assert anchor in s

helper = '''def ensure_cmd_token():
    """为游戏内指令通道生成/读取令牌文件。"""
    path = os.path.join(IO, 'dsh_cmd_token.txt')
    try:
        if os.path.exists(path):
            with open(path, encoding='ascii', errors='replace') as f:
                tok = f.read().strip()
            if tok:
                return tok
        tok = '%032x' % int.from_bytes(os.urandom(16), 'big')
        with open(path, 'w', encoding='ascii') as f:
            f.write(tok)
        return tok
    except OSError:
        return ''


'''
if 'def ensure_cmd_token' not in s:
    s = s.replace(anchor, helper + anchor, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('token helper added to live.py')
