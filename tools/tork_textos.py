# Busca textos escritos dentro de los .big (fuera de las imagenes) y permite traducirlos.
#   python tork_textos.py buscar D:\Tork        -> crea D:\tork_textos.zip con la lista
#   python tork_textos.py traducir D:\Tork      -> aplica las traducciones de TRADUCCIONES (lee los originales de D:\Tork_backup)
import os, re, sys, glob, struct, shutil, zipfile
from tork_tex import entradas

# texto original (sin relleno) -> traduccion; el programa avisa si no entra
TRADUCCIONES = {
    ' Loading ': ' Cargando ',
    'LOADING...': 'CARGANDO...',
    'Loading': 'Carga',
}

def campos(x):
    """Cadenas del cuerpo de una entrada: (posicion, texto, capacidad en bytes)."""
    for m in re.finditer(rb'[ -~]{4,}', x):
        t = m.group()
        if len(re.findall(rb'[A-Za-z]', t)) < 3: continue
        if len(re.findall(rb'[A-Za-z0-9 ,.!?\'\-:]', t)) < len(t) * 0.85: continue
        p = m.start(); cap = None
        if p >= 4 and p % 4 == 0 and x[p - 4] == 0x0b and x[p - 3] == 1 and x[p - 1] == 0:
            cap = x[p - 2] * 4                                   # campo de texto: n palabras de 4 bytes
        yield p, t.decode(), cap

def leer(carpeta, f):
    copia = os.path.join(carpeta.rstrip('\\/') + '_backup', os.path.basename(f))
    return open(copia if os.path.exists(copia) else f, 'rb').read()

def buscar(carpeta):
    campos_ok, otros = [], []
    for f in sorted(glob.glob(os.path.join(carpeta, '*.big'))):
        d = leer(carpeta, f)
        for i, t, a, x in entradas(d):
            if t == 0x50e1: continue
            for p, s, cap in campos(x):
                fila = f'{os.path.basename(f)}\t{i}\t{t:x}\t{a:08x}\t{p}\tcap={cap}\t{s!r}'
                if cap: campos_ok.append(fila)
                elif len(s.strip()) >= 6 and sum(c.isalpha() or c == ' ' for c in s) >= len(s) * 0.9 and ' ' in s.strip():
                    otros.append(fila)
        print(os.path.basename(f), len(campos_ok), len(otros))
    z = os.path.join(os.path.dirname(os.path.abspath(carpeta)), 'tork_textos.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('textos_de_pantalla.txt', '\n'.join(campos_ok)); zf.writestr('otros_posibles.txt', '\n'.join(otros))
    print(len(campos_ok), 'textos de pantalla,', len(otros), 'otros ->', z)

def traducir(carpeta):
    backup = carpeta.rstrip('\\/') + '_backup'; os.makedirs(backup, exist_ok=True); hechos = {}
    for f in sorted(glob.glob(os.path.join(carpeta, '*.big'))):
        n = os.path.basename(f); copia = os.path.join(backup, n)
        if not os.path.exists(copia): shutil.copy2(f, copia)
        d = open(copia, 'rb').read(); base = 0x80 + 16 * struct.unpack_from('<I', d, 4)[0]
        # parte del archivo ya modificado (las imagenes) y le aplica solo los textos
        actual = bytearray(open(f, 'rb').read()); cambio = False
        for i, t, a, x in entradas(d):
            if t == 0x50e1: continue
            off = base + struct.unpack_from('<I', d, 0x80 + 16 * i)[0]
            for p, s, cap in campos(x):
                if s in TRADUCCIONES:
                    nuevo = TRADUCCIONES[s].encode('latin-1')
                    limite = cap if cap else len(s) + 1
                    if len(nuevo) + 1 > limite:
                        print(f'NO ENTRA {n} entrada {i}: {s!r} -> {TRADUCCIONES[s]!r} (limite {limite - 1} letras)'); continue
                    actual[off + p: off + p + limite] = nuevo + b'\0' * (limite - len(nuevo))
                    hechos[s] = hechos.get(s, 0) + 1; cambio = True
        if cambio: open(f, 'wb').write(actual); print('modificado', n)
    print('--- lo que todavia dice "oading" en los .big actuales ---')
    for f in sorted(glob.glob(os.path.join(carpeta, '*.big'))):
        d = open(f, 'rb').read()
        for m in re.finditer(rb'(?i)l\x00?o\x00?a\x00?d\x00?i\x00?n\x00?g', d):
            print(os.path.basename(f), hex(m.start()), d[max(0, m.start() - 6):m.start() + 24])
    for s in TRADUCCIONES: print(f'{s!r}: {hechos.get(s, 0)} copias' + ('' if hechos.get(s) else '  <-- NO ENCONTRADO'))

if __name__ == '__main__':
    {'buscar': buscar, 'traducir': traducir}[sys.argv[1]](sys.argv[2])
