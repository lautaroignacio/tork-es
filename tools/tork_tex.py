# Extrae las texturas de los .big de Tork a PNG y hojas de contacto.
# Uso: python tork_tex.py CARPETA_O_BIG SALIDA
import struct, sys, os, glob, io
import numpy as np
from PIL import Image, ImageDraw

def entradas(d):
    cap = struct.unpack_from('<I', d, 4)[0]
    base = 0x80 + 16 * cap
    E = []
    for i in range(cap):
        o, t, a, b = struct.unpack_from('<IIII', d, 0x80 + 16 * i)
        if t == 0 or (E and o <= E[-1][0]): break
        E.append((o, t, a, b))
    for i, (o, t, a, b) in enumerate(E):
        fin = E[i + 1][0] if i + 1 < len(E) else len(d) - base
        yield i, t, a, d[base + o:base + fin]

def dds(data, w, h, cc):
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1007, h, w, 0, 0, 0)
    hdr += struct.pack('<II4s20x', 32, 4, cc) + struct.pack('<I16x', 0x1000)
    return Image.open(io.BytesIO(hdr + data)).convert('RGBA')

def decodificar(x):
    w, h = struct.unpack_from('<HH', x, 8); fmt = x[13]; p = x[16:]
    if w == 0 or h == 0 or w > 4096 or h > 4096: return None
    if fmt == 7: return dds(p[:max(1, w // 4) * max(1, h // 4) * 8], w, h, b'DXT1')
    if fmt == 9: return dds(p[:max(1, w // 4) * max(1, h // 4) * 16], w, h, b'DXT3')
    if fmt == 12:
        pal = np.frombuffer(p[:1024], np.uint8).reshape(256, 4)[:, [2, 1, 0, 3]]
        idx = np.frombuffer(p[1024:1024 + w * h], np.uint8)
        return Image.fromarray(pal[idx].reshape(h, w, 4))
    if fmt in (3, 4):
        px = np.frombuffer(p[:w * h * 4], np.uint8).reshape(-1, 4)[:, [2, 1, 0, 3]]
        return Image.fromarray(px.reshape(h, w, 4))
    return None

