import os
import sys
import zlib

ARC = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
sys.path.insert(0, ARC)
import inject_state5 as m  # noqa: E402

MAIN = r'C:\Users\wsc\Desktop\MagicTower\Data\Scripts.rxdata'
CALC = r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Data\Scripts.rxdata'
SRC = os.path.join(ARC, 'calc_server2.rb.txt')

_, obj = m.load_raw(MAIN)
obj = [e for e in obj if e[1] != b'CALC']

SENT = 'self.edamage=9999999999999'
GUARD = ('@mfight && @mfight.any? { |x| x.to_i > 0 && '
         '$data_skills[x.to_i] && $data_skills[x.to_i].scope == 1 && '
         '$data_skills[x.to_i].power.to_i > 0 }')

p115 = p117 = 0
for e in obj:
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue

    # 117：跳过不存在的事件
    old117 = 'next if @evlist[q]==0 || @evlist[q]==nil'
    if old117 in code:
        new117 = (old117 + '\n        next if $game_map.events[@evlist[q]].nil?')
        n = code.count(old117)
        code = code.replace(old117, new117)
        p117 += n

    if SENT in code:
        lines = code.splitlines()
        out = []
        i = 0
        while i < len(lines):
            ln = lines[i]
            if SENT in ln and i > 0:
                j = i - 1
                while j >= 0 and lines[j].strip() == '':
                    j -= 1
                if j >= 0 and lines[j].strip().startswith('else'):
                    indent = ln[:len(ln) - len(ln.lstrip())]
                    out.append(indent + 'if ' + GUARD)
                    out.append(indent + '  self.edamage=0')
                    out.append(indent + '  @eatimes[q]=1')
                    out.append(indent + 'else')
                    out.append(indent + '  ' + ln.strip())
                    k = i + 1
                    while k < len(lines) and k <= i + 4:
                        s2 = lines[k]
                        if s2.strip() in ('@nowin=1', 'battle_end', 'return'):
                            out.append(indent + '  ' + s2.strip())
                            k += 1
                        else:
                            break
                    out.append(indent + 'end')
                    i = k
                    p115 += 1
                    continue
            out.append(ln)
            i += 1
        code = '\n'.join(out)

    e[2] = zlib.compress(code.encode('utf-8'))

code = open(SRC, encoding='utf-8').read().encode('utf-8')
obj.insert(len(obj) - 1, [99990002, b'CALC', zlib.compress(code)])
with open(CALC, 'wb') as f:
    f.write(m.dump(obj))
print('rebuilt: skill-continue=%d evlist-skip=%d' % (p115, p117))
