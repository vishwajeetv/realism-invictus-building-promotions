"""Minimal DDS helpers, stdlib only: decode DXT1/DXT3/DXT5/uncompressed 32-bit DDS to PNG, and write uncompressed
32-bit DDS (used for placeholder buttons until the real icons exist)."""
import struct, zlib


def write_bgra(path, w, h, px):
    """Write an uncompressed A8R8G8B8 DDS. px: list of (r, g, b, a) tuples, row-major, top row first."""
    header = struct.pack("<4sI", b"DDS ", 124)
    flags = 0x1 | 0x2 | 0x4 | 0x8 | 0x1000  # CAPS | HEIGHT | WIDTH | PITCH | PIXELFORMAT
    header += struct.pack("<IIIIII", flags, h, w, w * 4, 0, 0) + b"\0" * 44
    header += struct.pack("<II4sIIIII", 32, 0x41, b"\0\0\0\0", 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)  # ALPHAPIXELS | RGB
    header += struct.pack("<IIIII", 0x1000, 0, 0, 0, 0)  # CAPS_TEXTURE
    with open(path, "wb") as f:
        f.write(header + b"".join(bytes((b, g, r, a)) for r, g, b, a in px))


def _c565(c):
    r, g, b = (c >> 11) & 31, (c >> 5) & 63, c & 31
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def _color_block(blk, out, w, x0, y0, dxt1):
    c0, c1, bits = struct.unpack_from("<HHI", blk)
    p0, p1 = _c565(c0), _c565(c1)
    if c0 > c1 or not dxt1:
        pal = [p0 + (255,), p1 + (255,),
               tuple((2 * a + b) // 3 for a, b in zip(p0, p1)) + (255,),
               tuple((a + 2 * b) // 3 for a, b in zip(p0, p1)) + (255,)]
    else:
        pal = [p0 + (255,), p1 + (255,), tuple((a + b) // 2 for a, b in zip(p0, p1)) + (255,), (0, 0, 0, 0)]
    for i in range(16):
        out[(y0 + i // 4) * w + x0 + i % 4] = list(pal[(bits >> (2 * i)) & 3])


def decode(data):
    h, w = struct.unpack_from("<II", data, 12)
    flags = struct.unpack_from("<I", data, 80)[0]
    fourcc = data[84:88]
    px = [[0, 0, 0, 0]] * (w * h)
    off = 128
    if flags & 4 and fourcc in (b"DXT1", b"DXT3", b"DXT5"):
        bs = 8 if fourcc == b"DXT1" else 16
        for by in range(0, h, 4):
            for bx in range(0, w, 4):
                blk = data[off:off + bs]
                off += bs
                if fourcc == b"DXT1":
                    _color_block(blk, px, w, bx, by, True)
                    continue
                _color_block(blk[8:], px, w, bx, by, False)
                if fourcc == b"DXT3":
                    a = int.from_bytes(blk[:8], "little")
                    for i in range(16):
                        v = (a >> (4 * i)) & 15
                        px[(by + i // 4) * w + bx + i % 4][3] = v * 17
                else:
                    a0, a1 = blk[0], blk[1]
                    bits = int.from_bytes(blk[2:8], "little")
                    if a0 > a1:
                        pal = [a0, a1] + [((7 - k) * a0 + k * a1) // 7 for k in range(1, 7)]
                    else:
                        pal = [a0, a1] + [((5 - k) * a0 + k * a1) // 5 for k in range(1, 5)] + [0, 255]
                    for i in range(16):
                        px[(by + i // 4) * w + bx + i % 4][3] = pal[(bits >> (3 * i)) & 7]
    else:  # uncompressed BGRA
        bpp = struct.unpack_from("<I", data, 88)[0] // 8
        for i in range(w * h):
            b, g, r = data[off + i * bpp: off + i * bpp + 3]
            a = data[off + i * bpp + 3] if bpp == 4 else 255
            px[i] = [r, g, b, a]
    return w, h, px


def to_png(w, h, px):
    raw = b"".join(b"\x00" + bytes(v for p in px[y * w:(y + 1) * w] for v in p) for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def convert(src, dst):
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(to_png(*decode(data)))
