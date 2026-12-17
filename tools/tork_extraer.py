# Junta las entradas que NO son imagenes de uno o mas .big en zips chicos (maximo ~25 MB cada uno).
# Uso: python tork_extraer.py D:\Tork TORK_00_C.big [TORK_00_B.big ...]   -> D:\tork_datos_1.zip, _2.zip ...
import os, sys, zipfile
from tork_tex import entradas

def main(carpeta, nombres):
    backup = carpeta.rstrip('\\/') + '_backup'; dest = os.path.dirname(os.path.abspath(carpeta))
    partes = []; zf = None
    def abrir():
        nonlocal zf
        if zf: zf.close()
        ruta = os.path.join(dest, f'tork_datos_{len(partes) + 1}.zip'); partes.append(ruta)
        zf = zipfile.ZipFile(ruta, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
    abrir()
    for n in nombres:
        f = os.path.join(backup, n); f = f if os.path.exists(f) else os.path.join(carpeta, n)
        d = open(f, 'rb').read(); idx = []
        for i, t, a, x in entradas(d):
            if t == 0x50e1: continue
            if zf.fp.tell() > 25_000_000: abrir()
            idx.append(f'{i}\t{t:x}\t{a:08x}\t{len(x)}')
            zf.writestr(f'{n}/{i:05d}_{t:x}_{a:08x}.bin', x)
        zf.writestr(f'{n}/indice.txt', '\n'.join(idx)); print(n, len(idx), 'entradas')
    zf.close()
    for p in partes: print(round(os.path.getsize(p) / 1e6, 1), 'MB', p)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
