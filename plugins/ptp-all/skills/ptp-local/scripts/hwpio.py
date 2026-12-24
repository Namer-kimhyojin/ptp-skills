"""HWP 5.0 파일을 외부 라이브러리 없이 읽고 다시 쓰는 최소 도구 (OLE 컨테이너 + 레코드)."""
import struct, zlib

FREE, END, FATSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD


class Ole:
    """디렉터리 구조는 그대로 두고 스트림 내용만 바꿔 다시 쓴다."""

    def __init__(self, path):
        d = open(path, 'rb').read()
        if d[:8] != b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' or struct.unpack('<H', d[30:32])[0] != 9:
            raise ValueError('HWP 5.0 파일이 아님')
        sec = lambda n: d[512 * (n + 1):512 * (n + 2)]
        nfat, dirs = struct.unpack('<I', d[44:48])[0], struct.unpack('<I', d[48:52])[0]
        difat = [x for x in struct.unpack('<109I', d[76:512])][:nfat]
        fat = [x for s in difat for x in struct.unpack('<128I', sec(s))]

        def chain(s):
            out = b''
            while s < FATSECT:
                out += sec(s); s = fat[s]
            return out
        raw = chain(dirs)
        self.head = d[:24]
        self.entries = [bytearray(raw[i:i + 128]) for i in range(0, len(raw), 128)]
        mf = chain(struct.unpack('<I', d[60:64])[0]); minifat = struct.unpack(f'<{len(mf) // 4}I', mf)
        mini = chain(self._start(0))
        self.data = {}
        for i, e in enumerate(self.entries):
            if e[66] != 2:
                continue
            size, s = struct.unpack('<I', e[120:124])[0], self._start(i)
            if size >= 4096:
                b = chain(s)
            else:
                b = b''
                while s < FATSECT:
                    b += mini[64 * s:64 * s + 64]; s = minifat[s]
            self.data[i] = b[:size]

    def _start(self, i):
        return struct.unpack('<I', self.entries[i][116:120])[0]

    def find(self, name):
        for i, e in enumerate(self.entries):
            if e[66] and e[:struct.unpack('<H', e[64:66])[0]].decode('utf-16le').rstrip('\0') == name:
                return i
        raise KeyError(name)

    def __getitem__(self, name):
        return self.data[self.find(name)]

    def __setitem__(self, name, value):
        self.data[self.find(name)] = value

    def save(self, path):
        sectors, fat = [], []

        def add(b):
            if not b:
                return END
            s, n = len(sectors), (len(b) + 511) // 512
            for k in range(n):
                sectors.append(b[512 * k:512 * k + 512].ljust(512, b'\0')); fat.append(s + k + 1 if k < n - 1 else END)
            return s
        mini, minifat = b'', []
        for i, b in self.data.items():
            if len(b) >= 4096:
                s = add(b)
            elif b:
                s, n = len(minifat), (len(b) + 63) // 64
                minifat += [s + k + 1 if k < n - 1 else END for k in range(n)]; mini += b.ljust(64 * n, b'\0')
            else:
                s = END
            self.entries[i][116:128] = struct.pack('<IQ', s, len(b))
        self.entries[0][116:128] = struct.pack('<IQ', add(mini), len(mini))
        dirs = add(b''.join(bytes(e) for e in self.entries))
        minifat += [FREE] * (-len(minifat) % 128)
        mfs = add(struct.pack(f'<{len(minifat)}I', *minifat)); nmf = len(minifat) // 128
        n = len(sectors); nf = 1
        while (n + nf + 127) // 128 > nf:
            nf += 1
        if nf > 109:
            raise ValueError('파일이 너무 큼')
        table = fat + [FATSECT] * nf; table += [FREE] * (-len(table) % 128)
        ft = struct.pack(f'<{len(table)}I', *table)
        difat = [n + k for k in range(nf)] + [FREE] * (109 - nf)
        head = (self.head + struct.pack('<HHHHH', 0x3E, 3, 0xFFFE, 9, 6) + b'\0' * 6 +
                struct.pack('<IIIIIIIII', 0, nf, dirs, 0, 4096, mfs, nmf, END, 0) + struct.pack('<109I', *difat))
        assert len(head) == 512
        open(path, 'wb').write(head + b''.join(sectors) + ft)


def unpack_records(raw):
    d = zlib.decompress(raw, -15); p, out = 0, []
    while p < len(d):
        v = struct.unpack('<I', d[p:p + 4])[0]; p += 4
        n = v >> 20
        if n == 4095:
            n = struct.unpack('<I', d[p:p + 4])[0]; p += 4
        out.append([v & 1023, (v >> 10) & 1023, bytearray(d[p:p + n])]); p += n
    return out


def pack_records(recs):
    b = b''
    for t, l, d in recs:
        n = len(d)
        b += struct.pack('<I', t | l << 10 | min(n, 4095) << 20) + (struct.pack('<I', n) if n >= 4095 else b'') + bytes(d)
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()
