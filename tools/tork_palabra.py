# Busca una palabra en cualquier codificacion simple dentro de los archivos del juego.
# Uso: python tork_palabra.py D:\Tork CHECKPOINT POINT     (crea D:\tork_palabra.zip)
# Prueba ASCII, UTF-16 y cualquier codigo "desplazado" (letra + constante), con letras separadas
# por 1, 2 o 4 bytes. Lee los originales de D:\Tork_backup si existen. No cambia nada.
import os, sys, glob, zipfile
import numpy as np

def paso(d, palabra, salto):
    """Posiciones donde las diferencias entre letras coinciden, con 'salto' bytes entre letras."""
    obj = np.diff(np.frombuffer(palabra.encode('latin-1'), np.uint8).astype(np.int16))
    a = np.frombuffer(d, np.uint8).astype(np.int16)
    n = len(palabra); largo = (n - 1) * salto + 1
    if len(a) < largo: return []
    ok = np.ones(len(a) - largo + 1, bool)
    for k in range(n - 1):
        ok &= (a[(k + 1) * salto: (k + 1) * salto + len(ok)] - a[k * salto: k * salto + len(ok)]) == obj[k]
    return np.where(ok)[0].tolist()

def main(carpeta, palabras):
    backup = carpeta.rstrip('\\/') + '_backup'; filas = []
    archivos = sorted(f for f in glob.glob(os.path.join(carpeta, '**', '*'), recursive=True) if os.path.isfile(f))
    for f in archivos:
        if f.lower().endswith(('.py', '.zip')): continue
        c = os.path.join(backup, os.path.basename(f))
        d = open(c if os.path.exists(c) else f, 'rb').read()
        for w in palabras:
            for variante in {w, w.lower(), w.upper(), w.capitalize()}:
                for salto in (1, 2, 4):
                    for p in paso(d, variante, salto)[:20]:
                        letra0 = d[p]; desp = letra0 - ord(variante[0])
                        ctx = d[max(0, p - 8): p + (len(variante) + 4) * salto]
                        filas.append(f'{os.path.basename(f)}\t{hex(p)}\t{variante}\tsalto {salto}\tdesplazamiento {desp}\t{ctx.hex(" ")}')
        print(os.path.basename(f), len(filas))
    z = os.path.join(os.path.dirname(os.path.abspath(carpeta)), 'tork_palabra.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf: zf.writestr('palabra.txt', '\n'.join(filas))
    print(len(filas), 'coincidencias ->', z)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
