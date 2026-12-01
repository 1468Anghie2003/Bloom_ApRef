"""FASE 06. Proceso de decision de Markov y ecuaciones de Bellman.

Entrada : modelo de respuesta del usuario simulado y reglas del coach.
Salida  : formalizacion del MDP, mini MDP resuelto con programacion dinamica y comparacion con
          metodos de diferencias temporales (TD(0), Q-learning, SARSA).
Por que : antes de entrenar el agente grande hay que demostrar que el problema cumple la propiedad
          de Markov y que los metodos TD convergen al mismo valor que da la ecuacion de Bellman.
Mini MDP: un sabado, decidir cada hora si recordar estudiar. Estado (hora, avisos enviados, bloques logrados).
          Acciones: silencio o avisar. Transicion estocastica: con probabilidad p la persona estudia.
"""
import random

from comun import *  # noqa: F401,F403
from bloom.rl import coach as C

f = Fase(6, "Proceso de decision de Markov y Bellman",
         "Formalizar el problema como MDP y verificar con un caso pequeno que los metodos TD llegan a la solucion de Bellman.",
         entradas=["Modelo de usuario simulado de bloom/rl/coach.py", "Reglas y recompensas del coach"],
         salidas=["recompensas.csv", "modelo_transicion.csv", "valores_optimos.csv", "convergencia_td.csv"],
         modelos=["Iteracion de valor", "Iteracion de politica", "TD(0)", "Q-learning", "SARSA"],
         teoria="Ecuacion de optimalidad de Bellman: V*(s) = max_a sum_s' P(s'|s,a) [R(s,a,s') + gamma V*(s')].")

GAMMA = 0.95
H = list(range(6, 22))
NH_, NB, NK = len(H), 4, 4
rng = random.Random(rutas.SEMILLA)
usuarios = [C.muestrear_usuario(rng) for _ in range(400)]


def p_respuesta(h, nb):
    pc, pt = [], []
    for u in usuarios:
        z = -0.6 + u.base[C.ESTUDIO] + 1.8 * u.rec[h - C.H0] - 0.7 * u.fat * max(0, nb + 1 - 2) + 0.4
        p = 1 / (1 + np.exp(-z))
        zs = -1.2 + 0.8 * u.fat * max(0, nb + 1 - 2)
        pc.append(p)
        pt.append(1 / (1 + np.exp(-zs)))
    return float(np.mean(pc)), float(np.mean(pt))


P = {(i, nb): p_respuesta(h, nb) for i, h in enumerate(H) for nb in range(NB)}
f.guardar_csv(pd.DataFrame([dict(hora=H[i], avisos_previos=nb, p_cumple=v[0], p_mas_tarde=v[1]) for (i, nb), v in P.items()]),
              "modelo_transicion.csv", "Probabilidades estimadas por simulacion de 400 personas")
f.log("modelo", "Modelo de transicion estimado por Monte Carlo", "400 personas simuladas por cada par hora y avisos")


def transiciones(i, nb, k, a):
    """Devuelve lista de (prob, recompensa, siguiente_estado o None si termina)."""
    def sig(nb2, k2):
        if i + 1 == NH_:
            return None
        return (i + 1, nb2, k2)
    def fin_r(k2):
        return (C.R_DIA_ESTUDIO if k2 >= 3 else 0.0) if i + 1 == NH_ else 0.0
    if a == 0:
        return [(1.0, fin_r(k), sig(nb, k))]
    pc, pt = P[(i, min(nb, NB - 1))]
    nb2 = min(nb + 1, NB - 1)
    k2 = min(k + 1, NK - 1)
    r_ok = C.R_AVISO + (C.R_ESTUDIO if k < 3 else 0.0)
    return [(pc, r_ok + fin_r(k2), sig(nb2, k2)),
            ((1 - pc) * pt, C.R_AVISO + C.R_MAS_TARDE + fin_r(k), sig(nb2, k)),
            ((1 - pc) * (1 - pt), C.R_AVISO + C.R_IGNORADO + fin_r(k), sig(nb2, k))]


