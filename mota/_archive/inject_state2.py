"""Safely inject a state-export script into Scripts.rxdata (byte-identical roundtrip verified)."""
import io
import os
import sys
import zlib

from rubymarshal.reader import Reader
from rubymarshal.writer import Writer

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
SCRIPTS = os.path.join(GAME, "Data", "Scripts.rxdata")
BACKUP = SCRIPTS + ".bak"

CODE = b'''module DshState
  PATH = 'dsh_state.json'
  @tick = 0
  def self.q
    '"'
  end
  def self.kv(k, v)
    q + k + q + ':' + v.to_s
  end
  def self.tick
    begin
    @tick = (@tick || 0) + 1
    return if (@tick % 20) != 0
    return if $game_map.nil? or $game_player.nil?
    a = $game_actors[1]
    p = []
    p.push(kv('map', $game_map.map_id))
    p.push(kv('x', $game_player.x))
    p.push(kv('y', $game_player.y))
    p.push(kv('hp', a.hp))
    p.push(kv('maxhp', a.maxhp))
    p.push(kv('sp', a.sp))
    p.push(kv('maxsp', a.maxsp))
    p.push(kv('atk', a.atk))
    p.push(kv('def', a.send(:def)))
    p.push(kv('level', a.level))
    p.push(kv('gold', $game_party.gold))
    p.push(kv('steps', $game_party.steps))
    begin
      f = File.open(PATH, 'wb')
      f.write('{' + p.join(',') + '}')
      f.close
    rescue
    end
    rescue
    end
  end
end
class Scene_Map
  alias dsh_state_update update
  def update
    dsh_state_update
    DshState.tick
  end
end
'''

NEW_ID = 99990001


def load_raw(path):
    raw = open(path, "rb").read()
    obj = Reader(io.BytesIO(raw[2:])).read()
    return raw, obj


def dump(obj):
    out = io.BytesIO()
    out.write(b"\x04\x08")
    Writer(out).write(obj)
    return out.getvalue()


def main():
    if not os.path.exists(BACKUP):
        open(BACKUP, "wb").write(open(SCRIPTS, "rb").read())
        print("backup created")
    raw, obj = load_raw(SCRIPTS)
    if dump(obj) != raw:
        print("ERROR: roundtrip mismatch, abort")
        return
    if any(e[0] == NEW_ID for e in obj):
        print("already injected")
        return
    obj.insert(len(obj) - 1, [NEW_ID, b"DSH State Export", zlib.compress(CODE)])
    data = dump(obj)
    tmp = SCRIPTS + ".new"
    open(tmp, "wb").write(data)
    _, check = load_raw(tmp)
    if len(check) != len(obj) or check[-2][0] != NEW_ID:
        print("ERROR: verification failed")
        return
    os.replace(tmp, SCRIPTS)
    print("injected ok, scripts:", len(obj), "size:", len(data))


if __name__ == "__main__":
    main()
