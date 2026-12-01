"""Agentes en uso real dentro de la app.

CoachVivo     decide cada hora si avisar y de que, con la tabla Q del coach ganador y un bandido de tono.
              Cada respuesta de la usuaria (Listo, Mas tarde, sin respuesta) actualiza Q con Q-learning.
PlanVivo      organiza la semana con la tabla Q del planificador y aprende de los bloques cumplidos.

Las tablas se copian por usuaria a app/datos/u<id>/ para que el aprendizaje sea personal.
"""
import json
import random
import shutil
from pathlib import Path

import numpy as np

from .. import rutas
from ..mineria.clustering import TiposDia
from . import coach as C
from . import planificador as P

R_RESP = {"cumplido": None, "mas_tarde": C.R_MAS_TARDE, "ignorado": C.R_IGNORADO}
R_TIPO = {C.AGUA: C.R_AGUA, C.ESTUDIO: C.R_ESTUDIO, C.TAREA: C.R_TAREA, C.DORMIR: C.R_SUENO_OK}


class CoachVivo:
    def __init__(self, carpeta, perfil):
        self.dir = Path(carpeta)
        self.dir.mkdir(parents=True, exist_ok=True)
        q = self.dir / "q_coach.npy"
        if not q.exists():
            np.save(q, np.load(rutas.MODELOS / "coach" / "q_coach_final.npz")["Q"].astype(np.float64))
        self.Q = np.load(q)
        self.td = TiposDia.cargar(rutas.MODELOS / "tipos_dia.json")
        est = self.dir / "tonos.json"
        self.tonos = json.loads(est.read_text()) if est.exists() else dict(a=[1.0, 1.0, 1.0], b=[1.0, 1.0, 1.0])
        self.perfil = perfil
        self.caps = C.capacidades(perfil)

    def guardar(self):
        np.save(self.dir / "q_coach.npy", self.Q)
        (self.dir / "tonos.json").write_text(json.dumps(self.tonos))

    def estado(self, dia, hora, hoy, obs=(2, 1)):
        """hoy: dict con agua, estudio_bloques, tareas_pend, animo, avisos, examen, tareas_tot."""
        cap = self.caps[dia]
        tipo = self.td.tipo(C.rasgos_dia(cap, hoy.get("examen", 0), hoy.get("tareas_tot", 2), dia))
        hi = min(C.NH - 1, max(0, hora - C.H0))
        agua = hoy.get("agua", 0)
        meta = self.perfil["estudio_meta_min"] // self.perfil["estudio_unidad_min"] + hoy.get("examen", 0)
        e = hoy.get("estudio_bloques", 0)
        ab = 0 if agua < 3 else (1 if agua < 6 else 2)
        eb = 0 if e == 0 else (1 if e < meta else 2)
        tb = min(2, hoy.get("tareas_pend", 0))
        an = hoy.get("animo", 1.0)
        mb = 0 if an < 0.7 else (1 if an < 1.3 else 2)
        n = hoy.get("avisos", 0)
        nb = 0 if n == 0 else (1 if n <= 3 else 2)
        pp, pf = obs
        s = (((((((tipo * C.NF + C.FRANJA[hi]) * 3 + ab) * 3 + eb) * 3 + tb) * 3 + mb) * 3 + nb) * 3 + pp) * 2 + pf
        return int(s), dict(tipo_dia=self.td.nombres[tipo], franja=C.FRANJA[hi], cap=cap[hi], meta_estudio=meta)

    def permitidas(self, dia, hora, hoy):
        if hoy.get("avisos", 0) >= self.perfil["max_avisos_dia"] or hoy.get("excepcion"):
            return [0]
        hi = min(C.NH - 1, max(0, hora - C.H0))
        cap = self.caps[dia][hi]
        if hoy.get("ocupado_ahora"):
            cap = 0
        tipos = []
        if hora >= 21 and not hoy.get("durmiendo"):
            tipos.append(C.DORMIR)
        if cap > 0:
            ult = hoy.get("ult_tipo", -1)
            sep = lambda t: not (ult == t and hora - hoy.get("ult_hora", -9) < 2)  # noqa: E731
            if hoy.get("agua", 0) < self.perfil["agua_meta_vasos"] and sep(C.AGUA):
                tipos.append(C.AGUA)
            meta = self.perfil["estudio_meta_min"] // self.perfil["estudio_unidad_min"] + hoy.get("examen", 0)
            if hoy.get("estudio_bloques", 0) < meta + 1 and sep(C.ESTUDIO):
                tipos.append(C.ESTUDIO)
            if hoy.get("tareas_pend", 0) > 0 and sep(C.TAREA):
                tipos.append(C.TAREA)
        return [0] + [1 + t for t in tipos]

    def decidir(self, dia, hora, hoy, explorar=0.05, rng=random):
        s, info = self.estado(dia, hora, hoy)
        acc = self.permitidas(dia, hora, hoy)
        if rng.random() < explorar and len(acc) > 1:
            a = rng.choice(acc)
        else:
            a = max(acc, key=lambda x: self.Q[s, x])
        tono = None
        if a:
            muestras = [rng.betavariate(self.tonos["a"][k], self.tonos["b"][k]) for k in range(3)]
            tono = int(np.argmax(muestras))
        return dict(s=s, a=int(a), accion=C.nombre_accion(a), tono=C.TONOS[tono] if tono is not None else None, tono_idx=tono,
                    q={C.nombre_accion(x): round(float(self.Q[s, x]), 3) for x in acc},
                    q_todas={C.nombre_accion(x): round(float(self.Q[s, x]), 3) for x in range(C.NA)}, permitidas=[C.nombre_accion(x) for x in acc], info=info)

    def aprender(self, s, a, resultado, s2, tono_idx=None, alpha=0.1, gamma=0.8):
        """Actualizacion Q-learning con la respuesta real. resultado: cumplido, mas_tarde o ignorado."""
        if a == 0:
            r = 0.0
        elif resultado == "cumplido":
            r = R_TIPO[a - 1] + C.R_AVISO
        else:
            r = R_RESP[resultado] + C.R_AVISO
        objetivo = r + gamma * float(self.Q[s2].max())
        delta = objetivo - self.Q[s, a]
        self.Q[s, a] += alpha * delta
        if tono_idx is not None and a:
            if resultado == "cumplido":
                self.tonos["a"][tono_idx] += 1
            else:
                self.tonos["b"][tono_idx] += 2 if resultado == "mas_tarde" else 1
        self.guardar()
        return dict(r=round(r, 3), delta=round(float(delta), 4), q_nuevo=round(float(self.Q[s, a]), 4))


class PlanVivo:
    def __init__(self, carpeta):
        self.dir = Path(carpeta)
        self.dir.mkdir(parents=True, exist_ok=True)
        q = self.dir / "q_plan.npy"
        if not q.exists():
            np.save(q, np.load(rutas.MODELOS / "planificador" / "q_plan_final.npz")["Q"].astype(np.float64))
        self.Q = np.load(q)

    def planificar(self, perfil, eventos=(), examenes=(), quitar=()):
        return P.planificar(self.Q, perfil, eventos, examenes, quitar)

    def aprender(self, s, a, tipo, cumplido, alpha=0.15):
        v = P.VALOR.get(tipo, 0.6)
        r = v if cumplido else -0.25 * v
        d = r - self.Q[s, a]
        self.Q[s, a] += alpha * d
        np.save(self.dir / "q_plan.npy", self.Q)
        return dict(r=r, delta=round(float(d), 4))


def reiniciar(carpeta):
    for n in ("q_coach.npy", "q_plan.npy", "tonos.json"):
        p = Path(carpeta) / n
        if p.exists():
            p.unlink()


def copiar_base(carpeta):
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    shutil.copy(rutas.MODELOS / "tipos_dia.json", Path(carpeta) / "tipos_dia.json")