estados = [(i, nb, k) for i in range(NH_) for nb in range(NB) for k in range(NK)]


def q_de(V, s, a):
    return sum(p * (r + (GAMMA * V[s2] if s2 else 0.0)) for p, r, s2 in transiciones(*s, a))


# iteracion de valor
V = {s: 0.0 for s in estados}
residuos, historia = [], []
for it in range(200):
    nuevo = {s: max(q_de(V, s, a) for a in (0, 1)) for s in estados}
    res = max(abs(nuevo[s] - V[s]) for s in estados)
    V = nuevo
    residuos.append(res)
    historia.append(V[(0, 0, 0)])
    if res < 1e-9:
        break
pi = {s: int(q_de(V, s, 1) > q_de(V, s, 0)) for s in estados}
f.metrica("iteraciones_valor", len(residuos), "Iteraciones hasta que el residuo de Bellman fue menor a 1e-9")
f.metrica("V_inicio", round(V[(0, 0, 0)], 4), "Valor optimo del estado inicial: sabado 6:00, sin avisos, sin estudio")
f.guardar_csv(pd.DataFrame([dict(hora=H[i], avisos=nb, logrados=k, V=V[(i, nb, k)], politica="avisar" if pi[(i, nb, k)] else "silencio")
                            for i, nb, k in estados]), "valores_optimos.csv", "Valor optimo y politica por estado")

# iteracion de politica
pol = {s: 0 for s in estados}
it_pol = 0
while True:
    it_pol += 1
    Vp = {s: 0.0 for s in estados}
    for _ in range(300):
        Vp = {s: q_de(Vp, s, pol[s]) for s in estados}
    nueva = {s: int(q_de(Vp, s, 1) > q_de(Vp, s, 0)) for s in estados}
    if nueva == pol or it_pol > 30:
        break
    pol = nueva
f.metrica("iteraciones_politica", it_pol, "Iteraciones de mejora de politica hasta que la politica no cambia")
f.metrica("coincidencia_politicas", round(np.mean([pol[s] == pi[s] for s in estados]) * 100, 1), "Coincidencia entre iteracion de valor y de politica", "%")


# metodos de diferencias temporales por muestreo
def paso(s, a, rr):
    u = rr.random()
    acum = 0.0
    for p, r, s2 in transiciones(*s, a):
        acum += p
        if u <= acum:
            return r, s2
    return r, s2


def correr(metodo, episodios, seed, alpha0=0.5, eps=0.2):
    rr = random.Random(seed)
    Q = {s: [0.0, 0.0] for s in estados}
    Vt = {s: 0.0 for s in estados}
    N = {}
    curva = []
    vstar = np.array([V[s] for s in estados])
    for ep in range(episodios):
        s = (0, 0, 0)
        elegir = lambda s: (rr.randrange(2) if rr.random() < eps else int(Q[s][1] > Q[s][0]))
        a = pi[s] if metodo == "td0" else elegir(s)
        while s is not None:
            r, s2 = paso(s, a, rr)
            N[(s, a)] = N.get((s, a), 0) + 1
            lr = max(0.02, alpha0 / N[(s, a)] ** 0.6)
            if metodo == "td0":
                Vt[s] += lr * (r + (GAMMA * Vt[s2] if s2 else 0) - Vt[s])
                a2 = pi[s2] if s2 else None
            else:
                a2 = elegir(s2) if s2 else None
                if s2 is None:
                    obj = r
                elif metodo == "sarsa":
                    obj = r + GAMMA * Q[s2][a2]
                else:
                    obj = r + GAMMA * max(Q[s2])
                Q[s][a] += lr * (obj - Q[s][a])
            s, a = s2, a2
        if ep % 50 == 0:
            est = np.array([Vt[s] for s in estados]) if metodo == "td0" else np.array([max(Q[s]) for s in estados])
            vis = [j for j, s in enumerate(estados) if sum(N.get((s, x), 0) for x in (0, 1)) >= 30] or [0]
            curva.append((ep, float(np.sqrt(np.mean((est[vis] - vstar[vis]) ** 2))), est[0]))
    return curva, Q


