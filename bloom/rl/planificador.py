"""Agente planificador de la semana.

Problema: hay bloques fijos (U, pasantia, trabajo, ingles, iglesia, eventos) y tareas
flexibles (estudio, gym, quehaceres, preparacion, ocio, repasos de examen). El agente
coloca las flexibles una por una en la semana.

MDP
  Episodio   una semana con eventos, examenes y pasantia aleatorios.
  Estado     (tipo de tarea, cuantas del mismo tipo ya coloco, franja de la anterior
             del mismo tipo, dias desde la anterior, escasez de huecos buenos).
             7 x 4 x 7 x 4 x 3 = 2352 estados.
  Accion     (dia, franja). 7 x 6 = 42 acciones. La hora exacta es el primer hueco
             libre de esa franja que alcanza para la duracion de la tarea.
  Reglas     mascara: dia permitido, hueco libre suficiente, termina antes de dormir,
             maximo 1 gym por dia, maximo 4 bloques de estudio por dia, repasos antes del examen.
  Recompensa si la persona simulada cumple el bloque, +valor de la tarea; si no, -0.25 x valor.
             Castigos por terminar despues de las 22:00, gym en dias seguidos y tareas sin lugar.
             Bono semanal si el estudio planificado llega a la meta.
"""
import copy
import math
import random

import numpy as np

from .coach import DIAS, _min, perfil_efectivo

SLOT_MIN = 30
INICIO = 5 * 60
N_SLOTS = 36  # 05:00 a 23:00
FRANJAS = [(0, 4), (4, 14), (14, 20), (20, 26), (26, 32), (32, 36)]
NOMBRES_FRANJA = ["Madrugada 05-07", "Manana 07-12", "Mediodia 12-15", "Tarde 15-18", "Noche 18-21", "Noche tardia 21-23"]
TIPOS_PLAN = ["estudio", "gym", "hogar", "cachorros", "preparacion", "ocio", "repaso"]
VALOR = dict(estudio=1.0, gym=1.0, hogar=0.6, cachorros=0.7, preparacion=0.6, ocio=0.4, repaso=1.5)
ORDEN = dict(repaso=0, gym=1, hogar=2, cachorros=2, preparacion=3, estudio=4, ocio=5)
NA_P = 7 * 6
NS_P = len(TIPOS_PLAN) * 4 * 7 * 4 * 3


def hhmm(slot):
    m = INICIO + slot * SLOT_MIN
    return f"{m // 60:02d}:{m % 60:02d}"


