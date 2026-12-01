"""Avance de materias y armado de horarios.

avance()        estado de cada materia: aprobada, en curso, disponible o bloqueada.
combinaciones() todas las formas de tomar las materias elegidas sin choques,
                ordenadas por un puntaje que sigue las reglas de la duena.
plan_b()        si el paralelo preferido se queda sin cupo, la mejor alternativa.
"""
import itertools
import json
DIAS = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"]

# Compromisos fijos. Ingles no se negocia. La pasantia se activa con un interruptor.
FIJOS = [dict(nombre="Ingles virtual", dias=["LUNES", "MIERCOLES", "VIERNES"], ini="19:00", fin="21:00", duro=False, categoria="ingles")]
PASANTIA = [dict(nombre="Pasantia", dias=["LUNES", "MARTES", "MIERCOLES", "JUEVES"], ini="12:00", fin="16:00", duro=False),
            dict(nombre="Pasantia", dias=["VIERNES"], ini="09:00", fin="15:00", duro=False)]

# Pesos del puntaje. Cada uno se explica en palabras en ETIQUETAS. Se pueden ajustar o aprender de las elecciones.
PESOS = dict(hora_choque=-4.0, dia_en_la_u=-2.0, viernes=-3.0, sabado=-6.0, hora_muerta=-2.0, hueco_corto=-0.5,
             puente_largo=-1.0, temprano=-0.5, tarde=-1.5, docente_preferido=6.0, materia_fuera=-15.0, choque_ingles=0.0)
ETIQUETAS = dict(hora_choque="horas que chocan con pasantia o trabajo", dia_en_la_u="dias que vas a la U", viernes="clases el viernes",
                 sabado="clases el sabado", hora_muerta="horas muertas entre clases", hueco_corto="huecos de una hora o menos",
                 puente_largo="puentes largos para volver al trabajo", temprano="dias que empiezas antes de las 9",
                 tarde="dias que terminas despues de las 20", docente_preferido="docentes preferidos",
                 materia_fuera="materias que no entran", choque_ingles="clases encima del ingles virtual")


def mins(h):
    a, b = h.split(":")
    return int(a) * 60 + int(b)


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


DIAS_PERFIL = {"LUNES": "lunes", "MARTES": "martes", "MIERCOLES": "miercoles", "JUEVES": "jueves",
               "VIERNES": "viernes", "SABADO": "sabado"}


def compromisos(perfil):
    """Bloques del perfil que pueden chocar con clases. El ingles virtual no cuenta como choque:
    se escucha desde el trabajo o el camino."""
    out = []
    for D, d in DIAS_PERFIL.items():
        for b in perfil["semana"].get(d, []):
            if b.get("categoria") in ("pasantia", "trabajo", "iglesia") and b["tipo"] != "micro":
                out.append(dict(nombre=b["act"], dias=[D], ini=b["ini"], fin=b["fin"], duro=not b.get("negociable", True),
                                categoria=b.get("categoria")))
    return out


# horarios
def bloques(paralelo):
    for h in paralelo["horarios"]:
        for d in h["dias"]:
            yield d, mins(h["ini"]), mins(h["fin"])


def choca(b1, b2):
    return b1[0] == b2[0] and b1[1] < b2[2] and b2[1] < b1[2]


def solape(b1, b2):
    return max(0, min(b1[2], b2[2]) - max(b1[1], b2[1])) if b1[0] == b2[0] else 0


