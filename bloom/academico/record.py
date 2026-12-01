"""Lector del record academico en PDF del sistema de la carrera.

Solo extrae siglas aprobadas, nota y periodo. Nunca guarda cedula ni registro universitario.
"""
import re
import unicodedata

import pdfplumber

RE_FILA = re.compile(r"^([A-Z]{3}-\d{3})\s+(.+?)\s+(\d{1,3})\s*(.*)$")


def _norm(t):
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def leer(ruta, nota_minima=51):
    texto = ""
    with pdfplumber.open(ruta) as pdf:
        for p in pdf.pages:
            texto += (p.extract_text() or "") + "\n"
    texto = _norm(texto)
    mencion = ""
    nombre = ""
    filas = []
    semestre = None
    for linea in texto.splitlines():
        linea = linea.strip()
        if "INTELIGENCIA ARTIFICIAL" in linea or "MENCION" in linea.upper():
            mencion = linea.title()
        if linea.startswith("Nombre"):
            partes = linea.replace("Nombre(s)", "").strip().split()
            nombre = " ".join(partes[2:] + partes[:2]).title() if len(partes) >= 3 else " ".join(partes).title()
        m = re.match(r"^(\d{1,2}) SEMESTRE", linea)
        if m:
            semestre = int(m.group(1))
            continue
        m = RE_FILA.match(linea)
        if m:
            nota = int(m.group(3))
            filas.append(dict(sigla=m.group(1), materia=m.group(2).title(), nota=nota, semestre=semestre,
                              periodo=m.group(4).strip(), aprobada=nota >= nota_minima))
    mejores = {}
    for f in filas:
        if f["sigla"] not in mejores or f["nota"] > mejores[f["sigla"]]["nota"]:
            mejores[f["sigla"]] = f
    aprobadas = sorted(s for s, f in mejores.items() if f["aprobada"])
    notas = [f["nota"] for f in mejores.values() if f["aprobada"]]
    return dict(nombre=nombre, mencion=mencion, materias=list(mejores.values()), aprobadas=aprobadas,
                promedio=round(sum(notas) / len(notas), 2) if notas else None)