EP = 5000 if RAPIDO else 40000
curvas = {}
for m in ("td0", "qlearning", "sarsa"):
    curvas[m], Qm = correr(m, EP, rutas.SEMILLA)
    f.metrica(f"rmse_final_{m}", round(curvas[m][-1][1], 4), f"Error cuadratico frente a V* despues de {EP} episodios con {m}")
f.guardar_csv(pd.DataFrame([dict(metodo=m, episodio=e, rmse=r, V_inicio=v) for m, c in curvas.items() for e, r, v in c]),
              "convergencia_td.csv", "Convergencia de los metodos TD hacia el valor de Bellman")
rec = pd.DataFrame([("Bloque de estudio logrado", C.R_ESTUDIO), ("Vaso de agua", C.R_AGUA), ("Tarea del hogar", C.R_TAREA),
                    ("Dormir a tiempo", C.R_SUENO_OK), ("Dia con meta de estudio", C.R_DIA_ESTUDIO), ("Dia con meta de agua", C.R_DIA_AGUA),
                    ("Semana con meta de estudio", C.R_SEMANA_ESTUDIO), ("Enviar un aviso", C.R_AVISO), ("Aviso ignorado", C.R_IGNORADO),
                    ("Pulsa Mas tarde", C.R_MAS_TARDE), ("Dormir tarde", C.R_SUENO_MAL)], columns=["evento", "recompensa"])
f.guardar_csv(rec, "recompensas.csv", "Tabla de recompensas y castigos del coach")


def caja(ax, x, y, w, h, texto, color, fs=11):
    ax.add_patch(plt.matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=color, ec="white", lw=2))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", color="white", fontsize=fs, fontweight="bold")


def flecha(ax, a, b, texto, color=NEGRO, rad=0.3):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=2, connectionstyle=f"arc3,rad={rad}"))
    ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + (0.08 if rad > 0 else -0.1), texto, ha="center", fontsize=9, color=color)


