p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """def resume():
    if not os.path.exists(SUSP_FLAG):
        return
    p = pid()"""
new = """def resume():
    p = pid()"""
assert old in s, 'resume guard missing'
s = s.replace(old, new, 1)

old2 = """        os.remove(SUSP_FLAG)
    except Exception:
        pass"""
new2 = """        if os.path.exists(SUSP_FLAG):
            os.remove(SUSP_FLAG)
    except Exception:
        pass"""
assert old2 in s, 'resume remove missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('resume always attempts')
