"""calc_cache.txt 的 SQLite 镜像：增量同步 + 快速查询。

calc_cache.txt 仍由计算实例（Ruby）写入，是唯一真源；
这里只做镜像，供 Python 侧（代理模型、统计）快速读取。
"""

import os
import sqlite3
import time

HERE = os.path.dirname(os.path.abspath(__file__))
import paths
TXT = os.path.join(paths.io_dir(), 'calc_cache.txt')
DB = os.path.join(HERE, 'out', 'calc_cache.db')

SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
  key TEXT PRIMARY KEY,
  map INTEGER,
  eid INTEGER,
  evid INTEGER,
  arr TEXT,
  sig TEXT,
  value INTEGER,
  updated INTEGER
);
CREATE INDEX IF NOT EXISTS idx_cache_ctx ON cache(map, eid, evid);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""


def _conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    conn = sqlite3.connect(DB, timeout=10)
    conn.executescript(SCHEMA)
    return conn


def _meta(conn, k, default=None):
    try:
        row = conn.execute('SELECT v FROM meta WHERE k=?', (k,)).fetchone()
    except sqlite3.Error:
        return default
    return row[0] if row else default


def sync(force=False):
    """把 txt 里新增的行灌进 SQLite，返回新增条数。"""
    try:
        st = os.stat(TXT)
    except OSError:
        return 0
    conn = _conn()
    try:
        last_size = int(_meta(conn, 'offset', '0') or 0)
        last_ino = _meta(conn, 'ino', '')
        ino = str(getattr(st, 'st_ino', 0))
        if st.st_size < last_size or (last_ino and ino != last_ino):
            conn.execute('DELETE FROM cache')
            last_size = 0
        with open(TXT, 'r', encoding='utf-8', errors='replace') as f:
            f.seek(last_size)
            lines = f.readlines()
            new_size = f.tell()
        now = int(time.time())
        rows = []
        for ln in lines:
            p = ln.rstrip('\n').split('|')
            if len(p) < 10 or p[0] != 'V4':
                continue
            try:
                rows.append((ln.rstrip('\n'), int(p[1]), int(p[5]), int(p[6]),
                             p[7], p[8], int(float(p[-1])), now))
            except ValueError:
                continue
        if rows:
            conn.executemany(
                'INSERT OR REPLACE INTO cache(key,map,eid,evid,arr,sig,value,updated)'
                ' VALUES (?,?,?,?,?,?,?,?)', rows)
        conn.execute('INSERT OR REPLACE INTO meta(k,v) VALUES (?,?)',
                     ('offset', str(new_size)))
        conn.execute('INSERT OR REPLACE INTO meta(k,v) VALUES (?,?)', ('ino', ino))
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def iter_combos(max_items=4, min_group=20):
    """给代理模型用：返回 [(group_key, tuple(arr), value)]。"""
    sync()
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT map,eid,evid,arr,value FROM cache WHERE sig='' AND value<100000000 AND value>-100000000"
        ).fetchall()
    finally:
        conn.close()
    out = []
    for map_id, eid, evid, arr, val in rows:
        try:
            ids = tuple(int(x) for x in arr.split(',') if x and int(x) > 0)
        except ValueError:
            continue
        if not ids or len(ids) > max_items:
            continue
        out.append(((map_id, eid, evid), ids, int(val)))
    return out


if __name__ == '__main__':
    t0 = time.time()
    n = sync(force=True)
    print('synced', n, 'rows in %.2fs' % (time.time() - t0))
    data = iter_combos()
    print('combos', len(data))
