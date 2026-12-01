"""Entorno semanal del coach personal.

Formalizacion como MDP:
  Episodio  = una semana, de lunes 05:00 a domingo 22:00.
  Paso      = una hora en la que el agente puede decidir.
  Estado    = tipo de dia, franja horaria, agua, estudio, tareas pendientes,
              animo, avisos de hoy, propension estimada a estudiar,
              sensibilidad a la fatiga y tono que mejor funciona esta semana.
  Acciones  = silencio o un aviso de tipo agua, estudio, tarea o dormir. 5 acciones.
  Tono      = lo elige aparte un bandido de Thompson por persona, porque la
              preferencia de tono no depende del estado sino de quien es.
  Reglas    = mascara de acciones permitidas. Ver acciones_permitidas.
  Recompensa= premios por habitos cumplidos y castigos por molestar.

El usuario es simulado con parametros ocultos que el agente no ve.
"""
import copy
import json
import math

from .. import rutas
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
TIPOS = ["agua", "estudio", "tarea", "dormir"]
TONOS = ["suave", "animado", "firme"]
AGUA, ESTUDIO, TAREA, DORMIR = 0, 1, 2, 3
NA = 1 + len(TIPOS)
H0, H1 = 5, 22
NH = H1 - H0 + 1
# Franjas horarias del estado: madrugada, manana, mediodia, tarde, noche, 21h y 22h
FRANJA = [0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 5, 6]
NF = 7

# Recompensas. Valores elegidos para que estudiar pese mas que el agua
# y para que molestar tenga un costo claro. Se justifican en JUSTIFICACION.md
R_AGUA, R_ESTUDIO, R_TAREA = 0.3, 1.0, 1.0
R_AVISO, R_IGNORADO, R_MAS_TARDE = -0.05, -0.3, -1.0
R_DIA_ESTUDIO, R_DIA_AGUA = 2.0, 1.0
R_SUENO_OK, R_SUENO_MAL = 3.0, -1.0
R_SEMANA_ESTUDIO = 4.0


def accion(tipo):
    return 1 + tipo


def nombre_accion(a):
    return "silencio" if a == 0 else TIPOS[a - 1]


class SelectorTono:
    """Bandido multibrazo con muestreo de Thompson. Un brazo por tono.
    Exito: la persona cumple. Mas tarde cuenta como doble fracaso."""

    def __init__(self, modo="ts"):
        self.modo = modo
        self.reiniciar()

    def reiniciar(self):
        self.a = [1.0, 1.0, 1.0]
        self.b = [1.0, 1.0, 1.0]

    def elegir(self, rng):
        if self.modo == "fijo":
            return 1
        if self.modo == "azar":
            return rng.randrange(3)
        muestras = [rng.betavariate(self.a[k], self.b[k]) for k in range(3)]
        return muestras.index(max(muestras))

    def actualizar(self, k, resultado):
        if resultado > 0:
            self.a[k] += 1
        else:
            self.b[k] += 1 if resultado == 0 else 2

    def probabilidades(self):
        return [self.a[k] / (self.a[k] + self.b[k]) for k in range(3)]