def evaluar(combo, con_pasantia=True, preferidos=None, pesos=PESOS, fijos_perfil=None, traza=None):
    """combo: lista de (materia, paralelo). Devuelve puntaje, desglose, semana y sesiones con aula y docente.
    Si se pasa traza, anota cada paso de la revision para animarla."""
    preferidos = preferidos or {}
    clases, sesiones = [], []
    for mat, par in combo:
        for h in par["horarios"]:
            for d in h["dias"]:
                c = (d, mins(h["ini"]), mins(h["fin"]), mat["sigla"])
                for prev in clases:
                    if choca(prev, c):
                        if traza is not None:
                            traza.append(dict(paso="choque", a=f"{prev[3]}", b=f"{mat['sigla']} {par['paralelo']}", dia=d, ini=h["ini"], fin=h["fin"]))
                        return None
                clases.append(c)
                sesiones.append(dict(sigla=mat["sigla"], materia=mat["nombre"], paralelo=par["paralelo"], docente=par.get("docente"),
                                     dia=d, ini=h["ini"], fin=h["fin"], aula=h.get("aula", ""), extra=len(par["horarios"]) > 1 and h is not par["horarios"][0]))
                if traza is not None:
                    traza.append(dict(paso="coloca", sigla=mat["sigla"], paralelo=par["paralelo"], dia=d, ini=h["ini"], fin=h["fin"]))
    fijos = fijos_perfil if fijos_perfil is not None else FIJOS + (PASANTIA if con_pasantia else [])
    desglose, cuentas = {}, {}

    def sumar(k, v, n=1):
        desglose[k] = round(desglose.get(k, 0) + v, 2)
        cuentas[k] = round(cuentas.get(k, 0) + n, 2)

    choques = []
    for f in fijos:
        for d in f["dias"]:
            fb = (d, mins(f["ini"]), mins(f["fin"]))
            for c in clases:
                m = solape(c, fb)
                if m:
                    if f.get("duro"):
                        if traza is not None:
                            traza.append(dict(paso="choque_fijo", a=c[3], b=f["nombre"], dia=d, ini=hhmm(c[1]), fin=hhmm(c[2])))
                        return None
                    k = "choque_ingles" if f.get("categoria") == "ingles" else "hora_choque"
                    sumar(k, pesos[k] * m / 60, m / 60)
                    choques.append(dict(sigla=c[3], con=f["nombre"], dia=d, ini=hhmm(max(c[1], fb[1])), fin=hhmm(min(c[2], fb[2]))))
    semana = {d: sorted([c for c in clases if c[0] == d], key=lambda c: c[1]) for d in DIAS}
    dias_u = [d for d in DIAS if semana[d]]
    muertas = 0
    for d in dias_u:
        cs = semana[d]
        for x, y in zip(cs, cs[1:]):
            hueco = (y[1] - x[2]) / 60
            if hueco <= 0:
                continue
            if hueco <= 1:
                sumar("hueco_corto", pesos["hueco_corto"] * hueco, hueco)
            elif hueco <= 3:
                sumar("hora_muerta", pesos["hora_muerta"] * hueco, hueco)
                muertas += hueco
            else:
                sumar("puente_largo", pesos["puente_largo"])
        if cs[0][1] < 9 * 60:
            sumar("temprano", pesos["temprano"])
        if cs[-1][2] > 20 * 60:
            sumar("tarde", pesos["tarde"])
    if semana["VIERNES"]:
        sumar("viernes", pesos["viernes"])
    if semana["SABADO"]:
        sumar("sabado", pesos["sabado"])
    sumar("dia_en_la_u", pesos["dia_en_la_u"] * len(dias_u), len(dias_u))
    favs = 0
    for mat, par in combo:
        if preferidos.get(mat["sigla"]) and par["paralelo"] == preferidos[mat["sigla"]]:
            sumar("docente_preferido", pesos["docente_preferido"])
            favs += 1
    bruto = sum(desglose.values())
    if traza is not None:
        traza.append(dict(paso="valida", puntaje=round(bruto, 2)))
    horas = sum(c[2] - c[1] for c in clases) / 60
    return dict(puntaje=round(bruto, 2), puntaje_100=max(0, min(100, round(100 + bruto))), desglose=desglose, cuentas=cuentas,
                explicacion=[dict(clave=k, texto=ETIQUETAS.get(k, k), cantidad=cuentas[k], puntos=v) for k, v in desglose.items()],
                semana={d: [(c[3], hhmm(c[1]), hhmm(c[2])) for c in semana[d]] for d in DIAS},
                sesiones=sesiones, choques=choques,
                resumen=dict(dias_u=len(dias_u), horas_clase=round(horas, 1), horas_choque=round(sum(mins(c["fin"]) - mins(c["ini"]) for c in choques) / 60, 1),
                             horas_muertas=round(muertas, 1), viernes_libre=not semana["VIERNES"], favoritos=favs,
                             primera=min((hhmm(c[1]) for c in clases), default=""), ultima=max((hhmm(c[2]) for c in clases), default="")),
                eleccion={mat["sigla"]: dict(paralelo=par["paralelo"], docente=par.get("docente"), materia=mat["nombre"]) for mat, par in combo})


