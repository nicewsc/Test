"""Inject a tiny RGSS script that exports live game state to dsh_state.json."""
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm
from rubymarshal.writer import Writer
import io

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
SCRIPTS = os.path.join(GAME, "Data", "Scripts.rxdata")

CODE = b'''
# DSH state exporter (read-only)
module DshState
  PATH = "dsh_state.json"
  @tick = 0

  def self.esc(s)
    s = s.to_s
    s = s.gsub("\\\\", "\\\\\\\\")
    s.gsub("\\"", "\\\\\\"")
  end

  def self.tick
    @tick = (@tick || 0) + 1
    return unless (@tick % 20) == 0
    return if $game_map.nil? || $game_player.nil?
    a = $game_actors[1]
    s = ""
    s << "{\\"map\\":" << $game_map.map_id.to_s
    s << ",\\"x\\":" << $game_player.x.to_s
    s << ",\\"y\\":" << $game_player.y.to_s
    s << ",\\"hp\\":" << a.hp.to_s
    s << ",\\"maxhp\\":" << a.maxhp.to_s
    s << ",\\"sp\\":" << a.sp.to_s
    s << ",\\"maxsp\\":" << a.maxsp.to_s
    s << ",\\"atk\\":" << a.atk.to_s
    s << ",\\"def\\":" << a.def.to_s
    s << ",\\"level\\":" << a.level.to_s
    s << ",\\"gold\\":" << $game_party.gold.to_s
    s << ",\\"items\\":{"
    first = true
    for i in 1...$data_items.size
      it = $data_items[i]
      next if it.nil?
      n = $game_party.item_number(i)
      next if n <= 0
      s << "," unless first
      first = false
      s << "\\"" << i.to_s << "\\":{\\"name\\":\\"" << esc(it.name) << "\\",\\"n\\":" << n.to_s << "}"
    end
    s << "}"
    s << "}"
    begin
      f = File.open(PATH, "wb")
      f.write(s)
      f.close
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

def main():
    data = rm.load(SCRIPTS)
    ids = [e[0] for e in data]
    if any(str(e[1]).find("DSH state") >= 0 for e in data):
        print("already injected")
        return
    entry = [99990001, b"DSH State Export", zlib.compress(CODE)]
    data.insert(len(data) - 1, entry)  # before Main
    buf = io.BytesIO()
    buf.write(b"\x04\x08")
    Writer(buf).write(data)
    tmp = SCRIPTS + ".new"
    open(tmp, "wb").write(buf.getvalue())
    check = rm.load(tmp)
    print("reload ok", len(check), check[-2][0])
    os.replace(tmp, SCRIPTS)
    print("injected, scripts now", len(data))


if __name__ == "__main__":
    main()
