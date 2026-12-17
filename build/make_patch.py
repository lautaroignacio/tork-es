"""Genera el paquete del parche comparando una carpeta modificada con el ISO original.

Uso:
  python build/make_patch.py --iso "original.iso" --mod "D:\\Tork" --clave default.xbe --nombre tork-es --version v0.1

Todo archivo de --mod que difiera del ISO original genera un parche; los archivos que no
existen en el original (por ejemplo, scripts sueltos) se ignoran con un aviso.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCHER = os.path.join(REPO, "patcher")
sys.path.insert(0, PATCHER)
from apply_patch import herramienta, sha1, raiz_juego  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True, help="ISO original sin modificar")
    ap.add_argument("--mod", required=True, help="carpeta del juego ya modificada")
    ap.add_argument("--clave", required=True, help="archivo que identifica al juego (p. ej. default.xbe)")
    ap.add_argument("--nombre", default="parche-es")
    ap.add_argument("--version", default="v0.1")
    args = ap.parse_args()

    xiso, xdelta = herramienta("extract-xiso"), herramienta("xdelta3")
    nombre = f"{args.nombre}-{args.version}"
    dist = os.path.join(REPO, "dist", nombre)
    shutil.rmtree(dist, ignore_errors=True)
    os.makedirs(os.path.join(dist, "patches"))

    with tempfile.TemporaryDirectory(dir=os.path.join(REPO, "dist"), prefix="tmp_") as tmp:
        juego_dir = os.path.join(tmp, "game")
        subprocess.run([xiso, "-q", "-d", juego_dir, "-x", os.path.abspath(args.iso)], check=True, cwd=tmp)
        juego = raiz_juego(juego_dir, args.clave)
        archivos = []
        for d, _, fs in os.walk(args.mod):
            for f in sorted(fs):
                nuevo = os.path.join(d, f)
                rel = os.path.relpath(nuevo, args.mod).replace(os.sep, "/")
                viejo = os.path.join(juego, *rel.split("/"))
                if not os.path.isfile(viejo):
                    print(f"no está en el ISO original, se ignora: {rel}")
                    continue
                h_viejo, h_nuevo = sha1(viejo), sha1(nuevo)
                if h_viejo == h_nuevo:
                    continue
                parche = rel.replace("/", "__") + ".xdelta"
                subprocess.run([xdelta, "-e", "-9", "-f", "-S", "none", "-B", "268435456",
                                "-s", viejo, nuevo, os.path.join(dist, "patches", parche)], check=True)
                archivos.append(dict(ruta=rel, parche=parche, sha1_original=h_viejo, sha1_nuevo=h_nuevo))
                print(f"OK {rel}")

    with open(os.path.join(dist, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(dict(version=args.version, archivo_clave=args.clave, sha1_iso_original=sha1(args.iso),
                       archivos=archivos), f, indent=2)
    for a in ("apply_patch.py", "APLICAR.bat", "LEEME.txt"):
        shutil.copy(os.path.join(PATCHER, a), dist)
    shutil.make_archive(dist, "zip", dist)
    total = sum(os.path.getsize(os.path.join(dist, "patches", a["parche"])) for a in archivos)
    print(f"\n{len(archivos)} parches, {total / 1e6:.1f} MB -> {dist}.zip")


if __name__ == "__main__":
    main()
