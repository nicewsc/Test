"""Minimal Ruby Marshal 4.8 reader for RPG Maker XP .rxdata files."""
import struct


class RStr(str):
    pass


class RObj:
    __slots__ = ("cls", "attrs")

    def __init__(self, cls, attrs):
        self.cls = cls
        self.attrs = attrs

    def __repr__(self):
        return "RObj(%s,%s)" % (self.cls, list(self.attrs))


class Table:
    __slots__ = ("dim", "x", "y", "z", "data")

    def __init__(self, dim, x, y, z, data):
        self.dim, self.x, self.y, self.z, self.data = dim, x, y, z, data

    def __repr__(self):
        return "Table(%d,%d,%d)" % (self.x, self.y, self.z)


class RColor:
    def __init__(self, r, g, b, a=255):
        self.r, self.g, self.b, self.a = r, g, b, a


def _long(b, i):
    c = b[i]
    i += 1
    if c == 0:
        return 0, i
    if 1 <= c <= 4:
        v = int.from_bytes(b[i:i + c], "little")
        return v, i + c
    if 5 <= c <= 127:
        return c - 5, i
    return c - 256, i


FLAGS = {"float": True, "userdef": True, "bignum": False, "struct": False}


class Reader:
    def __init__(self, data):
        assert data[0:2] == b"\x04\x08", "not marshal 4.8"
        self.b = data
        self.i = 2
        self.syms = []
        self.objs = []

    def byte(self):
        v = self.b[self.i]
        self.i += 1
        return v

    def long(self):
        v, self.i = _long(self.b, self.i)
        return v

    def sym(self):
        t = chr(self.byte())
        if t == ":":
            n = self.long()
            s = self.b[self.i:self.i + n].decode("utf-8", "replace")
            self.i += n
            self.syms.append(s)
            return s
        if t == ";":
            return self.syms[self.long()]
        raise ValueError("sym expected at %d got %r" % (self.i, t))

    def value(self):
        t = chr(self.byte())
        if t == "0":
            return None
        if t == "T":
            return True
        if t == "F":
            return False
        if t == "i":
            return self.long()
        if t == '"':
            n = self.long()
            raw = self.b[self.i:self.i + n]
            self.i += n
            try:
                txt = raw.decode("utf-8")
            except UnicodeDecodeError:
                txt = raw.decode("utf-8", "replace")
            s = RStr(txt)
            s.raw = raw
            self.objs.append(s)
            return s
        if t == ":":
            self.i -= 1
            return self.sym()
        if t == "[":
            n = self.long()
            arr = []
            self.objs.append(arr)
            for _ in range(n):
                arr.append(self.value())
            return arr
        if t == "{":
            n = self.long()
            d = {}
            self.objs.append(d)
            for _ in range(n):
                k = self.value()
                v = self.value()
                try:
                    d[k] = v
                except TypeError:
                    d[str(k)] = v
            if self.b[self.i:self.i + 1] == b"}":
                self.i += 1
                try:
                    d["__default__"] = self.value()
                except Exception:
                    pass
            return d
        if t == "@":
            return self.objs[self.long()]
        if t == "I":
            obj = self.value()
            n = self.long()
            if isinstance(obj, RObj):
                for _ in range(n):
                    k = self.sym()
                    obj.attrs[k.lstrip("@")] = self.value()
            else:
                tmp = {}
                for _ in range(n):
                    k = self.sym()
                    tmp[k.lstrip("@")] = self.value()
                obj = RObj("__ivar__", tmp)
            return obj
        if t == "o":
            cls = self.sym()
            n = self.long()
            obj = RObj(cls, {})
            self.objs.append(obj)
            for _ in range(n):
                k = self.sym()
                obj.attrs[k.lstrip("@")] = self.value()
            return obj
        if t == "u":
            cls = self.sym()
            n = self.long()
            payload = self.b[self.i:self.i + n]
            self.i += n
            obj = self.userdef(cls, payload)
            if FLAGS["userdef"]:
                self.objs.append(obj)
            return obj
        if t == "U":
            self.sym()
            n = self.long()
            payload = self.b[self.i:self.i + n]
            self.i += n
            obj = payload
            self.objs.append(obj)
            return obj
        if t == "l":
            sign = chr(self.byte())
            n = self.long()
            v = 0
            for k in range(n):
                v |= int.from_bytes(self.b[self.i + 2 * k:self.i + 2 * k + 2], "little") << (16 * k)
            self.i += 2 * n
            v = -v if sign == "-" else v
            if FLAGS["bignum"]:
                self.objs.append(v)
            return v
        if t == "f":
            n = self.long()
            s = self.b[self.i:self.i + n].decode("ascii", "replace")
            self.i += n
            s = s.split("\x00")[0].strip()
            try:
                v = float(s)
            except ValueError:
                v = 0.0
            if FLAGS["float"]:
                self.objs.append(v)
            return v
        if t == "S":
            self.sym()
            n = self.long()
            obj = RObj("Struct", {})
            if FLAGS["struct"]:
                self.objs.append(obj)
            for _ in range(n):
                k = self.sym()
                obj.attrs[k.lstrip("@")] = self.value()
            return obj
        if t == "C":
            self.sym()
            return self.value()
        if t == "m":
            return self.sym()
        if t == "e":
            self.sym()
            return self.value()
        raise ValueError("unknown marshal type %r at %d" % (t, self.i))

    def userdef(self, cls, payload):
        if cls == "Table":
            dim, x, y, z, count = struct.unpack("<5i", payload[:20])
            data = list(struct.unpack("<%dh" % count, payload[20:20 + 2 * count]))
            return Table(dim, x, y, z, data)
        if cls == "Color":
            r, g, b, a = struct.unpack("<4d", payload[:32])
            return RColor(r, g, b, a)
        return {"__userdef__": cls, "bytes": payload}


def loads(data):
    return Reader(data).value()


def load(path, start=0):
    with open(path, "rb") as f:
        return loads(f.read()[start:])
