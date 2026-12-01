"""Crea la carpeta docs/ con la vista Proceso de Bloom lista para GitHub Pages.

Uso, desde la carpeta Bloom y con el entorno activo:
    python publicar/crear_pagina_publica.py

Que hace
    1. Pide al servidor local de Bloom cada dato que usa la vista Proceso y lo guarda como archivo JSON.
    2. Graba un entrenamiento real (Q-learning y SARSA) para repetirlo en el navegador.
    3. Calcula los 16 planes posibles de la planificacion en vivo con la tabla Q ya entrenada.
    4. Copia la interfaz, las imagenes de las fases y la bitacora.
    5. Agrega un pequeno adaptador (estatico.js) que lee esos archivos en lugar de llamar al servidor.
No incluye datos personales: no toca app/datos, _privado ni config/*local*.
"""
from __future__ import annotations

import itertools
import json
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
DOCS = RAIZ / "docs"
WEB = RAIZ / "app" / "web"
SAL = RAIZ / "salidas"
DAT = DOCS / "datos_estaticos"
REPO = "https://github.com/1468Anghie2003/Bloom_ApRef"


def guardar(ruta_rel: str, contenido: bytes | str) -> None:
    p = DAT / ruta_rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(contenido if isinstance(contenido, bytes) else contenido.encode("utf-8"))


def main() -> None:
    from app import servidor as S

    if DOCS.exists():
        shutil.rmtree(DOCS)
    DAT.mkdir(parents=True)
    cli = S.app.test_client()

    def pedir(url: str, destino: str) -> None:
        r = cli.get(url)
        if r.status_code != 200:
            print("  sin datos:", url, r.status_code)
            return
        guardar(destino, r.get_data())

    # 1. datos de la vista Proceso
    pedir("/api/proceso", "api/proceso.json")
    pedir("/api/proceso/bitacora", "api/proceso/bitacora.json")
    for n in range(1, 13):
        pedir(f"/api/proceso/script/{n}", f"api/proceso/script/{n}.json")
    for n in (2, 3, 5):
        pedir(f"/api/proceso/demo/{n}", f"api/proceso/demo/{n}.json")
    for d in sorted(SAL.glob("fase_*")):
        n = int(d.name.split("_")[1])
        for f in sorted((d / "datos").glob("*")):
            if f.suffix == ".json":
                guardar(f"api/proceso/datos/{n}/{f.name}.json", f.read_bytes())
            elif f.suffix == ".csv":
                pedir(f"/api/proceso/csv/{n}/{f.name}", f"api/proceso/csv/{n}/{f.name}.json")
    print("datos listos")

    # 2. entrenamientos grabados
    for n_ep in (6000, 12000, 20000):
        r = cli.get(f"/api/proceso/entrenar?episodios={n_ep}")
        cuadros = [json.loads(l[6:]) for l in r.get_data(as_text=True).split("\n\n") if l.startswith("data: ")]
        guardar(f"entrenar_{n_ep}.json", json.dumps(cuadros))
        print("entrenamiento grabado", n_ep, len(cuadros), "cuadros")

    # 3. planes: 4 interruptores, 16 combinaciones
    from urllib.parse import quote
    for ev, sab, ex, sinp in itertools.product((0, 1), repeat=4):
        eventos, examenes = [], []
        if ev:
            eventos.append({"dia": 1, "ini": "16:00", "fin": "20:00", "titulo": "Evento"})
        if sab:
            eventos.append({"dia": 5, "ini": "09:00", "fin": "13:00", "titulo": "Compromiso"})
        if ex:
            examenes.append([3, "Deep Learning"])
        url = f"/api/proceso/planificar?eventos={quote(json.dumps(eventos))}&examenes={quote(json.dumps(examenes))}&pasantia={0 if sinp else 1}"
        clave = f"e{ev}s{sab}x{ex}p{sinp}"
        pedir(url, f"planes/{clave}.json")
    print("planes listos")

    # 4. interfaz e imagenes
    shutil.copytree(WEB, DOCS / "web", ignore=shutil.ignore_patterns("coach.html", "index.html", "proceso.html", "coach*.js", "mascotas.js"))
    for d in sorted(SAL.glob("fase_*")):
        for sub in ("img", "fotos_entrenamiento"):
            if (d / sub).exists():
                shutil.copytree(d / sub, DOCS / "salidas" / d.name / sub)
    (DOCS / "bitacora").mkdir()
    for f in (RAIZ / "bitacora").glob("bitacora_maestra.*"):
        shutil.copy(f, DOCS / "bitacora" / f.name)

    # 5. paginas y rutas relativas
    html = (WEB / "proceso.html").read_text(encoding="utf-8")
    html = html.replace('"/web/', '"web/').replace('"/bitacora/', '"bitacora/')
    html = html.replace('<script src="web/js/comun.js">', '<script src="web/js/estatico.js"></script>\n<script src="web/js/comun.js">')
    html = html.replace('<a class="marca-mini firma" href="/">', f'<a class="marca-mini firma" href="{REPO}">')
    html = html.replace('href="/" id="salir-proceso" title="Volver al inicio de sesión">Salir al login', f'href="{REPO}" id="salir-proceso" title="Ver el código en GitHub">Ver el código')
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    js = DOCS / "web" / "js" / "proceso.js"
    t = js.read_text(encoding="utf-8")
    t = t.replace("`/salidas/", "`salidas/").replace('"/salidas/', '"salidas/')
    js.write_text(t, encoding="utf-8")
    shutil.copy(Path(__file__).parent / "estatico.js", DOCS / "web" / "js" / "estatico.js")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    tam = sum(f.stat().st_size for f in DOCS.rglob("*") if f.is_file()) / 1e6
    print(f"docs/ listo, {tam:.1f} MB")


if __name__ == "__main__":
    main()
