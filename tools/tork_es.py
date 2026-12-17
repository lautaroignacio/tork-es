# Repinta los carteles de Tork en español y los escribe en los .big.
# Uso: python tork_es.py D:\Tork
# Antes de tocar un .big guarda una copia en <carpeta>_backup y siempre parte de esa copia.
import os, sys, glob, shutil, struct
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from tork_tex import entradas, decodificar

AQUI = os.path.dirname(os.path.abspath(__file__))
F = lambda n: os.path.join(AQUI, 'fonts', n)

def mascara(t, font, w, h, rot):
    if rot: w, h = h, w
    f = ImageFont.truetype(font, 200)
    c = Image.new('L', (3000, 900), 0); d = ImageDraw.Draw(c)
    for i, s in enumerate(t.split('\n')):
        d.text((1500, 50 + 205 * i), s, font=f, fill=255, anchor='ma')
    c = c.crop(c.getbbox()).resize((w - 4, h - 4), Image.LANCZOS)
    m = Image.new('L', (w, h), 0); m.paste(c, (2, 2))
    return m.rotate(90, expand=True) if rot else m

def bbox(im, win):
    b = im.crop(win).getchannel('A').point(lambda v: 255 if v > 100 else 0).getbbox()
    return None if b is None else (win[0] + b[0], win[1] + b[1], win[0] + b[2], win[1] + b[3])

