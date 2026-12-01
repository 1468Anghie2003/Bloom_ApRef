"""Malla curricular como grafo dirigido de prerrequisitos.

estado()       clasifica cada materia: aprobada, en curso, simulada, disponible o bloqueada.
recomendar()   ordena las materias disponibles por cuanto destraban, su ruta critica y prioridad.
ruta_minima()  cuantos semestres faltan como minimo si se toman hasta k materias por semestre.
"""
import json

from .. import rutas


def cargar(mencion="ia_ciencia_datos"):
    with open(rutas.MENCIONES / f"{mencion}.json", encoding="utf-8") as f:
        return json.load(f)


def menciones():
    out = []
    for p in sorted(rutas.MENCIONES.glob("*.json")):
        j = json.load(open(p, encoding="utf-8"))
        out.append(dict(id=j["id"], nombre=j["nombre"], verificada=j.get("verificada", False), materias=len(j["materias"])))
    return out


def todas(malla):
    return malla["materias"] + [dict(e, semestre="E") for e in malla.get("electivas", [])]


def semestre_vencido(n, aprobadas, malla):
    return all(m["sigla"] in aprobadas for m in malla["materias"]
               if isinstance(m["semestre"], int) and m["semestre"] <= n and not m["sigla"].startswith("ELE"))


def cumple(req, aprobadas, malla):
    if req.startswith("SEM:"):
        return semestre_vencido(int(req[4:]), aprobadas, malla)
    return req in aprobadas


def _electivas_cubiertas(malla, aprobadas):
    return sum(1 for e in malla.get("electivas", []) if e["sigla"] in aprobadas)


def dependientes(malla):
    dep = {m["sigla"]: [] for m in todas(malla)}
    for m in todas(malla):
        for r in m["prerrequisitos"]:
            if r in dep:
                dep[r].append(m["sigla"])
    return dep


def profundidad(malla):
    """Largo de la cadena mas larga que cuelga de cada materia. Mayor valor, mas urgente."""
    dep = dependientes(malla)
    memo = {}

    def prof(s):
        if s not in memo:
            memo[s] = 1 + max((prof(x) for x in dep.get(s, [])), default=0)
        return memo[s]
    return {s: prof(s) for s in dep}


def estado(malla, aprobadas, en_curso=(), simuladas=(), suponer_en_curso=False):
    aprob = set(aprobadas) | set(simuladas) | (set(en_curso) if suponer_en_curso else set())
    dep = dependientes(malla)
    prof = profundidad(malla)
    n_elect = _electivas_cubiertas(malla, aprob)
    salida = []
    for m in todas(malla):
        faltan = [r for r in m["prerrequisitos"] if not cumple(r, aprob, malla)]
        s = m["sigla"]
        if s in aprobadas:
            e = "aprobada"
        elif s in simuladas:
            e = "simulada"
        elif s in en_curso:
            e = "en_curso"
        elif s.startswith("ELE") and int(s.split("-")[1]) <= n_elect:
            e = "aprobada"
        elif not faltan:
            e = "disponible"
        else:
            e = "bloqueada"
        salida.append(dict(m, estado=e, faltan=faltan, desbloquea=dep.get(s, []), profundidad=prof.get(s, 1)))
    base = [x for x in salida if x["semestre"] != "E"]
    hechas = sum(1 for x in base if x["estado"] in ("aprobada", "simulada"))
    return dict(materias=salida, aprobadas=hechas, total=len(base), porcentaje=round(100 * hechas / len(base), 1))


def recomendar(malla, aprobadas, en_curso=(), prioridades=(), areas_favoritas=("estadistica", "ia", "datos"), n=6):
    """Materias recomendadas para el proximo semestre suponiendo que aprueba lo que cursa."""
    est = estado(malla, aprobadas, en_curso, suponer_en_curso=True)
    puntajes = []
    for m in est["materias"]:
        if m["estado"] != "disponible" or m["sigla"].startswith("ELE"):
            continue
        razones = []
        p = 3.0 * m["profundidad"]
        if m["profundidad"] > 1:
            razones.append(f"abre una cadena de {m['profundidad'] - 1} materia{'s' if m['profundidad'] > 2 else ''}")
        if m["desbloquea"]:
            p += 2.0 * len(m["desbloquea"])
            razones.append("habilita " + ", ".join(m["desbloquea"][:3]))
        if isinstance(m["semestre"], int):
            p += max(0, 10 - m["semestre"])
        if m["sigla"] in prioridades:
            p += 15
            razones.append("la marcaste como prioridad")
        if m.get("area") in areas_favoritas:
            p += 4
            razones.append(f"es del area {m['area']}")
        puntajes.append(dict(sigla=m["sigla"], nombre=m["nombre"], semestre=m["semestre"], puntaje=round(p, 1), razones=razones))
    puntajes.sort(key=lambda x: -x["puntaje"])
    return puntajes[:n], puntajes


def ruta_minima(malla, aprobadas, en_curso=(), por_semestre=6):
    """Simulacion codiciosa: cada semestre toma las disponibles de mayor profundidad hasta el tope."""
    aprob = set(aprobadas) | set(en_curso)
    plan = []
    pendientes = [m for m in malla["materias"] if m["sigla"] not in aprob]
    electivas = [e["sigla"] for e in malla.get("electivas", []) if e["sigla"] not in aprob]
    prof = profundidad(malla)
    seguridad = 0
    while pendientes and seguridad < 20:
        seguridad += 1
        disp = []
        for m in pendientes:
            if m["sigla"].startswith("ELE"):
                ok = all(cumple(r, aprob, malla) for r in m["prerrequisitos"]) and electivas
            else:
                ok = all(cumple(r, aprob, malla) for r in m["prerrequisitos"])
            if ok:
                disp.append(m)
        if not disp:
            break
        disp.sort(key=lambda m: (-prof.get(m["sigla"], 1), m["semestre"]))
        toma = disp[:por_semestre]
        for m in toma:
            aprob.add(m["sigla"])
            if m["sigla"].startswith("ELE") and electivas:
                aprob.add(electivas.pop(0))
        pendientes = [m for m in pendientes if m not in toma]
        plan.append([m["sigla"] for m in toma])
    return plan