def _min(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def cargar_perfil(ruta=None, con_pasantia=None):
    with open(ruta or rutas.perfil_ruta(), encoding="utf-8") as f:
        p = json.load(f)
    return perfil_efectivo(p, p.get("con_pasantia", True) if con_pasantia is None else con_pasantia)


def perfil_efectivo(perfil, con_pasantia=True):
    """Sin pasantia se quitan esos bloques y el viernes pasa a jornada completa de trabajo."""
    p = copy.deepcopy(perfil)
    p["con_pasantia"] = con_pasantia
    if not con_pasantia:
        for d in DIAS:
            p["semana"][d] = [b for b in p["semana"][d] if b.get("categoria") != "pasantia"]
        for d, bloques in p.get("sin_pasantia", {}).items():
            p["semana"][d] = copy.deepcopy(bloques)
    p.setdefault("tareas_por_dia", {})
    for d in DIAS:
        p["tareas_por_dia"][d] = [f["nombre"] for f in p.get("flexibles", [])
                                  if f["tipo"] in ("hogar", "cachorros", "preparacion") and d in f["dias"]]
    return p


def capacidades(perfil):
    """Capacidad por hora y dia: 2 libre, 1 micro ventana, 0 ocupado."""
    caps = []
    for d in DIAS:
        bloques = perfil["semana"][d]
        desp = _min(perfil["despertar_finde"] if d in ("sabado", "domingo") else perfil["despertar"])
        fila = []
        for h in range(H0, H1):
            ini, fin = h * 60, h * 60 + 60
            ocup = max(0, min(fin, desp) - ini)
            micro = 0
            for b in bloques:
                if b["tipo"] == "paralelo":
                    continue
                sol = max(0, min(fin, _min(b["fin"])) - max(ini, _min(b["ini"])))
                if b["tipo"] == "micro":
                    micro += sol
                else:
                    ocup += sol
            libre = 60 - ocup - micro
            if libre >= 45:
                c = 2
            elif libre + micro >= 20 and ocup <= 40:
                c = 1
            else:
                c = 0
            fila.append(c)
        fila.append(0)
        caps.append(fila)
    return caps


def generar_dia(cap_base, dia, n_tareas_base, rng):
    """Dia con incertidumbre: examen sorpresa, clase libre o imprevisto."""
    cap = list(cap_base)
    examen = 1 if rng.random() < 0.15 else 0
    if dia < 5 and rng.random() < 0.12:
        ocupadas = [i for i in range(3, 7) if cap[i] == 0]
        if ocupadas:
            i = rng.choice(ocupadas)
            cap[i] = 2
            if i + 1 < 7:
                cap[i + 1] = 2
    if rng.random() < 0.10:
        libres = [i for i in range(NH - 1) if cap[i] == 2]
        if libres:
            cap[rng.choice(libres)] = 0
    tareas = n_tareas_base + (1 if rng.random() < 0.2 else 0)
    return cap, examen, tareas


def rasgos_dia(cap, examen, tareas, dia):
    vals = cap[:NH - 1]
    return [vals.count(2), vals.count(1), vals.count(0), examen, tareas, 1 if dia >= 5 else 0]


class Usuario:
    """Persona simulada. El agente nunca ve estos parametros."""

    def __init__(self, mu, sig, pref, fat, base, sueno, animo0, nombre="simulado"):
        self.mu, self.sig, self.fat = mu, sig, fat
        m = sum(pref) / 3
        self.pref = [p - m for p in pref]
        self.base, self.sueno, self.animo0 = base, sueno, animo0
        self.rec = [math.exp(-((h - mu) ** 2) / (2 * sig * sig)) for h in range(H0, H1 + 1)]
        self.nombre = nombre
        # Lo que el sistema puede estimar de la persona con su historial,
        # mediante el predictor de cumplimiento. Aqui es una estimacion con ruido.
        self.est_prop = base[ESTUDIO]
        self.est_fat = fat

    def observable(self):
        p = 0 if self.est_prop < -0.52 else (1 if self.est_prop < -0.08 else 2)
        f = 1 if self.est_fat > 0.55 else 0
        return p, f


def muestrear_usuario(rng, desplazado=False):
    """Poblacion de entrenamiento. desplazado=True crea personas distintas para probar adaptacion."""
    mu = rng.uniform(17, 21) if desplazado else rng.uniform(6.5, 19)
    pref = [rng.gauss(0, 0.7) for _ in range(3)]
    if desplazado:
        pref[2] += 1.2
        pref[0] -= 0.6
    fat = rng.uniform(0.8, 1.3) if desplazado else rng.uniform(0.2, 0.9)
    base = [rng.gauss(0.3, 0.4), rng.gauss(-0.3, 0.5), rng.gauss(0.0, 0.4), rng.gauss(0.2, 0.4)]
    u = Usuario(mu, rng.uniform(2.5, 5.0), pref, fat, base, rng.uniform(0.35, 0.7), rng.uniform(0.8, 1.4))
    u.est_prop += rng.gauss(0, 0.2)
    u.est_fat += rng.gauss(0, 0.1)
    return u


def usuario_perfil_real():
    """Aproximacion a la duena del proyecto segun sus respuestas:
    receptiva temprano y despues del mediodia, prefiere tono calido con humor,
    le molestan los avisos repetidos."""
    return Usuario(mu=11.0, sig=5.0, pref=[0.3, 0.8, -0.6], fat=0.85,
                   base=[0.3, 0.1, 0.2, 0.3], sueno=0.55, animo0=1.1, nombre="perfil_real")


class SemanaEnv:
    def __init__(self, perfil, tipos_dia, rng):
        self.perfil = perfil
        self.caps = capacidades(perfil)
        self.tareas_base = [len(perfil["tareas_por_dia"][d]) for d in DIAS]
        self.agua_meta = perfil["agua_meta_vasos"]
        self.est_meta = perfil["estudio_meta_min"] // perfil["estudio_unidad_min"]
        self.max_avisos = perfil["max_avisos_dia"]
        self.tipos = tipos_dia
        self.K = tipos_dia.k
        self.NS = self.K * NF * 3 * 3 * 3 * 3 * 3 * 3 * 2
        self.tonos = SelectorTono()
        self._ultimo_u = None
        self.rng = rng
        self.traza = None  # lista opcional: registra cada decision para fotos y repeticion en vivo

    # estado
    def estado(self):
        ab = 0 if self.agua < 3 else (1 if self.agua < 6 else 2)
        meta = self.meta_dia
        eb = 0 if self.est == 0 else (1 if self.est < meta else 2)
        tb = min(2, self.tareas)
        mb = 0 if self.animo < 0.7 else (1 if self.animo < 1.3 else 2)
        n = self.n_avisos
        nb = 0 if n == 0 else (1 if n <= 3 else 2)
        pp, pf = self.obs
        return (((((((self.tipo * NF + FRANJA[self.hi]) * 3 + ab) * 3 + eb) * 3 + tb) * 3 + mb) * 3 + nb) * 3 + pp) * 2 + pf

    def acciones_permitidas(self):
        """Reglas duras del coach."""
        if self.n_avisos >= self.max_avisos:
            return [0]
        h = H0 + self.hi
        cap = self.cap[self.hi]
        tipos = []
        if h >= 21 and not self.dormir_env:
            tipos.append(DORMIR)
        if cap > 0:
            def separado(t):
                return not (self.ult_tipo == t and self.hi - self.ult_hi < 2)
            if self.agua < self.agua_meta and separado(AGUA):
                tipos.append(AGUA)
            if self.est < self.meta_dia + 1 and separado(ESTUDIO):
                tipos.append(ESTUDIO)
            if self.tareas > 0 and separado(TAREA):
                tipos.append(TAREA)
        return [0] + [1 + t for t in tipos]

    def es_decision(self):
        return self.cap[self.hi] > 0 or (H0 + self.hi >= 21 and not self.dormir_env)

    # dinamica
    def reset(self, usuario):
        self.u = usuario
        self.obs = usuario.observable()
        self.d = 0
        self.animo = usuario.animo0
        self.est_sem = 0
        if usuario is not self._ultimo_u:
            self.tonos.reiniciar()
            self._ultimo_u = usuario
        self.m = dict(retorno=0.0, estudio=0, dias_agua=0, dias_estudio=0, sueno_ok=0,
                      tareas=0, tareas_total=0, avisos=0, cumplidos=0, mas_tarde=0, ignorados=0)
        self._nuevo_dia()
        r, s, acc, fin = self._avanzar()
        self.m["retorno"] += r
        return s, acc, fin

    def _nuevo_dia(self):
        rng = self.rng
        self.cap, self.examen, self.tareas = generar_dia(self.caps[self.d], self.d, self.tareas_base[self.d], rng)
        self.tareas_ini = self.tareas
        self.tipo = self.tipos.tipo(rasgos_dia(self.cap, self.examen, self.tareas, self.d))
        self.meta_dia = self.est_meta + self.examen
        self.hi = 0
        self.agua = 0
        self.est = 0
        self.n_avisos = 0
        self.mas_tarde_hoy = 0
        self.ult_tipo, self.ult_hi = -1, -9
        self.dormir_env = False
        self.p_dormir = None

    def _sumar_estudio(self, n):
        tope = self.meta_dia + 1
        ganado = max(0, min(n, tope - self.est))
        self.est += n
        self.m["estudio"] += n
        return R_ESTUDIO * ganado

    def _natural(self):
        rng, cap, r = self.rng, self.cap[self.hi], 0.0
        if self.hi < NH - 1:
            if self.agua < self.agua_meta and rng.random() < (0.35 if cap > 0 else 0.25):
                self.agua += 1
                r += R_AGUA
            if cap > 0 and rng.random() < 0.06 * cap:
                r += self._sumar_estudio(1)
            if cap == 2 and self.tareas > 0 and rng.random() < 0.06:
                self.tareas -= 1
                self.m["tareas"] += 1
                r += R_TAREA
        return r

    def _fin_dia(self):
        rng, u, r = self.rng, self.u, 0.0
        p = self.p_dormir if self.p_dormir is not None else u.sueno * (0.8 + 0.2 * self.animo)
        if rng.random() < p:
            r += R_SUENO_OK
            self.m["sueno_ok"] += 1
        else:
            r += R_SUENO_MAL
        if self.est >= self.meta_dia:
            r += R_DIA_ESTUDIO
            self.m["dias_estudio"] += 1
        if self.agua >= self.agua_meta:
            r += R_DIA_AGUA
            self.m["dias_agua"] += 1
        self.m["tareas_total"] += self.tareas_ini
        hecho = (min(1, self.agua / self.agua_meta) + min(1, self.est / self.meta_dia)
                 + (1 - self.tareas / self.tareas_ini if self.tareas_ini else 1)) / 3
        self.animo += 0.2 * (hecho - 0.5) - 0.05 * self.mas_tarde_hoy + rng.gauss(0, 0.05)
        self.animo = min(2.0, max(0.0, self.animo))
        self.est_sem += self.est
        return r

    def _avanzar(self):
        """Corre horas sin decision hasta la proxima decision o el fin de semana."""
        r = 0.0
        while True:
            if self.hi >= NH:
                r += self._fin_dia()
                self.d += 1
                if self.d == 7:
                    if self.est_sem >= self.est_meta * 7:
                        r += R_SEMANA_ESTUDIO
                    return r, None, None, True
                self._nuevo_dia()
            r += self._natural()
            if self.es_decision():
                return r, self.estado(), self.acciones_permitidas(), False
            self.hi += 1

    def _aviso(self, t):
        u, rng = self.u, self.rng
        k = self.tonos.elegir(rng)
        self.ult_tono = k
        h, cap = H0 + self.hi, self.cap[self.hi]
        self.n_avisos += 1
        self.m["avisos"] += 1
        self.ult_tipo, self.ult_hi = t, self.hi
        r = R_AVISO
        fatiga = 0.7 * u.fat * max(0, self.n_avisos - 2)
        if t == DORMIR:
            self.dormir_env = True
            z = -0.2 + u.base[t] + 1.2 * u.pref[k] + 0.6 * (self.animo - 1) - fatiga
        else:
            z = (-0.6 + u.base[t] + 1.8 * u.rec[self.hi] + 1.2 * u.pref[k] - fatiga
                 + 0.6 * (self.animo - 1) + 0.4 * (cap - 1) + (0.5 if t == ESTUDIO and self.examen else 0))
        if rng.random() < 1 / (1 + math.exp(-z)):
            self.m["cumplidos"] += 1
            self.tonos.actualizar(k, 1)
            self.animo = min(2.0, self.animo + 0.03)
            if t == AGUA:
                self.agua += 1
                r += R_AGUA
            elif t == ESTUDIO:
                r += self._sumar_estudio(max(1, cap))
            elif t == TAREA:
                self.tareas -= 1
                self.m["tareas"] += 1
                r += R_TAREA
            else:
                self.p_dormir = 0.92 if h == 21 else 0.75
            return r
        zs = -1.2 + 0.8 * u.fat * max(0, self.n_avisos - 2) - 1.0 * u.pref[k]
        if rng.random() < 1 / (1 + math.exp(-zs)):
            self.m["mas_tarde"] += 1
            self.tonos.actualizar(k, -1)
            self.mas_tarde_hoy += 1
            self.animo = max(0.0, self.animo - 0.06)
            return r + R_MAS_TARDE
        self.m["ignorados"] += 1
        self.tonos.actualizar(k, 0)
        return r + R_IGNORADO

    def step(self, a):
        r = 0.0
        d0, h0 = self.d, H0 + self.hi
        res = None
        if a:
            antes = (self.m["cumplidos"], self.m["mas_tarde"])
            r += self._aviso(a - 1)
            res = ("cumplido" if self.m["cumplidos"] > antes[0] else
                   "mas_tarde" if self.m["mas_tarde"] > antes[1] else "ignorado")
        if self.traza is not None:
            self.traza.append(dict(d=d0, h=h0, a=int(a), accion=nombre_accion(a),
                                   tono=TONOS[self.ult_tono] if a else "", resultado=res or "",
                                   r=round(r, 3), agua=self.agua, estudio=self.est, tareas=self.tareas,
                                   animo=round(self.animo, 2), cap=self.cap[self.hi]))
        self.hi += 1
        r2, s, acc, fin = self._avanzar()
        r += r2
        self.m["retorno"] += r
        return r, s, acc, fin