def pintar(im, fr, texto, font, rot=False, alto=1.0, vivo=False):
    """fr = recuadro en fracciones del ancho y alto de la textura."""
    W, H = im.size
    caja = bbox(im, (int(fr[0] * W), int(fr[1] * H), int(round(fr[2] * W)), int(round(fr[3] * H))))
    if caja is None: return
    x0, y0, x1, y1 = caja
    a = np.array(im.crop(caja)); al = a[:, :, 3] > 128
    lum = a[:, :, :3].astype(float) @ [0.3, 0.59, 0.11]
    core = al & (lum > np.percentile(lum[al], 45))
    if vivo:   # texto de color: el relleno sale de los pixeles saturados, no del halo claro
        sat = np.ptp(a[:, :, :3].astype(int), axis=2)
        core = al & (sat >= np.percentile(sat[al], 55)) & (lum > np.percentile(lum[al], 20))
    fill = cv2.inpaint(a[:, :, :3].copy(), (~core).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    if vivo:   # degrade liso por fila, para que no se transparenten las letras viejas
        base = np.median(a[:, :, :3][core], axis=0)
        filas = np.array([np.median(a[y, core[y], :3], axis=0) if core[y].any() else base for y in range(a.shape[0])])
        filas = cv2.GaussianBlur(filas.astype(np.float32)[:, None, :], (1, 0), sigmaX=0.1, sigmaY=max(1.0, a.shape[0] / 12))
        fill = np.repeat(filas.reshape(a.shape[0], 1, 3), a.shape[1], axis=1).astype(np.uint8)
    osc = a[:, :, :3][al & (lum <= np.percentile(lum[al], 20))].mean(0).astype(np.uint8)
    w, h = x1 - x0, y1 - y0; th = int(h * alto)
    m = Image.new('L', (w, h), 0); m.paste(mascara(texto, font, w, th, rot), (0, (h - th) // 2))
    m = np.array(m)
    out = np.zeros_like(a); out[:, :, 3] = cv2.dilate(m, np.ones((3, 3), np.uint8))
    k = (m / 255.0)[..., None]; out[:, :, :3] = (fill * k + osc * (1 - k)).astype(np.uint8)
    im.paste(Image.fromarray(out), (x0, y0))

def cargando(im):
    pintar(im, (0, 0, 1, 1), 'Cargando', F('marker.ttf'), alto=0.65)

def niveles(im):
    pintar(im, (290/512, 0, 1, 132/256), 'El\nCastillo', F('rocker.ttf'))
    pintar(im, (258/512, 136/256, 1, 1), 'El Cañón', F('rocker.ttf'))

def marcador(im):
    pintar(im, (0, 140/512, 38/512, 255/512), 'RÉCORD', F('luck.ttf'), rot=True)
    pintar(im, (42/512, 150/512, 90/512, 255/512), '¡COMBO!', F('luck.ttf'), rot=True)

def marcador_hud(im):
    pintar(im, (100/512, 126/512, 138/512, 222/512), 'RÉCORD', F('luck.ttf'), rot=True, vivo=True)

def avisos(im):
    pintar(im, (0.253, 0.50, 0.497, 0.635), '¡FUEGO!', F('luck.ttf'))
    pintar(im, (0.502, 0.50, 0.747, 0.635), '¡COMBO!', F('luck.ttf'))
    pintar(im, (0.752, 0.50, 1.0, 0.635), 'PUNTO DE\nCONTROL', F('luck.ttf'))

def record(im):
    pintar(im, (0, 0, 1, 1), 'RÉCORD', F('luck.ttf'), vivo=True)

def furia(im):
    pintar(im, (0, 0, 1, 1), '¡FURIA!', F('marker.ttf'), vivo=True)

def orgus(im):
    pintar(im, (0.01, 0.50, 0.93, 0.672), 'ORGUS ELÉCTRICA\nTENEMOS EL PODER', F('rocker.ttf'))

def peligro(im):
    W, H = im.size
    a = np.array(im); r, g = a[:, :, 0].astype(int), a[:, :, 1].astype(int)
    lum = a[:, :, :3].astype(float) @ [0.3, 0.59, 0.11]
    dentro = np.zeros((H, W), np.uint8)
    cv2.ellipse(dentro, (W // 2, H // 2), (int(W * 0.40), int(H * 0.33)), 0, 0, 360, 1, -1)
    letras = (((g < 150) & (r > 90)) | (lum < 90)) & (dentro > 0)
    mk = cv2.dilate(letras.astype(np.uint8) * 255, np.ones((3, 3), np.uint8))
    a[:, :, :3] = cv2.inpaint(a[:, :, :3].copy(), mk, 5, cv2.INPAINT_TELEA)
    base = Image.fromarray(a)
    w, h = int(W * 0.84), int(H * 0.52)
    m = np.array(mascara('¡PELIGRO!', F('luck.ttf'), w, h, False))
    borde = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=max(1, W // 128))
    capa = np.zeros((h, w, 4), np.uint8); capa[:, :, 3] = borde
    grad = np.linspace(0, 1, h)[:, None, None]
    rojo = np.array([245, 120, 0]) * (1 - grad) + np.array([200, 25, 0]) * grad
    k = (m / 255.0)[..., None]
    capa[:, :, :3] = (rojo * k + np.array([60, 10, 0]) * (1 - k)).astype(np.uint8)
    base.alpha_composite(Image.fromarray(capa), ((W - w) // 2, (H - h) // 2))
    im.paste(base)

TRABAJOS = {0x9ae7b269: cargando, 0x19f390fb: niveles, 0x2b9ac675: marcador,
            0xcc8f1fd0: marcador_hud, 0x86f2015e: avisos, 0x28b56c87: record,
            0xc53ff26a: furia, 0x6f6a260c: orgus, 0x9c017964: peligro}

def c565(c):
    return ((c[:, 0] * 31 + 127) // 255 << 11) | ((c[:, 1] * 63 + 127) // 255 << 5) | ((c[:, 2] * 31 + 127) // 255)

def rgb(v):
    return np.stack([(v >> 11) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], 1)

def bloques(a):
    h, w = a.shape[:2]
    a = np.pad(a, ((0, (-h) % 4), (0, (-w) % 4), (0, 0)), mode='edge')
    H, W = a.shape[:2]
    return a.reshape(H // 4, 4, W // 4, 4, 4).swapaxes(1, 2).reshape(-1, 16, 4).astype(np.int64)

def comprimir(px, dxt3):
    """px: (n,16,4) RGBA. Devuelve (n,16) o (n,8) bytes."""
    n = len(px); col = px[:, :, :3]; op = px[:, :, 3] >= 128
    peso = (px[:, :, 3:] > 8) if dxt3 else op[..., None]
    peso = np.where(peso.any(1, keepdims=True), peso, True)
    prom = (col * peso).sum(1) / peso.sum(1)
    d = (col - prom[:, None]) * peso
    eje = np.linalg.eigh(np.einsum('nki,nkj->nij', d, d))[1][:, :, 2]
    t = np.einsum('nki,ni->nk', col - prom[:, None], eje)
    tm = np.where(peso[:, :, 0], t, np.nan)
    c0 = c565(np.clip(prom + eje * np.nanmax(tm, 1)[:, None], 0, 255).round().astype(np.int64))
    c1 = c565(np.clip(prom + eje * np.nanmin(tm, 1)[:, None], 0, 255).round().astype(np.int64))
    hi, lo = np.maximum(c0, c1), np.minimum(c0, c1)
    tres = np.zeros(n, bool) if dxt3 else ~op.all(1)          # DXT1 con transparencia
    c0, c1 = np.where(tres, lo, hi), np.where(tres, hi, lo)
    p0, p1 = rgb(c0), rgb(c1)
    cuatro = (c0 > c1) | dxt3
    p2 = np.where(cuatro[:, None], (2 * p0 + p1) // 3, (p0 + p1) // 2)
    p3 = np.where(cuatro[:, None], (p0 + 2 * p1) // 3, 0)
    pal = np.stack([p0, p1, p2, p3], 1)
    dist = ((col[:, :, None] - pal[:, None]) ** 2).sum(3)
    dist[:, :, 3] = np.where(cuatro[:, None], dist[:, :, 3], 10 ** 9)
    idx = dist.argmin(2)
    if not dxt3:
        idx = np.where(~cuatro[:, None] & ~op, 3, idx)
    bits = (idx << (2 * np.arange(16))).sum(1)
    out = np.zeros(n, dtype=[('c0', '<u2'), ('c1', '<u2'), ('i', '<u4')])
    out['c0'], out['c1'], out['i'] = c0, c1, bits
    color = out.view(np.uint8).reshape(n, 8)
    if not dxt3:
        return color
    a4 = ((px[:, :, 3] * 15 + 127) // 255).astype(np.uint8)
    alfa = a4[:, 0::2] | (a4[:, 1::2] << 4)
    return np.concatenate([alfa, color], 1)

def codificar(x, orig, nuevo):
    """Reescribe los mips de la entrada x; los bloques sin cambios quedan como estaban."""
    w, h = struct.unpack_from('<HH', x, 8); niv, fmt = x[12], x[13]
    if fmt in (3, 4, 12):
        return codificar_lineal(x, orig, nuevo)
    tam = 16 if fmt == 9 else 8
    out = bytearray(x); pos = 16
    for n in range(niv):
        mw, mh = max(1, w >> n), max(1, h >> n)
        nb = max(1, mw // 4) * max(1, mh // 4); largo = nb * tam
        if pos + largo > len(x): break
        red = lambda im: np.array(im if n == 0 else im.convert('RGBa').resize((mw, mh), Image.BOX).convert('RGBA'))
        a, b = bloques(red(orig)), bloques(red(nuevo))
        cambia = np.where((a != b).any((1, 2)))[0]
        if len(cambia):
            datos = comprimir(b[cambia], fmt == 9)
            for k, i in enumerate(cambia):
                out[pos + i * tam: pos + (i + 1) * tam] = datos[k].tobytes()
        pos += largo
    return bytes(out)

def codificar_lineal(x, orig, nuevo):
    w, h = struct.unpack_from('<HH', x, 8); niv, fmt = x[12], x[13]
    out = bytearray(x); pos = 16
    if fmt == 12:
        pal = np.frombuffer(x[16:1040], np.uint8).reshape(256, 4)[:, [2, 1, 0, 3]].astype(np.int64); pos = 1040
    for n in range(niv):
        mw, mh = max(1, w >> n), max(1, h >> n)
        largo = mw * mh * (1 if fmt == 12 else 4)
        if pos + largo > len(x): break
        red = lambda im: np.array(im if n == 0 else im.convert('RGBa').resize((mw, mh), Image.BOX).convert('RGBA')).reshape(-1, 4)
        a, b = red(orig), red(nuevo)
        cambia = np.where((a != b).any(1))[0]
        if len(cambia):
            if fmt == 12:
                colores, inv = np.unique(b[cambia], axis=0, return_inverse=True)
                cerca = np.concatenate([((colores[i:i + 2000, None].astype(np.int64) - pal[None]) ** 2).sum(2).argmin(1)
                                        for i in range(0, len(colores), 2000)])
                buf = np.frombuffer(bytes(out[pos:pos + largo]), np.uint8).copy(); buf[cambia] = cerca[inv.ravel()]
            else:
                buf = np.frombuffer(bytes(out[pos:pos + largo]), np.uint8).reshape(-1, 4).copy(); buf[cambia] = b[cambia][:, [2, 1, 0, 3]]
            out[pos:pos + largo] = buf.tobytes()
        pos += largo
    return bytes(out)

def main(carpeta):
    backup = carpeta.rstrip('\\/') + '_backup'
    hechas = {}
    for big in sorted(glob.glob(os.path.join(carpeta, '*.big'))):
        copia = os.path.join(backup, os.path.basename(big))
        d = open(copia if os.path.exists(copia) else big, 'rb').read()
        nuevo = bytearray(d); base = 0x80 + 16 * struct.unpack_from('<I', d, 4)[0]
        tabla = None
        for i, t, a, x in entradas(d):
            if t != 0x50e1 or a not in TRABAJOS or len(x) < 32: continue
            if x[13] not in (3, 4, 7, 9, 12):
                print(f'{os.path.basename(big)}: textura {a:08x} en formato {x[13]}, no se toca'); continue
            orig = decodificar(x)
            im = orig.transpose(Image.FLIP_TOP_BOTTOM)          # el juego las guarda invertidas
            TRABAJOS[a](im)
            y = codificar(x, orig, im.transpose(Image.FLIP_TOP_BOTTOM))
            off = base + struct.unpack_from('<I', d, 0x80 + 16 * i)[0]
            nuevo[off:off + len(y)] = y
            hechas[a] = hechas.get(a, 0) + 1
            os.makedirs(os.path.join(AQUI, 'vista'), exist_ok=True)
            decodificar(y).transpose(Image.FLIP_TOP_BOTTOM).save(os.path.join(AQUI, 'vista', f'{a:08x}.png'))
        if bytes(nuevo) != d:
            os.makedirs(backup, exist_ok=True)
            if not os.path.exists(copia): shutil.copy2(big, copia)
            assert len(nuevo) == len(d)
            open(big, 'wb').write(nuevo)
            print('modificado', os.path.basename(big))
    for a, f in TRABAJOS.items():
        print(f'{f.__name__}: {hechas.get(a, 0)} copias' + ('' if hechas.get(a) else '  <-- NO ENCONTRADA'))

if __name__ == '__main__':
    main(sys.argv[1])
