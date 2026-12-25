#!/usr/bin/env python3
"""Crea las versiones livianas de las fotos en la carpeta medidas/.

Uso (desde la carpeta del proyecto):   python3 herramientas/generar-medidas.py

- Nunca toca los originales: solo lee eventos/, eventos/thumbs/ y galeria/.
- Solo procesa las fotos que index.html usa.
- Si la medida ya existe, la salta. Para rehacer una foto, guardala con otro
  nombre (Vercel deja las imagenes en cache por un año).
- Una foto se achica a un ancho solo si el original es al menos 10% mas ancho.
  El JavaScript de index.html (funcion ponerFoto) usa esta misma regla.
"""
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'medidas'
ANCHOS = (480, 800, 1200)
ANCHO_MINIATURA = 160


def achicar(origen, ancho):
    destino = SALIDA / f'{origen.stem}-{ancho}.webp'
    if destino.exists():
        return 0
    with Image.open(origen) as foto:
        alto = round(foto.height * ancho / foto.width)
        foto.convert('RGB').resize((ancho, alto), Image.LANCZOS).save(
            destino, 'WEBP', quality=76, method=6)
    return destino.stat().st_size


def main():
    SALIDA.mkdir(exist_ok=True)
    html = (RAIZ / 'index.html').read_text(encoding='utf8')
    usadas = sorted(set(re.findall(r'(?:eventos/thumbs|eventos|galeria)/(?:ev|img)_\w+\.webp', html)))
    tareas = []
    for ruta in usadas:
        origen = RAIZ / ruta
        if 'thumbs/' in ruta:
            tareas.append((origen, ANCHO_MINIATURA))
            continue
        with Image.open(origen) as foto:
            tareas += [(origen, a) for a in ANCHOS if a < foto.width * 0.9]
    with ProcessPoolExecutor(max_workers=4) as grupo:
        pesos = list(grupo.map(achicar, *zip(*tareas)))
    print(f'{len(usadas)} fotos, {len(tareas)} medidas, {sum(p > 0 for p in pesos)} nuevas, {sum(pesos) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
