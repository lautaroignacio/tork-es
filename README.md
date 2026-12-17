# Tork: Prehistoric Punk — Parche al español (Xbox)

Traducción no oficial al español neutro de la versión USA. Estado: **v0.1 beta**.

## Instalar
Descargar el `.zip` de **Releases** y seguir `LEEME.txt`. No se distribuye el juego.

**Importante:** si ya jugaste la versión en inglés, limpiá la caché del emulador (ver `LEEME.txt`);
si no, las imágenes traducidas no aparecen.

## Qué traduce
- Todo el texto del juego (`Language\English.str`, 813 frases): menús, diálogos, tutoriales, créditos.
- Carteles con imagen: Cargando, El Castillo / El Cañón, RÉCORD, ¡COMBO!, ¡FUEGO!, ¡FURIA!, ¡PELIGRO!, Orgus Eléctrica.
- El texto "Loading" del arranque pasa a "Carga" (el campo no admite más letras).

## Qué queda en inglés
- El cartel "CHECK POINT" (no se encontró dónde se arma), el logo de Tork, los textos legales,
  los afiches pintados del escenario y los sellos de la versión demo.

## Estado de pruebas
Probado en xbased. No probado en consola real. Reportar errores en **Issues**, con captura.

## Para desarrolladores
- `tools/`: lectura de los `.big` (`tork_tex.py`), repintado e inyección de imágenes (`tork_es.py`),
  textos internos (`tork_textos.py`), búsquedas y diagnósticos, y `lsbl_str.py` para los `.str`.
- `translation/`: texto traducido.
- `build/make_patch.py`: genera el paquete de Releases desde un ISO original propio.

## Créditos
Traducción: Lautaro. Herramientas de terceros: extract-xiso, xdelta3.
Fuentes de los carteles (no son del juego): Permanent Marker y Luckiest Guy (Apache 2.0), New Rocker (SIL OFL).

## Aviso
Proyecto sin fines de lucro, sin relación con los titulares del juego.
La licencia MIT cubre solo el código, no el juego ni su contenido.