PERSPECTIVAS = [("Recomendada", lambda r: r["puntaje"]),
                ("Viernes libre", lambda r: r["puntaje"] if r["resumen"]["viernes_libre"] else None),
                ("Menos choques con pasantia y trabajo", lambda r: -r["resumen"]["horas_choque"] * 100 + r["puntaje"]),
                ("Mas docentes preferidos", lambda r: r["resumen"]["favoritos"] * 100 + r["puntaje"] if r["resumen"]["favoritos"] else None),
                ("Menos dias en la U", lambda r: -r["resumen"]["dias_u"] * 100 + r["puntaje"]),
                ("Sin horas muertas", lambda r: r["puntaje"] if r["resumen"]["horas_muertas"] == 0 else None)]


def _clave(r):
    return tuple(sorted((k, v["paralelo"]) for k, v in r["eleccion"].items()))


def elegir_variadas(res, top):
    """La mejor de cada perspectiva y luego las siguientes mejores, sin repetir combinaciones."""
    elegidas, vistas = [], {}
    for nombre, f in PERSPECTIVAS:
        cand = [(f(r), r) for r in res if f(r) is not None]
        if not cand:
            continue
        mejor = max(cand, key=lambda x: x[0])[1]
        k = _clave(mejor)
        if k in vistas:
            vistas[k]["perspectivas"].append(nombre)
        else:
            mejor = dict(mejor, perspectivas=[nombre])
            vistas[k] = mejor
            elegidas.append(mejor)
    for r in res:
        if len(elegidas) >= top:
            break
        if _clave(r) not in vistas:
            r = dict(r, perspectivas=[])
            vistas[_clave(r)] = r
            elegidas.append(r)
    return elegidas


def combinaciones(materias, elegidas, con_pasantia=True, preferidos=None, excluir=None, top=10, prioritarias=(), fijos_perfil=None):
    """materias: salida de horarios.leer()['materias'].
    elegidas: siglas que quiere tomar. excluir: {sigla: [paralelos sin cupo]}."""
    excluir = excluir or {}
    por_sigla = {m["sigla"]: m for m in materias}
    sel = [por_sigla[s] for s in elegidas if s in por_sigla and por_sigla[s]["paralelos"]]
    faltantes = [s for s in elegidas if s not in por_sigla]
    revisadas = [0]

    def buscar(conjunto, quitadas=()):
        opciones = [[(m, p) for p in m["paralelos"] if p["paralelo"] not in excluir.get(m["sigla"], []) and p["horarios"]] for m in conjunto]
        res = []
        for combo in itertools.product(*opciones):
            revisadas[0] += 1
            r = evaluar(list(combo), con_pasantia, preferidos, fijos_perfil=fijos_perfil)
            if r:
                if quitadas:
                    r["sin_entrar"] = [m["sigla"] for m in quitadas]
                    r["desglose"]["materia_fuera"] = PESOS["materia_fuera"] * len(quitadas)
                    r["explicacion"].append(dict(clave="materia_fuera", texto=ETIQUETAS["materia_fuera"], cantidad=len(quitadas),
                                                 puntos=PESOS["materia_fuera"] * len(quitadas)))
                    r["puntaje"] = round(r["puntaje"] + PESOS["materia_fuera"] * len(quitadas), 2)
                    r["puntaje_100"] = max(0, min(100, round(100 + r["puntaje"])))
                res.append(r)
        res.sort(key=lambda r: -r["puntaje"])
        return res

    res = buscar(sel)
    if not res and sel:
        # Si no entra todo, se prueba quitando la menor cantidad de materias no prioritarias
        candidatas = [m for m in sel if m["sigla"] not in prioritarias]
        for k in range(1, len(candidatas) + 1):
            for quitar in itertools.combinations(candidatas, k):
                res.extend(buscar([m for m in sel if m not in quitar], quitar))
            if res:
                break
        res.sort(key=lambda r: -r["puntaje"])
    return dict(opciones=elegir_variadas(res, top), total_validas=len(res), revisadas=revisadas[0], no_ofertadas=faltantes)


