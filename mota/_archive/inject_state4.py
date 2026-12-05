"""Inject state exporter v3: every field read defensively, failures recorded."""
import io
import os
import zlib

from rubymarshal.reader import Reader
from rubymarshal.writer import Writer

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
SCRIPTS = os.path.join(GAME, "Data", "Scripts.rxdata")
BACKUP = SCRIPTS + ".bak"
NEW_ID = 99990001

CODE = b'''module DshState
  PATH = 'dsh_state.json'
  ERR = 'dsh_state_error.txt'
  @tick = 0
  @errs = []
  def self.q
    '"'
  end
  def self.kv(k, v)
    q + k + q + ':' + v.to_s
  end
  def self.readf(label)
    begin
      yield
    rescue => e
      @errs.push(label + ':' + e.message.to_s)
      'ERR'
    end
  end
  def self.tick
    @tick = (@tick || 0) + 1
    return if (@tick % 20) != 0
    return if $game_map.nil? or $game_player.nil?
    @errs = []
    a = $game_actors[1]
    p = []
    p.push(kv('map', readf('map') { $game_map.map_id }))
    p.push(kv('x', readf('x') { $game_player.x }))
    p.push(kv('y', readf('y') { $game_player.y }))
    p.push(kv('hp', readf('hp') { a.hp }))
    p.push(kv('maxhp', readf('maxhp') { a.maxhp }))
    p.push(kv('sp', readf('sp') { a.sp }))
    p.push(kv('maxsp', readf('maxsp') { a.maxsp }))
    p.push(kv('atk', readf('atk') { a.str }))
    p.push(kv('defv', readf('def') { a.dex }))
    p.push(kv('level', readf('level') { a.level }))
    p.push(kv('gold', readf('gold') { $game_party.gold }))
    a.instance_variables.each do |v|
      val = a.instance_variable_get(v)
      next unless val.is_a?(Numeric)
      p.push(kv(v.to_s, val))
    end
    begin
      f = File.open(PATH, 'wb')
      f.write('{' + p.join(',') + '}')
      f.close
    rescue
    end
    if @errs.size > 0
      begin
        f2 = File.open(ERR, 'wb')
        f2.write(@errs.join(' | '))
        f2.close
      rescue
      end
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


def load_raw(path):
    raw = open(path, "rb").read()
    return raw, Reader(io.BytesIO(raw[2:])).read()


def dump(obj):
    out = io.BytesIO()
    out.write(b"\x04\x08")
    Writer(out).write(obj)
    return out.getvalue()


def main():
    if not os.path.exists(BACKUP):
        open(BACKUP, "wb").write(open(SCRIPTS, "rb").read())
    raw, obj = load_raw(BACKUP)
    obj = [e for e in obj if e[0] != NEW_ID]
    obj.insert(len(obj) - 1, [NEW_ID, b"DSH State Export", zlib.compress(CODE)])
    data = dump(obj)
    tmp = SCRIPTS + ".new"
    open(tmp, "wb").write(data)
    _, check = load_raw(tmp)
    assert len(check) == len(obj) and check[-2][0] == NEW_ID
    os.replace(tmp, SCRIPTS)
    print("injected", len(obj), "scripts")


if __name__ == "__main__":
    main()
