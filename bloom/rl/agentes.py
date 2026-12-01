"""Algoritmos tabulares y politicas de referencia.

Q-learning      fuera de politica, aprende la politica optima greedy.
SARSA           en politica, aprende el valor de lo que realmente hace,
                exploracion incluida. Mas conservador.
Expected SARSA  en politica con valor esperado sobre la exploracion,
                menor varianza que SARSA.
Dyna-Q          Q-learning mas un modelo aprendido del entorno que se
                usa para planificar n pasos extra por cada paso real.
                Saca mas provecho de pocos datos reales.
"""
import random

import numpy as np

from .coach import AGUA, ESTUDIO, TAREA, DORMIR, NA, H0, accion

ALGORITMOS = ["qlearning", "sarsa", "esarsa", "dynaq"]
NOMBRES = {"qlearning": "Q-learning", "sarsa": "SARSA", "esarsa": "Expected SARSA", "dynaq": "Dyna-Q",
           "reglas": "Coach de reglas fijas", "reglas_ts": "Reglas con bandido de tono", "aleatorio": "Avisos al azar", "silencio": "Sin avisos"}


def greedy(fila, permitidas):
    mejor = permitidas[0]
    bv = fila[mejor]
    for a in permitidas[1:]:
        v = fila[a]
        if v > bv:
            mejor, bv = a, v
    return mejor


def egreedy(fila, permitidas, eps, rng):
    if rng.random() < eps:
        return permitidas[rng.randrange(len(permitidas))]
    return greedy(fila, permitidas)


def entrenar(alg, env, n_ep, seed, alpha=0.1, gamma=0.97, eps0=1.0, eps_min=0.05, frac_decay=0.6,
             n_plan=10, Q=None, muestreador=None, usuario_fijo=None, eps_fijo=None, alpha_min=0.02,
             alpha_adaptativo=True, N=None, al_checkpoint=None, checkpoints=()):
    rng = random.Random(seed)
    env.rng = rng
    if Q is None:
        Q = np.zeros((env.NS, NA))
    if N is None:
        N = np.zeros((env.NS, NA), dtype=np.int32)
    modelo, claves = {}, []
    hist = {k: np.zeros(n_ep) for k in ("retorno", "mas_tarde", "estudio", "sueno_ok", "avisos", "td_abs", "eps", "pasos")}
    checkpoints = set(checkpoints)
    for ep in range(n_ep):
        if eps_fijo is not None:
            eps = eps_fijo
        else:
            eps = max(eps_min, eps0 - (eps0 - eps_min) * ep / (frac_decay * n_ep))
        u = usuario_fijo if usuario_fijo is not None else muestreador(rng)
        if ep in checkpoints and al_checkpoint is not None:
            al_checkpoint(ep, Q, eps)
        s, acc, fin = env.reset(u)
        td_sum, pasos = 0.0, 0
        a = egreedy(Q[s], acc, eps, rng) if not fin else 0
        while not fin:
            r, s2, acc2, fin = env.step(a)
            if fin:
                objetivo, a2 = r, 0
            else:
                fila2 = Q[s2]
                a2 = egreedy(fila2, acc2, eps, rng)
                if alg == "sarsa":
                    objetivo = r + gamma * fila2[a2]
                elif alg == "esarsa":
                    vals = [fila2[x] for x in acc2]
                    objetivo = r + gamma * ((1 - eps) * max(vals) + eps * sum(vals) / len(vals))
                else:
                    objetivo = r + gamma * max(fila2[x] for x in acc2)
            # Paso de aprendizaje que decrece con las visitas: rapido al inicio, estable despues.
            N[s, a] += 1
            lr = max(alpha_min, alpha / N[s, a] ** 0.5) if alpha_adaptativo else alpha
            delta = objetivo - Q[s, a]
            td_sum += abs(delta)
            pasos += 1
            Q[s, a] += lr * delta
            if alg == "dynaq":
                clave = (s, a)
                if clave not in modelo:
                    claves.append(clave)
                modelo[clave] = (r, s2, acc2, fin)
                for _ in range(n_plan):
                    ps, pa = claves[rng.randrange(len(claves))]
                    pr, ps2, pacc, pfin = modelo[(ps, pa)]
                    t = pr if pfin else pr + gamma * max(Q[ps2, x] for x in pacc)
                    Q[ps, pa] += max(alpha_min, alpha / N[ps, pa] ** 0.5) * (t - Q[ps, pa])
            s, a = s2, a2
        m = env.m
        hist["retorno"][ep] = m["retorno"]
        hist["mas_tarde"][ep] = m["mas_tarde"]
        hist["estudio"][ep] = m["estudio"]
        hist["sueno_ok"][ep] = m["sueno_ok"]
        hist["avisos"][ep] = m["avisos"]
        hist["td_abs"][ep] = td_sum / max(1, pasos)
        hist["eps"][ep] = eps
        hist["pasos"][ep] = pasos
    return Q, hist, N


# politicas de referencia
def politica_q(Q):
    return lambda env, s, acc, rng: greedy(Q[s], acc)


def politica_silencio(env, s, acc, rng):
    return 0


def politica_aleatoria(env, s, acc, rng):
    if rng.random() < 0.5 or len(acc) == 1:
        return 0
    return acc[1 + rng.randrange(len(acc) - 1)]


def politica_reglas(env, s, acc, rng):
    """Lo que haria una app de recordatorios comun: horarios fijos y tono animado."""
    h = H0 + env.hi
    opciones = set(acc)
    for t, cond in ((DORMIR, h >= 21), (ESTUDIO, True), (AGUA, h in (7, 10, 13, 16, 19)), (TAREA, True)):
        a = accion(t)
        if cond and a in opciones:
            return a
    return 0


def evaluar(politica, env, usuarios, semanas=2, seed=999, modo_tono="ts"):
    rng = random.Random(seed)
    env.rng = rng
    env.tonos.modo = modo_tono
    filas = []
    for u in usuarios:
        acum = None
        for _ in range(semanas):
            s, acc, fin = env.reset(u)
            while not fin:
                s, acc, fin = env.step(politica(env, s, acc, rng))[1:]
            m = dict(env.m)
            acum = m if acum is None else {k: acum[k] + m[k] for k in m}
        filas.append({k: v / semanas for k, v in acum.items()})
    env.tonos.modo = "ts"
    return filas


def resumir(filas):
    claves = filas[0].keys()
    r = {k: float(np.mean([f[k] for f in filas])) for k in claves}
    r["tasa_cumplimiento"] = r["cumplidos"] / max(1e-9, r["avisos"])
    r["avisos_por_dia"] = r["avisos"] / 7
    r["minutos_estudio"] = r["estudio"] * 30
    return r


def episodio_trazado(politica, env, usuario, seed=0):
    """Corre una semana y devuelve la traza paso a paso de lo que hizo el agente."""
    rng = random.Random(seed)
    env.rng = rng
    env.traza = []
    s, acc, fin = env.reset(usuario)
    while not fin:
        s, acc, fin = env.step(politica(env, s, acc, rng))[1:]
    traza, env.traza = env.traza, None
    return traza, dict(env.m)


def politica_egreedy(Q, eps):
    return lambda env, s, acc, rng: egreedy(Q[s], acc, eps, rng)
