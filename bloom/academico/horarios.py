"""Lector del PDF de horarios del sistema de la carrera.

El PDF trae texto superpuesto: en algunas filas el horario se dibuja encima
del nombre del docente. Por eso no se usa extract_text. Se leen los caracteres
en el orden en que fueron dibujados y se cortan en segmentos cada vez que la
pluma salta hacia atras o cambia de renglon. Asi se separan las capas.
"""
import re
import sys
import unicodedata

import pdfplumber

DIAS = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"]
RE_DIAS = r"(?:LUNES|MARTES|MIERCOLES|JUEVES|VIERNES|SABADO)"
RE_HORARIO = re.compile(rf"^({RE_DIAS}(?:\s*(?:y|-|,)\s*{RE_DIAS})*)\s+de\s+(\d{{1,2}}:\d{{2}})(?::\d{{2}})?\s+a\s+(\d{{1,2}}:\d{{2}})(?::\d{{2}})?\s*-?\s*(.*)$")
RE_MATERIA = re.compile(r"^([A-Z]{2,4})\s*[- ]\s*(\d{3})\s*-\s*(.+)$")
RE_SEMESTRE = re.compile(r"^(\d{1,2})\s*-\s*(PLAN|SEMESTRE)")
RE_PARALELO = re.compile(r"^([A-Z]\d?)(?:\s+(.+))?$")


def sin_tildes(t):
    """MIÉRCOLES -> MIERCOLES. Los PDF de otras gestiones pueden traer tildes."""
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def segmentos(pagina):
    segs, actual, prev = [], [], None
    for c in pagina.chars:
        if prev is not None:
            salto = c["x0"] < prev["x0"] - 0.5 or abs(c["top"] - prev["top"]) > 2
            if salto:
                segs.append(actual)
                actual = []
        actual.append(c)
        prev = c
    if actual:
        segs.append(actual)
    salida = []
    for s in segs:
        texto, ult = "", None
        for c in s:
            if ult is not None and c["x0"] - ult["x1"] > 1.2:
                texto += " "
            texto += c["text"]
            ult = c
        col = s[0].get("non_stroking_color") or (0,)
        col = tuple(col) if isinstance(col, (list, tuple)) else (col,)
        # Capa interna: el sistema escribe el horario de las filas grises en el mismo color del fondo.
        # No se ve, pero dice a que paralelo pertenece cada sesion aunque el texto visible se desborde.
        oculto = all(0.85 <= v < 0.99 for v in col)
        salida.append(dict(texto=texto.strip(), oculto=oculto, x0=s[0]["x0"], top=round(s[0]["top"]), x1=max(c["x1"] for c in s),
                           bottom=round(max(c["bottom"] for c in s), 1)))
    return [s for s in salida if s["texto"]]


RE_H_IN = re.compile(rf"(?i)({RE_DIAS}(?:\s*(?:y|-|,)\s*{RE_DIAS})*)\s+de\s+(\d{{1,2}}:\d{{2}})(?::\d{{2}})?\s+a\s+(\d{{1,2}}:\d{{2}})(?::\d{{2}})?(?:\s*-\s*(.*?))?(?=\s+{RE_DIAS}\b|$)")


def separar(texto):
    """Parte un segmento en texto de la izquierda y horarios."""
    horarios = []
    primero = None
    for m in RE_H_IN.finditer(sin_tildes(texto)):
        if primero is None:
            primero = m.start()
        horarios.append(dict(dias=re.findall(RE_DIAS, m.group(1).upper()), ini=m.group(2).zfill(5),
                             fin=m.group(3).zfill(5), aula=(m.group(4) or "").strip()))
    izquierda = texto if primero is None else texto[:primero]
    return izquierda.strip(), horarios


def agrupar_filas(segs, tol=3):
    filas = []
    for s in sorted(segs, key=lambda s: s["top"]):
        if filas and abs(s["top"] - filas[-1][0]) <= tol:
            filas[-1][1].append(s)
        else:
            filas.append([s["top"], [s]])
    return [sorted(f[1], key=lambda s: s["x0"]) for f in filas]