def trazar(materias, elegidas, preferidos=None, fijos_perfil=None, maximo=60):
    """Recorrido de la busqueda para la demostracion en vivo: cada combinacion probada, donde choca o su puntaje."""
    por_sigla = {m["sigla"]: m for m in materias}
    sel = [por_sigla[s] for s in elegidas if s in por_sigla and por_sigla[s]["paralelos"]]
    opciones = [[(m, p) for p in m["paralelos"] if p["horarios"]] for m in sel]
    pasos = []
    for i, combo in enumerate(itertools.product(*opciones)):
        if i >= maximo:
            break
        t = []
        r = evaluar(list(combo), preferidos=preferidos, fijos_perfil=fijos_perfil, traza=t)
        pasos.append(dict(eleccion={m["sigla"]: p["paralelo"] for m, p in combo}, eventos=t,
                          puntaje=r["puntaje"] if r else None, puntaje_100=r["puntaje_100"] if r else None,
                          desglose=r["desglose"] if r else None, sesiones=r["sesiones"] if r else None))
    return dict(materias=[dict(sigla=m["sigla"], nombre=m["nombre"], paralelos=[dict(paralelo=p["paralelo"], docente=p.get("docente"),
                                                                                       horarios=p["horarios"]) for p in m["paralelos"]]) for m in sel],
                fijos=fijos_perfil or [], pasos=pasos)


def plan_b(materias, elegidas, recomendada, con_pasantia=True, preferidos=None, fijos_perfil=None):
    """Para cada materia con mas de un paralelo, la mejor opcion si el paralelo recomendado se llena."""
    planes = {}
    por_sigla = {m["sigla"]: m for m in materias}
    for s, info in recomendada["eleccion"].items():
        if len(por_sigla[s]["paralelos"]) < 2:
            continue
        r = combinaciones(materias, elegidas, con_pasantia, preferidos, excluir={s: [info["paralelo"]]}, top=1, fijos_perfil=fijos_perfil)
        if r["opciones"]:
            r["opciones"][0].pop("sesiones", None)
        planes[s] = r["opciones"][0] if r["opciones"] else None
    return planes


def materias_con_varios_docentes(materias):
    return [dict(sigla=m["sigla"], nombre=m["nombre"],
                 opciones=[dict(paralelo=p["paralelo"], docente=p["docente"] or "Por confirmar") for p in m["paralelos"]])
            for m in materias if len(m["paralelos"]) > 1]


def aprender_pesos(pesos, elegida, mostradas, eta=0.3):
    """Ajuste de preferencias: si elige una opcion que no era la primera, sube el peso de lo que
    esa opcion tiene de distinto. Aprendizaje por preferencias pareadas."""
    nuevos = dict(pesos)
    for otra in mostradas:
        if otra is elegida:
            continue
        for k in set(elegida["desglose"]) | set(otra["desglose"]):
            dif = elegida["desglose"].get(k, 0) - otra["desglose"].get(k, 0)
            base = k if k in nuevos else None
            if base and dif:
                nuevos[base] = round(nuevos[base] + eta * (1 if dif > 0 else -1) * abs(nuevos[base]) * 0.1, 3)
    return nuevos