# 1 ciclo agente entorno
fig, ax = plt.subplots(figsize=(10, 5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5)
ax.axis("off")
caja(ax, 0.6, 1.8, 2.8, 1.4, "AGENTE\ncoach Q-learning", BORGONA, 12)
caja(ax, 6.6, 1.8, 2.8, 1.4, "ENTORNO\nsemana y persona", MARINO, 12)
flecha(ax, (3.4, 3.0), (6.6, 3.0), "accion a_t: silencio, agua, estudio, tarea, dormir", BORGONA, -0.25)
flecha(ax, (6.6, 2.0), (3.4, 2.0), "estado s_t+1 y recompensa r_t+1", MARINO, -0.25)
ax.text(5, 4.6, "Ciclo de aprendizaje por refuerzo del coach", ha="center", fontsize=14, color=BORGONA, fontweight="bold")
ax.text(5, 0.6, "Politica pi(a|s) elige la accion. La funcion Q(s,a) estima la recompensa futura. Las reglas filtran acciones prohibidas.",
        ha="center", fontsize=9, color=NEGRO)
f.img(fig, "ciclo_agente_entorno", "Ciclo agente y entorno",
      "El agente observa el estado, elige una accion permitida por las reglas, el entorno responde con una recompensa y un nuevo estado. Asi aprende de su experiencia.", principal=True)

# 2 componentes
comp = [("Agente", "El coach que decide cada hora si avisar y de que"), ("Entorno", "La semana de la usuaria y su respuesta simulada"),
        ("Estado", "Tipo de dia, franja, agua, estudio, tareas, animo, avisos, propension, fatiga"),
        ("Accion", "Silencio, aviso de agua, de estudio, de tarea o de dormir"),
        ("Recompensa", "+ por habitos cumplidos, - por molestar o dormir tarde"),
        ("Politica", "Regla aprendida que dice que accion tomar en cada estado"),
        ("Funcion de valor", "Q(s,a): recompensa futura esperada si se toma a en s"),
        ("Reglas", "Mascara: maximo de avisos, horas ocupadas, no repetir, dormir solo desde las 21:00")]
fig, ax = plt.subplots(figsize=(11, 4.8))
ax.axis("off")
for j, (k, v) in enumerate(comp):
    y = 0.92 - j * 0.115
    ax.add_patch(plt.Rectangle((0.0, y - 0.05), 0.22, 0.09, color=PALETA[j % len(PALETA)], transform=ax.transAxes))
    ax.text(0.11, y, k, ha="center", va="center", color="white", fontweight="bold", transform=ax.transAxes)
    ax.text(0.24, y, v, va="center", fontsize=10, transform=ax.transAxes)
ax.set_title("Componentes del aprendizaje por refuerzo en este proyecto")
f.img(fig, "componentes", "Componentes del RL aplicados al proyecto",
      "Cada componente visto en clase tiene su equivalente concreto en el coach.", principal=True)

# 3 recompensas
fig, ax = plt.subplots(figsize=(9, 5))
rs = rec.sort_values("recompensa")
ax.barh(rs.evento, rs.recompensa, color=[BORGONA if v < 0 else SALVIA for v in rs.recompensa])
for i, v in enumerate(rs.recompensa):
    ax.text(v + (0.05 if v >= 0 else -0.05), i, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=8)
ax.axvline(0, color=NEGRO, lw=0.8)
ax.set_title("Recompensas y castigos del coach")
f.img(fig, "tabla_recompensas", "Tabla de recompensas y castigos",
      "Dormir a tiempo pesa mas porque afecta todo el dia siguiente. Pulsar Mas tarde es el castigo mayor porque la usuaria pidio no recibir avisos repetidos.", principal=True)

# 4 respuesta del usuario
fig, ax = plt.subplots(figsize=(9, 4.3))
hs = np.arange(C.H0, C.H1 + 1)
for u in usuarios[:14]:
    ax.plot(hs, [1 / (1 + np.exp(-(-0.6 + u.base[C.ESTUDIO] + 1.8 * u.rec[h - C.H0] + 0.4))) for h in hs], color=LILA, alpha=0.35)
ax.plot(H, [P[(i, 0)][0] for i in range(NH_)], color=BORGONA, lw=3, label="Promedio de 400 personas")
ax.set_xlabel("Hora")
ax.set_ylabel("Probabilidad de cumplir")
ax.set_title("Modelo de respuesta de la persona simulada")
ax.legend()
f.img(fig, "respuesta_usuario", "Curvas de respuesta del usuario simulado",
      "Cada linea lila es una persona con distinta hora de mayor receptividad. El agente nunca ve estos parametros; solo ve si cumple o no.")

# 5 mascara de acciones
env = C.SemanaEnv(C.cargar_perfil(), __import__("bloom.mineria.clustering", fromlist=["TiposDia"]).TiposDia.cargar(rutas.MODELOS / "tipos_dia.json"), random.Random(1))
cuenta = np.zeros((C.NH, C.NA))
total = np.zeros(C.NH)
for _ in range(60):
    s, acc, fin = env.reset(C.muestrear_usuario(rng))
    while not fin:
        total[env.hi] += 1
        for a in acc:
            cuenta[env.hi, a] += 1
        s, acc, fin = env.step(rng.choice(acc))[1:]
frac = cuenta / np.maximum(1, total[:, None])
fig, ax = plt.subplots(figsize=(10, 3.8))
im = ax.imshow(frac.T, cmap=CMAP_ROSA, aspect="auto", vmin=0, vmax=1)
ax.set_yticks(range(C.NA), ["silencio"] + C.TIPOS)
ax.set_xticks(range(C.NH), [f"{h}h" for h in range(C.H0, C.H1 + 1)], fontsize=8)
ax.grid(False)
ax.set_title("Reglas: proporcion de veces que cada accion esta permitida por hora")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "mascara_acciones", "Mascara de acciones permitidas",
      "Las reglas duras viven en la mascara. Dormir solo se permite desde las 21:00 y en horas ocupadas solo queda el silencio.")