def agregar(lista, h):
    for x in lista:
        if x["dias"] == h["dias"] and x["ini"] == h["ini"] and x["fin"] == h["fin"]:
            if len(h["aula"]) > len(x["aula"]):
                x["aula"] = h["aula"]
            return
    lista.append(h)


def leer(ruta, traza=None):
    """Devuelve las materias con sus paralelos, docentes y horarios.
    Si se pasa una lista en traza, se anota cada renglon leido y como se interpreto.
    Cada paralelo guarda donde esta en el PDF (pagina y altura) para poder mostrarlo como evidencia."""
    materias, mat, par, semestre, titulo = [], None, None, None, ""

    def anotar(np_, fila, tipo, detalle=""):
        if traza is not None:
            traza.append(dict(pagina=np_, top=min(s["top"] for s in fila), bottom=max(s["bottom"] for s in fila),
                              x0=min(s["x0"] for s in fila), x1=max(s["x1"] for s in fila),
                              texto=" | ".join(s["texto"] for s in fila), tipo=tipo, detalle=detalle))

    def marcar(np_, fila):
        if par is not None:
            t, b = min(s["top"] for s in fila), max(s["bottom"] for s in fila)
            if "pdf" not in par:
                par["pdf"] = dict(pagina=np_, top=t, bottom=b)
            elif par["pdf"]["pagina"] == np_:
                par["pdf"]["bottom"] = max(par["pdf"]["bottom"], b)

    with pdfplumber.open(ruta) as pdf:
        for np_, pagina in enumerate(pdf.pages):
            for fila in agrupar_filas(segmentos(pagina)):
                izq, hs = [], []
                for s in fila:
                    a, h = separar(s["texto"])
                    if s.get("oculto") and par is not None:
                        par.setdefault("capa_interna", []).extend(f"{' '.join(x['dias'])} {x['ini']}" for x in h)
                    if a:
                        izq.append(a)
                    hs.extend(h)
                unido = " ".join(izq)
                u2 = sin_tildes(unido).upper()
                if "HORARIOS DE INSCRIPCION" in u2:
                    titulo = unido
                    anotar(np_, fila, "titulo", unido)
                    continue
                if any(p in u2 for p in ("PARALELO", "UNIVERSIDAD", "FACULTAD", "CARRERA DE")):
                    anotar(np_, fila, "encabezado")
                    continue
                ms = RE_SEMESTRE.match(u2)
                if ms and not hs:
                    semestre = int(ms.group(1))
                    anotar(np_, fila, "semestre", f"Semestre {semestre}")
                    continue
                mm = RE_MATERIA.match(sin_tildes(unido))
                if mm and not hs:
                    mat = dict(sigla=f"{mm.group(1).upper()}-{mm.group(2)}", nombre=unido[mm.start(3):].strip(),
                               semestre=semestre, paralelos=[])
                    materias.append(mat)
                    par = None
                    anotar(np_, fila, "materia", f"{mat['sigla']} {mat['nombre']}")
                    continue
                if mat is None:
                    anotar(np_, fila, "ignorado")
                    continue
                mp = RE_PARALELO.match(unido) if unido else None
                tipo = "horario"
                if mp:
                    par = dict(paralelo=mp.group(1), docente=(mp.group(2) or "").strip() or None, horarios=[])
                    mat["paralelos"].append(par)
                    tipo = "paralelo"
                elif hs and par is None:
                    par = dict(paralelo="A", docente=None, horarios=[])
                    mat["paralelos"].append(par)
                    tipo = "paralelo"
                elif unido and par is not None and not hs:
                    # resto del aula partido en dos renglones
                    if par["horarios"]:
                        par["horarios"][-1]["aula"] += " " + unido
                    marcar(np_, fila)
                    anotar(np_, fila, "aula", f"continua el aula: {unido}")
                    continue
                if par is not None:
                    for h in hs:
                        agregar(par["horarios"], h)
                    marcar(np_, fila)
                    det = "; ".join(f"{' y '.join(h['dias'])} {h['ini']} a {h['fin']} {h['aula']}" for h in hs)
                    if tipo == "paralelo":
                        det = f"{mat['sigla']} paralelo {par['paralelo']} {par['docente'] or ''}" + (f" · {det}" if det else "")
                    else:
                        det = f"otra sesion de {mat['sigla']} {par['paralelo']}: {det}"
                    anotar(np_, fila, tipo, det)
    return dict(titulo=titulo, materias=materias)