def a_slot(hora, arriba=False):
    m = _min(hora) - INICIO
    return max(0, min(N_SLOTS, (m + (SLOT_MIN - 1 if arriba else 0)) // SLOT_MIN))


def franja_de(slot):
    for f, (a, b) in enumerate(FRANJAS):
        if a <= slot < b:
            return f
    return 5


class PersonaPlan:
    """Persona simulada para el planificador. Sus parametros son ocultos para el agente."""

    def __init__(self, rng, real=False):
        if real:
            self.mu, self.w, self.noche = 10.5, 5.5, 0.7
            self.pref = {t: [0.0] * 6 for t in TIPOS_PLAN}
            self.pref["gym"] = [-1.0, -0.3, -0.2, 0.3, 0.5, -0.2]
            self.pref["hogar"] = [-0.6, 0.6, 0.2, 0.0, -0.4, -0.8]
            self.pref["estudio"] = [0.5, 0.4, 0.3, 0.1, -0.2, -0.3]
        else:
            self.mu, self.w, self.noche = rng.uniform(7.5, 19.5), rng.uniform(3.5, 6.0), rng.uniform(0.2, 1.1)
            self.pref = {t: [rng.gauss(0, 0.45) for _ in range(6)] for t in TIPOS_PLAN}
        self.base = dict(estudio=0.4, gym=0.2, hogar=0.9, cachorros=1.2, preparacion=1.0, ocio=1.5, repaso=0.8)

    def energia(self, hora):
        return math.exp(-((hora - self.mu) ** 2) / (2 * self.w * self.w))

    def p_cumplir(self, tipo, dia, ini, fin, carga, gap_dias, consecutivo):
        h0, h1 = 5 + ini * 0.5, 5 + fin * 0.5
        z = (self.base[tipo] + 1.3 * self.energia(h0) + self.pref[tipo][franja_de(ini)]
             - self.noche * max(0.0, h1 - 21.0) * (0.5 + carga / 12) - 0.25 * max(0, carga - 8) / 3)
        if tipo == "gym" and gap_dias == 1:
            z -= 0.8
        if tipo == "estudio" and consecutivo >= 2:
            z -= 0.5
        if dia >= 5:
            z += 0.2
        return 1 / (1 + math.exp(-z))


def construir_semana(perfil, eventos=(), quitar=()):
    """Ocupacion de 30 minutos por dia. eventos: dict(dia, ini, fin, titulo). quitar: ids de bloques fijos a ignorar."""
    despertar = [perfil["despertar_finde"] if d in ("sabado", "domingo") else perfil["despertar"] for d in DIAS]
    dormir = a_slot(perfil["dormir"])
    ocup, carga, fijos = [], [], []
    for i, d in enumerate(DIAS):
        o = [False] * N_SLOTS
        for s in range(0, a_slot(despertar[i], arriba=True)):
            o[s] = True
        for s in range(dormir, N_SLOTS):
            o[s] = True
        horas = 0.0
        for b in perfil["semana"][d]:
            if b.get("id") in quitar or (d, b.get("id")) in quitar or (i, b.get("id")) in quitar:
                continue
            if b["tipo"] != "paralelo":
                for s in range(a_slot(b["ini"]), a_slot(b["fin"], arriba=True)):
                    o[s] = True
                horas += (_min(b["fin"]) - _min(b["ini"])) / 60
            fijos.append(dict(dia=i, ini=b["ini"], fin=b["fin"], titulo=b["act"], tipo=b["tipo"],
                              categoria=b.get("categoria", ""), id=b.get("id", ""), negociable=b.get("negociable", True)))
        for e in eventos:
            if e["dia"] == i:
                for s in range(a_slot(e["ini"]), a_slot(e["fin"], arriba=True)):
                    o[s] = True
                horas += (_min(e["fin"]) - _min(e["ini"])) / 60
                fijos.append(dict(dia=i, ini=e["ini"], fin=e["fin"], titulo=e.get("titulo", "Evento"), tipo="evento",
                                  categoria=e.get("categoria", "evento"), id=e.get("id", ""), negociable=False))
        ocup.append(o)
        carga.append(horas)
    return ocup, carga, fijos, dormir


def tareas_semana(perfil, examenes=()):
    """Lista ordenada de tareas a colocar. examenes: lista de (dia_examen, titulo)."""
    tareas = []
    for f in perfil.get("flexibles", []):
        dias = [DIAS.index(d) for d in f["dias"]]
        if f["tipo"] == "estudio":
            for d in dias:
                for k in range(f["veces"]):
                    tareas.append(dict(id=f"{f['id']}_{d}_{k}", nombre=f["nombre"], tipo="estudio", dur=f["dur_min"] // SLOT_MIN,
                                       dias=[d], grupo=d))
        else:
            for k in range(f["veces"]):
                tareas.append(dict(id=f"{f['id']}_{k}", nombre=f["nombre"], tipo=f["tipo"], dur=max(1, f["dur_min"] // SLOT_MIN),
                                   dias=dias, grupo=f["id"]))
    for j, (dia, titulo) in enumerate(examenes):
        dias = [d for d in range(max(0, dia - 3), dia)] or [max(0, dia - 1)]
        for k in range(3):
            tareas.append(dict(id=f"repaso_{j}_{k}", nombre=f"Repaso para {titulo}", tipo="repaso", dur=1, dias=dias, grupo=f"rep{j}"))
    tareas.sort(key=lambda t: (ORDEN[t["tipo"]], t["dias"][0]))
    return tareas


class SemanaPlanEnv:
    def __init__(self, perfil, rng, esperada=False):
        self.base = perfil
        self.rng = rng
        self.traza = None
        # esperada=True usa la recompensa esperada del simulador en vez de una muestra.
        # Es una tecnica de reduccion de varianza para entrenar; la evaluacion siempre muestrea.
        self.esperada = esperada

    # generacion aleatoria de semanas para entrenar
    def semana_aleatoria(self):
        rng = self.rng
        perfil = perfil_efectivo(self.base, rng.random() > 0.25)
        eventos = []
        for _ in range(min(4, int(rng.expovariate(1 / 1.5)))):
            d = rng.randrange(7)
            h = rng.randrange(8, 20)
            eventos.append(dict(dia=d, ini=f"{h:02d}:00", fin=f"{min(22, h + rng.choice([1, 2, 3])):02d}:00", titulo="Evento"))
        examenes = [(rng.randrange(1, 6), "examen")] if rng.random() < 0.35 else []
        return perfil, eventos, examenes

    def reset(self, persona, semana=None):
        self.persona = persona
        perfil, eventos, examenes = semana or self.semana_aleatoria()
        self.perfil = perfil
        self.ocup, self.carga, self.fijos, self.dormir = construir_semana(perfil, eventos)
        self.tareas = tareas_semana(perfil, examenes)
        self.i = 0
        self.colocadas = []
        self.ult = {}
        self.cuenta = {}
        self.m = dict(retorno=0.0, colocadas=0, sin_lugar=0, cumplidas=0, estudio_min=0, gym_seguidos=0, tarde=0,
                      prob_media=0.0)
        return self._siguiente()

    def _contexto(self, t):
        clave = (t["tipo"], t["grupo"]) if t["tipo"] == "estudio" else (t["tipo"], "")
        k = min(3, self.cuenta.get(clave, 0))
        prev = self.ult.get(clave)
        pf = 6 if prev is None else prev[1]
        gap = 0 if prev is None else (1 if prev[0] == t["dias"][0] and t["tipo"] == "estudio" else min(3, 1 + max(0, min(t["dias"]) - prev[0])))
        return k, pf, gap, clave

    def estado(self):
        t = self.tareas[self.i]
        k, pf, gap, _ = self._contexto(t)
        return (((TIPOS_PLAN.index(t["tipo"]) * 4 + k) * 7 + pf) * 4 + gap) * 3 + self.escasez(t)

    def escasez(self, t):
        """Cuantos huecos de dia (07:00 a 18:00) quedan libres en los dias permitidos de la tarea."""
        libres = sum(1 for d in t["dias"] for x in range(4, 26) if not self.ocup[d][x])
        return 0 if libres < 4 else (1 if libres <= 12 else 2)

    def hueco(self, d, f, dur):
        a, b = FRANJAS[f]
        o = self.ocup[d]
        for s in range(a, b):
            if s + dur <= self.dormir and all(not o[x] for x in range(s, s + dur)):
                return s
        return None

    def permitidas(self):
        t = self.tareas[self.i]
        acc = []
        for d in t["dias"]:
            n_dia = [c for c in self.colocadas if c["dia"] == d]
            if t["tipo"] == "gym" and any(c["tipo"] == "gym" for c in n_dia):
                continue
            if t["tipo"] == "estudio" and sum(c["tipo"] == "estudio" for c in n_dia) >= 4:
                continue
            for f in range(6):
                if self.hueco(d, f, t["dur"]) is not None:
                    acc.append(d * 6 + f)
        return acc

    def _siguiente(self):
        r = 0.0
        while self.i < len(self.tareas):
            acc = self.permitidas()
            if acc:
                return r, self.estado(), acc, False
            t = self.tareas[self.i]
            if t["tipo"] == "estudio" and not t.get("compensa"):
                # Si un dia no alcanza, el bloque se compensa el fin de semana.
                self.tareas.append(dict(t, id=t["id"] + "_comp", dias=[5, 6], grupo="comp", compensa=True,
                                        nombre="Estudio de compensacion"))
                self.i += 1
                continue
            r -= VALOR[t["tipo"]]
            self.m["sin_lugar"] += 1
            if self.traza is not None:
                self.traza.append(dict(tarea=t["nombre"], tipo=t["tipo"], dia=None, ini=None, fin=None, r=-VALOR[t["tipo"]],
                                       cumplio=None, p=None))
            self.i += 1
        meta = self.base["estudio_meta_min"] * 7
        if self.m["estudio_min"] >= meta:
            r += 3.0
        elif self.m["estudio_min"] >= 0.8 * meta:
            r += 1.0
        return r, None, None, True

    def step(self, a):
        t = self.tareas[self.i]
        d, f = divmod(a, 6)
        s = self.hueco(d, f, t["dur"])
        fin = s + t["dur"]
        for x in range(s, fin):
            self.ocup[d][x] = True
        k, pf, gap, clave = self._contexto(t)
        prev = self.ult.get(clave)
        gap_dias = None if prev is None else d - prev[0]
        consecutivo = 0
        if t["tipo"] == "estudio":
            consecutivo = sum(1 for c in self.colocadas if c["dia"] == d and c["tipo"] == "estudio" and (c["fin"] == s or c["ini"] == fin))
        p = self.persona.p_cumplir(t["tipo"], d, s, fin, self.carga[d], gap_dias, consecutivo)
        cumple = self.rng.random() < p
        v = VALOR[t["tipo"]]
        r = (p * v - (1 - p) * 0.25 * v) if self.esperada else (v if cumple else -0.25 * v)
        if fin > a_slot("22:00"):
            r -= 0.5
            self.m["tarde"] += 1
        if t["tipo"] == "gym" and gap_dias is not None and abs(gap_dias) == 1:
            r -= 0.3
            self.m["gym_seguidos"] += 1
        self.colocadas.append(dict(id=t["id"], nombre=t["nombre"], tipo=t["tipo"], dia=d, ini=s, fin=fin, franja=f,
                                   p=round(p, 3), s=self.estado(), a=a))
        self.ult[clave] = (d, f)
        self.cuenta[clave] = self.cuenta.get(clave, 0) + 1
        self.m["colocadas"] += 1
        self.m["cumplidas"] += int(cumple)
        self.m["prob_media"] += p
        if t["tipo"] in ("estudio", "repaso"):
            self.m["estudio_min"] += t["dur"] * SLOT_MIN
        if self.traza is not None:
            self.traza.append(dict(tarea=t["nombre"], tipo=t["tipo"], dia=d, ini=hhmm(s), fin=hhmm(fin), r=round(r, 3),
                                   cumplio=bool(cumple), p=round(p, 3), franja=f))
        self.i += 1
        r2, s2, acc2, terminado = self._siguiente()
        r += r2
        self.m["retorno"] += r
        if terminado:
            self.m["prob_media"] /= max(1, self.m["colocadas"])
        return r, s2, acc2, terminado


# politicas
def egreedy(fila, acc, eps, rng):
    if rng.random() < eps:
        return acc[rng.randrange(len(acc))]
    return max(acc, key=lambda a: fila[a])


def entrenar_plan(alg, env, n_ep, seed, alpha=0.5, gamma=0.9, eps0=1.0, eps_min=0.05, frac=0.6, alpha_min=0.03,
                  Q=None, al_checkpoint=None, checkpoints=(), persona_fija=None, semana_fija=None):
    """persona_fija y semana_fija sirven para la adaptacion en vivo a una persona concreta."""
    rng = random.Random(seed)
    env.rng = rng
    Q = np.zeros((NS_P, NA_P)) if Q is None else Q
    N = np.zeros((NS_P, NA_P), dtype=np.int32)
    hist = {k: np.zeros(n_ep) for k in ("retorno", "prob_media", "sin_lugar", "tarde", "gym_seguidos", "td_abs", "eps")}
    checkpoints = set(checkpoints)
    for ep in range(n_ep):
        eps = max(eps_min, eps0 - (eps0 - eps_min) * ep / (frac * n_ep))
        if ep in checkpoints and al_checkpoint:
            al_checkpoint(ep, Q, eps)
        persona = persona_fija or PersonaPlan(rng)
        r0, s, acc, fin = env.reset(persona, copy.deepcopy(semana_fija) if semana_fija else None)
        a = egreedy(Q[s], acc, eps, rng) if not fin else None
        td, pasos = 0.0, 0
        while not fin:
            r, s2, acc2, fin = env.step(a)
            if fin:
                obj, a2 = r, None
            else:
                a2 = egreedy(Q[s2], acc2, eps, rng)
                if alg == "sarsa":
                    obj = r + gamma * Q[s2, a2]
                elif alg == "esarsa":
                    vals = [Q[s2, x] for x in acc2]
                    obj = r + gamma * ((1 - eps) * max(vals) + eps * sum(vals) / len(vals))
                else:
                    obj = r + gamma * max(Q[s2, x] for x in acc2)
            N[s, a] += 1
            lr = max(alpha_min, alpha / math.sqrt(N[s, a]))
            delta = obj - Q[s, a]
            Q[s, a] += lr * delta
            td += abs(delta)
            pasos += 1
            s, a = s2, a2
        for k in ("retorno", "prob_media", "sin_lugar", "tarde", "gym_seguidos"):
            hist[k][ep] = env.m[k]
        hist["td_abs"][ep] = td / max(1, pasos)
        hist["eps"][ep] = eps
    return Q, hist


def pol_q(Q):
    return lambda env, s, acc, rng: max(acc, key=lambda a: Q[s, a])


def pol_aleatoria(env, s, acc, rng):
    return acc[rng.randrange(len(acc))]


def pol_primero_libre(env, s, acc, rng):
    """Lo que haria una agenda comun: el primer hueco libre en orden de dia y hora."""
    return min(acc)


def pol_codiciosa(env, s, acc, rng):
    """Heuristica de sentido comun: la franja con mas energia promedio, de dia y temprano."""
    pref = [2, 0, 1, 3, 4, 5]
    return min(acc, key=lambda a: (pref.index(a % 6), a // 6))


def evaluar_plan(politica, env, personas, semanas, seed=7):
    rng = random.Random(seed)
    env.rng = rng
    filas = []
    for persona, semana in zip(personas, semanas):
        r0, s, acc, fin = env.reset(persona, copy.deepcopy(semana))
        while not fin:
            s, acc, fin = env.step(politica(env, s, acc, rng))[1:]
        filas.append(dict(env.m))
    return filas


def planificar(Q, perfil, eventos=(), examenes=(), quitar=(), explicar=True):
    """Uso real en la app: plan determinista de la semana con la politica aprendida."""
    env = SemanaPlanEnv(perfil, random.Random(0))
    env.persona = PersonaPlan(random.Random(0), real=True)
    env.perfil = perfil
    env.ocup, env.carga, env.fijos, env.dormir = construir_semana(perfil, eventos, quitar)
    env.tareas = tareas_semana(perfil, examenes)
    env.i, env.colocadas, env.ult, env.cuenta = 0, [], {}, {}
    env.m = dict(retorno=0.0, colocadas=0, sin_lugar=0, cumplidas=0, estudio_min=0, gym_seguidos=0, tarde=0, prob_media=0.0)
    bloques, sin_lugar = [], []
    while env.i < len(env.tareas):
        acc = env.permitidas()
        t = env.tareas[env.i]
        if not acc:
            if t["tipo"] == "estudio" and not t.get("compensa"):
                env.tareas.append(dict(t, id=t["id"] + "_comp", dias=[5, 6], grupo="comp", compensa=True,
                                       nombre="Estudio de compensacion"))
            else:
                sin_lugar.append(t["nombre"])
            env.i += 1
            continue
        s = env.estado()
        a = max(acc, key=lambda x: Q[s, x])
        d, f = divmod(a, 6)
        ini = env.hueco(d, f, t["dur"])
        fin = ini + t["dur"]
        for x in range(ini, fin):
            env.ocup[d][x] = True
        k, pf, gap, clave = env._contexto(t)
        env.ult[clave] = (d, f)
        env.cuenta[clave] = env.cuenta.get(clave, 0) + 1
        env.colocadas.append(dict(dia=d, ini=ini, fin=fin, tipo=t["tipo"]))
        alternativas = sorted(acc, key=lambda x: -Q[s, x])[:4] if explicar else []
        bloques.append(dict(id=t["id"], titulo=t["nombre"], tipo=t["tipo"], dia=d, ini=hhmm(ini), fin=hhmm(fin),
                            franja=NOMBRES_FRANJA[f], s=int(s), a=int(a), q=round(float(Q[s, a]), 3),
                            alternativas=[dict(dia=DIAS[x // 6], franja=NOMBRES_FRANJA[x % 6], q=round(float(Q[s, x]), 3))
                                          for x in alternativas]))
        env.i += 1
    estudio = sum((_min(b["fin"]) - _min(b["ini"])) for b in bloques if b["tipo"] in ("estudio", "repaso"))
    return dict(fijos=env.fijos, bloques=bloques, sin_lugar=sin_lugar, estudio_min=estudio,
                meta_estudio=perfil["estudio_meta_min"] * 7)