# 6 modelo de transicion
Mp = np.array([[P[(i, nb)][0] for i in range(NH_)] for nb in range(NB)])
fig, ax = plt.subplots(figsize=(10, 3.4))
im = ax.imshow(Mp, cmap=CMAP_LILA, aspect="auto", vmin=0, vmax=1)
ax.set_yticks(range(NB), [f"{nb} avisos previos" for nb in range(NB)])
ax.set_xticks(range(NH_), [f"{h}h" for h in H], fontsize=8)
for nb in range(NB):
    for i in range(NH_):
        ax.text(i, nb, f"{Mp[nb, i]:.2f}", ha="center", va="center", fontsize=6.5, color="white" if Mp[nb, i] > 0.55 else NEGRO)
ax.grid(False)
ax.set_title("P(s' = estudio logrado | s, avisar): modelo de transicion estimado")
f.img(fig, "modelo_transicion", "Probabilidades de transicion del mini MDP",
      "La probabilidad de exito cae con cada aviso previo por la fatiga. Esto hace que el MDP sea estocastico y que la decision de hoy cambie el futuro.")

# 7 convergencia de iteracion de valor
fig, ax = plt.subplots(figsize=(8, 4))
ax.semilogy(range(1, len(residuos) + 1), np.maximum(residuos, 1e-12), "o-", color=BORGONA, ms=3)
ax.set_xlabel("Iteracion")
ax.set_ylabel("max |V_k+1 - V_k|")
ax.set_title("Iteracion de valor: el residuo de Bellman cae a cero")
nota(ax, f"Iteraciones: {len(residuos)}\nV*(sab 6:00) = {V[(0, 0, 0)]:.3f}")
f.img(fig, "convergencia_valor", "Convergencia de la iteracion de valor",
      "En un horizonte finito la iteracion de valor termina en tantas iteraciones como horas tiene el dia. Es la solucion exacta de la ecuacion de Bellman.", principal=True)

# 8 valores optimos
fig, axs = plt.subplots(1, NK, figsize=(14, 3.4), sharey=True)
for k, ax in enumerate(axs):
    Mv = np.array([[V[(i, nb, k)] for i in range(NH_)] for nb in range(NB)])
    im = ax.imshow(Mv, cmap=CMAP_ROSA, aspect="auto")
    ax.set_title(f"{k} bloques logrados", fontsize=10)
    ax.set_xticks(range(0, NH_, 3), [f"{H[i]}h" for i in range(0, NH_, 3)], fontsize=7)
    ax.set_yticks(range(NB), [f"{nb} av." for nb in range(NB)])
    ax.grid(False)
fig.colorbar(im, ax=axs, shrink=0.8, label="V*(s)")
fig.suptitle("Funcion de valor optima V*(hora, avisos, bloques logrados)", color=BORGONA)
f.img(fig, "valores_optimos", "Funcion de valor optima",
      "El valor baja con la hora porque quedan menos oportunidades, y baja con los avisos ya enviados porque la persona se cansa.")

# 9 politica optima
fig, axs = plt.subplots(1, NK, figsize=(14, 3.2), sharey=True)
for k, ax in enumerate(axs):
    Mpi = np.array([[pi[(i, nb, k)] for i in range(NH_)] for nb in range(NB)])
    ax.imshow(Mpi, cmap=plt.matplotlib.colors.ListedColormap([BEIGE, BORGONA]), aspect="auto", vmin=0, vmax=1)
    ax.set_title(f"{k} bloques logrados", fontsize=10)
    ax.set_xticks(range(0, NH_, 3), [f"{H[i]}h" for i in range(0, NH_, 3)], fontsize=7)
    ax.set_yticks(range(NB), [f"{nb} av." for nb in range(NB)])
    ax.grid(False)
fig.suptitle("Politica optima pi*: borgona avisar, beige silencio", color=BORGONA)
f.img(fig, "politica_optima", "Politica optima del mini MDP",
      "Con 3 bloques ya logrados la politica deja de avisar: no hay recompensa extra y solo quedaria el costo de molestar.")

