# Herramienta para los .str (formato LSBL) de Nightcaster
#
# Exportar todos los .str de una carpeta a .txt editables:
#   python nc_str.py export "D:\Games\00 Roms\Xbox\Nightcaster" "D:\NC_textos"
# Importar los .txt traducidos y generar .str nuevos:
#   python nc_str.py import "D:\Games\00 Roms\Xbox\Nightcaster" "D:\NC_textos" "D:\NC_str_nuevos"
#
# Formato del .txt: una linea por frase -> [ID] texto
#   - La primera linea [----] es el titulo del archivo (no tiene ID en el juego).
#   - No tocar el [ID] ni el espacio que lo sigue.
#   - Escapes: \n = salto de linea, \0 = byte nulo interno, \\ = barra invertida.
#   - Los espacios al principio o al final de la frase se respetan.
import sys, os, struct

def parse(data):
    if data[:4] != b"LSBL":
        raise ValueError("no es LSBL")
    hdr_size, nsec = struct.unpack_from("<II", data, 4)
    offs = list(struct.unpack_from(f"<{nsec}I", data, 12))
    secs = []
    for o in offs:
        if o == 0:
            secs.append(None)
            continue
        size, = struct.unpack_from("<I", data, o)
        secs.append(data[o:o + size])
    return hdr_size, nsec, secs

def read_strings(sec0):
    count, = struct.unpack_from("<I", sec0, 4)
    pre = sec0[8:14]                     # 6 bytes sin interpretar, se copian tal cual
    tbl = 14
    entries = [struct.unpack_from("<HI", sec0, tbl + 6 * i) for i in range(count)]
    base = tbl + 6 * count
    offs = [o for _, o in entries]
    if offs != sorted(offs) or entries[-1][0] != 0xFFFF:
        raise ValueError("tabla con estructura inesperada")
    head = sec0[base: base + 2 * offs[0]].decode("utf-16-le")   # titulo sin ID antes de la primera frase
    if not head.endswith("\x00"):
        raise ValueError("titulo sin terminador")
    out = [(None, head[:-1])]
    for i in range(count - 1):
        raw = sec0[base + 2 * offs[i]: base + 2 * offs[i + 1]]
        s = raw.decode("utf-16-le")
        if not s.endswith("\x00"):
            raise ValueError(f"frase {i} sin terminador")
        out.append((entries[i][0], s[:-1]))
    tail = sec0[base + 2 * offs[-1]:]    # cola despues del sentinela, se copia tal cual
    return pre, out, tail

def esc(s):
    return s.replace("\\", "\\\\").replace("\n", "\\n").replace("\x00", "\\0")

def unesc(s):
    r, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            r.append({"n": "\n", "0": "\x00", "\\": "\\"}.get(s[i + 1], s[i:i + 2]))
            i += 2
        else:
            r.append(s[i]); i += 1
    return "".join(r)

def build(orig_data, new_strings):
    hdr_size, nsec, secs = parse(orig_data)
    pre, old, tail = read_strings(secs[0])
    if [i for i, _ in old] != [i for i, _ in new_strings]:
        raise ValueError("los IDs del .txt no coinciden con el .str original")
    text, entries, pos = bytearray(), bytearray(), 0
    for sid, s in new_strings:
        b = (s + "\x00").encode("utf-16-le")
        if sid is not None:
            entries += struct.pack("<HI", sid, pos)
        text += b
        pos += len(b) // 2
    entries += struct.pack("<HI", 0xFFFF, pos)
    body = struct.pack("<I", len(new_strings)) + pre + entries + text + tail
    secs[0] = struct.pack("<I", 4 + len(body)) + body
    out = bytearray(b"LSBL" + struct.pack("<II", hdr_size, nsec))
    out += b"\x00" * (hdr_size - len(out))
    offs, cur = [], hdr_size
    for s in secs:
        if s is None:
            offs.append(0)
        else:
            offs.append(cur); cur += len(s)
    struct.pack_into(f"<{nsec}I", out, 12, *offs)
    for s in secs:
        if s is not None:
            out += s
    return bytes(out)

def str_files(folder):
    for d, _, fs in os.walk(folder):
        for f in fs:
            if f.lower().endswith(".str"):
                yield os.path.join(d, f)

def export(game, txtdir):
    for p in str_files(game):
        rel = os.path.relpath(p, game)
        try:
            _, _, secs = parse(open(p, "rb").read())
            _, strings, _ = read_strings(secs[0])
        except Exception as ex:
            print(f"SALTEADO {rel}: {ex}"); continue
        dst = os.path.join(txtdir, rel + ".txt")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            for sid, s in strings:
                tag = "----" if sid is None else f"{sid:04X}"
                f.write(f"[{tag}] {esc(s)}\n")
        print(f"OK {rel}: {len(strings)} frases (incluye titulo)")

def do_import(game, txtdir, outdir):
    for p in str_files(game):
        rel = os.path.relpath(p, game)
        src = os.path.join(txtdir, rel + ".txt")
        if not os.path.exists(src):
            continue
        new = []
        for n, line in enumerate(open(src, encoding="utf-8-sig").read().split("\n"), 1):
            line = line.rstrip("\r")   # tolera saltos de linea de Windows (CRLF)
            if not line:
                continue
            if not (line.startswith("[") and line[5:7] == "] "):
                raise SystemExit(f"{src} linea {n}: formato roto -> {line[:60]}")
            tag = line[1:5]
            new.append((None if tag == "----" else int(tag, 16), unesc(line[7:])))
        data = build(open(p, "rb").read(), new)
        dst = os.path.join(outdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(data)
        print(f"OK {rel}")

if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "export":
        export(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 5 and sys.argv[1] == "import":
        do_import(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__ or open(__file__, encoding="utf-8").read().split("import sys")[0])