def validar(datos):
    """Revisa lo leido y marca lo que conviene mirar en el PDF antes de inscribirse."""
    avisos = []
    for m in datos["materias"]:
        if not m["paralelos"]:
            avisos.append(dict(sigla=m["sigla"], nivel="alto", texto=f"{m['sigla']} no tiene paralelos leidos."))
        for p in m["paralelos"]:
            ses = [(d, h["ini"], h["fin"]) for h in p["horarios"] for d in h["dias"]]
            horas = sum((int(f[:2]) * 60 + int(f[3:]) - int(i[:2]) * 60 - int(i[3:])) for _, i, f in ses) / 60
            p["sesiones"], p["horas_semana"] = len(ses), round(horas, 1)
            if not ses:
                avisos.append(dict(sigla=m["sigla"], paralelo=p["paralelo"], nivel="alto", texto=f"{m['sigla']} {p['paralelo']} no tiene horario."))
            elif m["sigla"].startswith("LAB") and len(ses) == 1:
                pass
            elif len(ses) != 2 or horas != 4:
                capa = set(p.get("capa_interna", []))
                extra = [h for h in p["horarios"][1:]]
                confirmado = extra and all(f"{' '.join(h['dias'])} {h['ini']}" in capa for h in extra)
                txt = (f"{m['sigla']} {p['paralelo']} tiene {len(ses)} sesiones y {horas:g} horas por semana. Lo comun son 2 sesiones de 2 horas.")
                if confirmado:
                    txt += (" La capa interna del PDF confirma que " + ", ".join(f"{' y '.join(h['dias']).lower()} de {h['ini']} a {h['fin']}" for h in extra) +
                            " pertenece a este paralelo. Si en el PDF parece estar en la fila de abajo es porque el texto ocupa mas renglones que su franja de color.")
                else:
                    txt += " Revisa la fila en el PDF."
                avisos.append(dict(sigla=m["sigla"], paralelo=p["paralelo"], nivel="medio", confirmado=bool(confirmado), texto=txt))
            if not p.get("docente"):
                avisos.append(dict(sigla=m["sigla"], paralelo=p["paralelo"], nivel="bajo", texto=f"{m['sigla']} {p['paralelo']} sin docente asignado."))
    datos["validacion"] = avisos
    for m in datos["materias"]:
        for p in m["paralelos"]:
            p.pop("capa_interna", None)
    return datos


def pagina_png(ruta, pagina=0, ancho=900, recorte=None):
    """Imagen PNG de una pagina, o de una franja (top, bottom en puntos PDF)."""
    import io
    with pdfplumber.open(ruta) as pdf:
        pg = pdf.pages[pagina]
        if recorte:
            t, b = max(0, recorte[0] - 6), min(pg.height, recorte[1] + 6)
            pg = pg.crop((0, t, pg.width, b))
        res = 72 * ancho / pg.width
        im = pg.to_image(resolution=res)
        buf = io.BytesIO()
        im.original.save(buf, format="PNG")
        return buf.getvalue(), pg.width, pg.height


def traza(ruta, paginas=1):
    """Recorrido completo del lector sobre las primeras paginas, para animarlo en la app."""
    import base64
    t = []
    datos = validar(leer(ruta, t))
    imgs = []
    for i in range(paginas):
        try:
            png, w, h = pagina_png(ruta, i)
        except IndexError:
            break
        imgs.append(dict(png="data:image/png;base64," + base64.b64encode(png).decode(), ancho=w, alto=h))
    return dict(paginas=imgs, renglones=[r for r in t if r["pagina"] < len(imgs)], datos=datos)


if __name__ == "__main__":
    import json
    print(json.dumps(leer(sys.argv[1]), ensure_ascii=False, indent=1))