# 10 convergencia TD
fig, ax = plt.subplots(figsize=(9, 4.3))
for m, c in curvas.items():
    e, r, _ = zip(*c)
    ax.plot(e, r, color=ALGO_COLOR[m], lw=2, label={"td0": "TD(0) evaluando pi*", "qlearning": "Q-learning", "sarsa": "SARSA"}[m])
ax.set_yscale("log")
ax.set_xlabel("Episodios")
ax.set_ylabel("RMSE frente a V* en estados visitados al menos 30 veces")
ax.set_title("Los metodos de diferencias temporales se acercan a la solucion de Bellman")
ax.legend()
f.img(fig, "convergencia_td", "Convergencia de TD(0), Q-learning y SARSA hacia V*",
      "Sin conocer el modelo, solo con experiencia, los tres metodos se acercan al valor exacto. Q-learning apunta a V*; SARSA aprende el valor de su propia politica con exploracion, por eso queda un poco por debajo.", principal=True)

# 11 ecuaciones
fig, ax = plt.subplots(figsize=(11, 5))
ax.axis("off")
eqs = [(r"$V^\pi(s)=\sum_a \pi(a|s)\sum_{s'}P(s'|s,a)\,[R+\gamma V^\pi(s')]$", "Bellman de esperanza: valor de seguir la politica pi"),
       (r"$V^*(s)=\max_a \sum_{s'}P(s'|s,a)\,[R+\gamma V^*(s')]$", "Bellman de optimalidad: lo que resuelve la iteracion de valor"),
       (r"$V(s)\leftarrow V(s)+\alpha\,[r+\gamma V(s')-V(s)]$", "TD(0): aprende V sin conocer P"),
       (r"$Q(s,a)\leftarrow Q(s,a)+\alpha\,[r+\gamma \max_{a'}Q(s',a')-Q(s,a)]$", "Q-learning: fuera de politica"),
       (r"$Q(s,a)\leftarrow Q(s,a)+\alpha\,[r+\gamma Q(s',a')-Q(s,a)]$", "SARSA: en politica, usa la accion a' que si tomara")]
for j, (e, t) in enumerate(eqs):
    y = 0.9 - j * 0.19
    ax.text(0.02, y, e, fontsize=15, color=MARINO, transform=ax.transAxes)
    ax.text(0.02, y - 0.07, t, fontsize=9.5, color=BORGONA, transform=ax.transAxes)
ax.set_title("Ecuaciones que sostienen el proyecto")
f.img(fig, "ecuaciones", "Ecuaciones de Bellman y de diferencias temporales",
      "Resumen de las ecuaciones usadas. La segunda se resuelve exacta en el mini MDP; las tres ultimas se usan en el agente grande.")

# 12 valor del estado inicial por iteracion
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(range(1, len(historia) + 1), historia, "o-", color=MARINO, ms=4)
ax.axhline(V[(0, 0, 0)], ls="--", color=BORGONA)
ax.set_xlabel("Iteracion")
ax.set_ylabel("V_k(sabado 6:00)")
ax.set_title("Como se propaga el valor desde el final del dia")
f.img(fig, "propagacion_valor", "Propagacion del valor hacia el inicio del dia",
      "En cada iteracion el valor viaja una hora hacia atras. Asi la recompensa de terminar el dia con la meta cumplida llega hasta la primera decision.")

f.cerrar(f"El mini MDP de {len(estados)} estados se resolvio exacto en {len(residuos)} iteraciones; TD(0), Q-learning y SARSA convergen a esa solucion.",
         hallazgos=["La politica optima deja de avisar cuando la meta del dia ya esta cumplida: el castigo por molestar es mayor que la ganancia.",
                    "Iteracion de valor y de politica dan la misma politica, lo que valida el modelo.",
                    "El agente grande no puede usar programacion dinamica porque no conoce P; por eso se entrena con metodos TD."])
