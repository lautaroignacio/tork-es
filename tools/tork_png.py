# Exporta imagenes concretas de un .big a PNG (al derecho).
# Uso: python tork_png.py D:\Tork TORK_00_C.big 5521 5522 5523 5524     -> D:\tork_png.zip
import os, sys, zipfile, io
from PIL import Image
from tork_tex import entradas, decodificar

def main(carpeta, big, indices):
    backup = carpeta.rstrip('\\/') + '_backup'
    f = os.path.join(backup, big); f = f if os.path.exists(f) else os.path.join(carpeta, big)
    d = open(f, 'rb').read(); z = os.path.join(os.path.dirname(os.path.abspath(carpeta)), 'tork_png.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for i, t, a, x in entradas(d):
            if i in indices and t == 0x50e1:
                b = io.BytesIO(); decodificar(x).transpose(Image.FLIP_TOP_BOTTOM).save(b, 'PNG')
                zf.writestr(f'{big[:-4]}_{i:05d}_{a:08x}.png', b.getvalue()); print('listo', i, hex(a))
    print(round(os.path.getsize(z) / 1e6, 1), 'MB ->', z)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], {int(v) for v in sys.argv[3:]})
