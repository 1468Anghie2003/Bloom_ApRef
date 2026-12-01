"""FASE 07. Entrenamiento del agente coach.

Entrada : entorno semanal (fases 01 y 05) y poblacion de personas simuladas.
Salida  : tablas Q de cuatro algoritmos con varias semillas, curvas de aprendizaje y fotos del entrenamiento.
Por que : se entrena con miles de semanas simuladas porque no existe historial real. Cada semana es una
          persona distinta, asi el agente aprende una politica robusta y luego se ajusta a la usuaria en vivo.
Fotos   : como en el ejercicio de clase de la bolita, se guarda una foto del comportamiento del agente en
          puntos del entrenamiento. Cada foto es una semana completa: cada celda es una hora, la letra es la
          accion y el color es la respuesta (verde cumplio, rojo Mas tarde, gris ignorado).
"""
import random
import time
from multiprocessing import Pool

import imageio.v2 as imageio

from comun import *  # noqa: F401,F403
from bloom.mineria.clustering import TiposDia
from bloom.rl import agentes as A
from bloom.rl import coach as C

f = Fase(7, "Entrenamiento del agente coach",
         "Entrenar Q-learning, SARSA, Expected SARSA y Dyna-Q sobre semanas simuladas y registrar su aprendizaje en fotos.",
         entradas=["modelos/tipos_dia.json", "Perfil de la fase 01", "Poblacion de personas simuladas"],
         salidas=["modelos/coach/q_*.npy", "curvas_resumen.csv", "repeticion_entrenamiento.json", "fotos_entrenamiento/"],
         modelos=["Q-learning", "SARSA", "Expected SARSA", "Dyna-Q", "Bandido de Thompson para el tono"],
         teoria="Control por diferencias temporales con exploracion epsilon codiciosa que decrece de 1 a 0.05.")

N_EP = 6000 if RAPIDO else 40000
SEMILLAS = [0, 1] if RAPIDO else [0, 1, 2]
CFG = dict(alpha=1.0, gamma=0.8, eps0=1.0, eps_min=0.05, frac_decay=0.6, n_plan=5, alpha_min=0.02)
CHECK = sorted({int(x) for x in np.unique(np.r_[0, np.geomspace(50, N_EP - 1, 15)])})
DIR_MOD = rutas.MODELOS / "coach"
DIR_MOD.mkdir(parents=True, exist_ok=True)
DIR_FOTOS = f.dir / "fotos_entrenamiento"


def nuevo_env(seed):
    return C.SemanaEnv(C.cargar_perfil(), TiposDia.cargar(rutas.MODELOS / "tipos_dia.json"), random.Random(seed))


def trabajo(args):
    alg, seed = args
    env = nuevo_env(seed)
    foto_env = nuevo_env(999)
    fotos = []

    def foto(ep, Q, eps):
        traza, m = A.episodio_trazado(A.politica_egreedy(Q.copy(), eps), foto_env, C.usuario_perfil_real(), seed=2026)
        fotos.append(dict(ep=ep, eps=round(eps, 3), retorno=round(m["retorno"], 2), metricas=m, traza=traza,
                          visitados=int((Q != 0).any(1).sum())))

    t0 = time.time()
    Q, hist, N = A.entrenar(alg, env, N_EP, seed, muestreador=C.muestrear_usuario, al_checkpoint=foto if seed == 0 else None,
                            checkpoints=CHECK if seed == 0 else (), **CFG)
    dur = time.time() - t0
    np.save(DIR_MOD / f"q_{alg}_s{seed}.npy", Q.astype(np.float32))
    np.save(DIR_MOD / f"n_{alg}_s{seed}.npy", N)
    return alg, seed, {k: v.astype(np.float32) for k, v in hist.items()}, fotos, dur


f.log("config", "Configuracion de entrenamiento", str(CFG), metrica="episodios", valor=N_EP)
with Pool(2) as pool:
    res = pool.map(trabajo, [(a, s) for a in A.ALGORITMOS for s in SEMILLAS])
H = {a: {k: np.array([r[2][k] for r in res if r[0] == a]) for k in res[0][2]} for a in A.ALGORITMOS}
FOTOS = {r[0]: r[3] for r in res if r[1] == 0}
DUR = {a: float(np.mean([r[4] for r in res if r[0] == a])) for a in A.ALGORITMOS}
np.savez_compressed(f.dir_datos / "curvas.npz", **{f"{a}_{k}": v for a in H for k, v in H[a].items()})
f._archivo(f.dir_datos / "curvas.npz", "Curvas completas de entrenamiento por algoritmo y semilla")
for a in A.ALGORITMOS:
    f.metrica(f"retorno_final_{a}", round(float(H[a]["retorno"][:, -2000:].mean()), 3), f"Retorno medio de las ultimas 2000 semanas de entrenamiento con {A.NOMBRES[a]}")
    f.metrica(f"segundos_{a}", round(DUR[a], 1), f"Segundos por corrida de {A.NOMBRES[a]}", "s")
VENT = max(50, N_EP // 50)
filas = []
for a in A.ALGORITMOS:
    for i in range(0, N_EP, VENT):
        filas.append(dict(algoritmo=a, episodio=i, retorno=float(H[a]["retorno"][:, i:i + VENT].mean()),
                          td_abs=float(H[a]["td_abs"][:, i:i + VENT].mean()), mas_tarde=float(H[a]["mas_tarde"][:, i:i + VENT].mean()),
                          eps=float(H[a]["eps"][0, i])))
f.guardar_csv(filas, "curvas_resumen.csv", "Curvas promediadas por ventanas de episodios")
f.guardar_json({a: [dict(ep=x["ep"], eps=x["eps"], retorno=x["retorno"], traza=x["traza"]) for x in v] for a, v in FOTOS.items()},
               "repeticion_entrenamiento.json", "Semanas completas grabadas durante el entrenamiento para repetirlas en vivo en el dashboard")

LETRA = {"agua": "A", "estudio": "E", "tarea": "T", "dormir": "D"}
COL_RES = {"cumplido": SALVIA, "mas_tarde": BORGONA, "ignorado": "#B9AEA6", "": LILA}
caps = np.array(C.capacidades(C.cargar_perfil()))


def dibujar_semana(ax, foto, alg, chico=False):
    ax.imshow(caps, cmap=plt.matplotlib.colors.ListedColormap(["#F1EAE3", "#F7E3EA", "#FFFFFF"]), aspect="auto", vmin=0, vmax=2)
    for p in foto["traza"]:
        x, y = p["h"] - C.H0, p["d"]
        if p["a"]:
            ax.add_patch(plt.Circle((x, y), 0.38, color=COL_RES[p["resultado"]]))
            ax.text(x, y, LETRA[p["accion"]], ha="center", va="center", color="white", fontsize=6 if chico else 8, fontweight="bold")
        else:
            ax.plot(x, y, ".", color="#CBBFB6", ms=3)
    ax.set_xticks(range(0, C.NH, 3 if chico else 1), [f"{C.H0 + h}" for h in range(0, C.NH, 3 if chico else 1)], fontsize=6 if chico else 8)
    ax.set_yticks(range(7), [d[:3] for d in DIAS_ES], fontsize=6 if chico else 8)
    ax.grid(False)
    ax.set_title(f"{A.NOMBRES[alg]} ep {foto['ep']}  eps {foto['eps']:.2f}  R {foto['retorno']:.1f}", fontsize=7.5 if chico else 11)


for alg, fotos in FOTOS.items():
    d = DIR_FOTOS / alg
    d.mkdir(parents=True, exist_ok=True)
    for viejo in d.glob("*.png"):
        viejo.unlink()
    cuadros = []
    for ft in fotos:
        fig, ax = plt.subplots(figsize=(9, 4))
        dibujar_semana(ax, ft, alg)
        ruta = d / f"ep_{ft['ep']:05d}.png"
        fig.savefig(ruta, dpi=90, bbox_inches="tight")
        plt.close(fig)
        cuadros.append(imageio.imread(ruta))
    h0 = min(c.shape[0] for c in cuadros)
    w0 = min(c.shape[1] for c in cuadros)
    imageio.mimsave(d / "entrenamiento.gif", [c[:h0, :w0] for c in cuadros], duration=0.7, loop=0)
    f.log("fotos", f"Fotos del entrenamiento de {A.NOMBRES[alg]}", f"{len(fotos)} fotos y un GIF", archivo=f"salidas/fase_07/fotos_entrenamiento/{alg}")

# 1 curvas
fig, ax = plt.subplots(figsize=(11, 5))
w = max(50, N_EP // 60)
for a in A.ALGORITMOS:
    Mv = np.array([np.convolve(c, np.ones(w) / w, mode="valid") for c in H[a]["retorno"]])
    x = np.arange(Mv.shape[1]) + w
    ax.plot(x, Mv.mean(0), color=ALGO_COLOR[a], lw=2, label=A.NOMBRES[a])
    ax.fill_between(x, Mv.min(0), Mv.max(0), color=ALGO_COLOR[a], alpha=0.15)
ax.set_xlabel("Semanas simuladas")
ax.set_ylabel("Retorno por semana")
ax.set_title("Curvas de aprendizaje del coach")
ax.legend()
nota(ax, f"{len(SEMILLAS)} semillas por algoritmo\nBanda: minimo y maximo entre semillas", x=0.02, ha="left")
f.img(fig, "curvas_aprendizaje", "Curvas de aprendizaje",
      "El retorno sube mientras la exploracion baja. Q-learning, SARSA y Expected SARSA llegan a niveles parecidos; Dyna-Q aprende mas lento en este entorno muy aleatorio.", principal=True)

# 2 error TD
fig, ax = plt.subplots(figsize=(10, 4.2))
for a in A.ALGORITMOS:
    Mv = np.array([np.convolve(c, np.ones(w) / w, mode="valid") for c in H[a]["td_abs"]]).mean(0)
    ax.plot(np.arange(len(Mv)) + w, Mv, color=ALGO_COLOR[a], label=A.NOMBRES[a])
ax.set_yscale("log")
ax.set_xlabel("Semanas simuladas")
ax.set_ylabel("|error TD| medio")
ax.set_title("El error de diferencia temporal disminuye: la tabla Q se estabiliza")
ax.legend()
f.img(fig, "error_td", "Error de diferencia temporal",
      "El error TD mide cuanto se corrige Q en cada paso. Cuando baja, la estimacion de valor esta cerca de satisfacer la ecuacion de Bellman.")

# 3 exploracion
fig, ax = plt.subplots(figsize=(9, 4))
eps = H["qlearning"]["eps"][0]
ax.plot(eps, color=BORGONA, lw=2.5, label="epsilon: probabilidad de explorar")
ax.fill_between(range(N_EP), eps, color=ROSA_BEBE, alpha=0.6, label="Explorar")
ax.fill_between(range(N_EP), eps, 1, color=LILA_BEBE, alpha=0.6, label="Explotar")
ax.set_xlabel("Semanas simuladas")
ax.set_ylim(0, 1.02)
ax.set_title("Exploracion frente a explotacion")
ax.legend(loc="center right")
f.img(fig, "exploracion", "Calendario de exploracion epsilon",
      "Al principio el agente prueba acciones al azar para conocer el entorno. Luego explota lo aprendido. Nunca baja de 0.05 para seguir descubriendo.")

# 4 costo de explorar
fig, ax = plt.subplots(figsize=(10, 4))
for a in A.ALGORITMOS:
    Mv = np.array([np.convolve(c, np.ones(w) / w, mode="valid") for c in H[a]["mas_tarde"]]).mean(0)
    ax.plot(np.arange(len(Mv)) + w, Mv, color=ALGO_COLOR[a], label=A.NOMBRES[a])
ax.set_xlabel("Semanas simuladas")
ax.set_ylabel("Mas tarde por semana")
ax.set_title("Castigos durante el entrenamiento: veces que la persona pulsa Mas tarde")
ax.legend()
f.img(fig, "castigos_entrenamiento", "Castigos durante el entrenamiento",
      "Al inicio el agente molesta mucho y recibe castigos. A medida que aprende, los Mas tarde caen. SARSA castiga su propia exploracion y por eso es algo mas prudente.")


def mosaico(alg, nombre, titulo):
    fs = FOTOS[alg]
    idx = np.linspace(0, len(fs) - 1, 9).astype(int)
    fig, axs = plt.subplots(3, 3, figsize=(15, 8.5))
    for ax, i in zip(axs.flat, idx):
        dibujar_semana(ax, fs[i], alg, chico=True)
    fig.suptitle(titulo + ". Letra: A agua, E estudio, T tarea, D dormir. Verde cumplio, rojo Mas tarde, gris ignorado", fontsize=11)
    fig.tight_layout()
    return fig


f.img(mosaico("qlearning", "fotos_q", "Fotos del entrenamiento de Q-learning"), "fotos_qlearning", "Fotos del entrenamiento de Q-learning",
      "Nueve fotos de la misma semana de la usuaria en distintos momentos del entrenamiento. Al inicio el agente avisa al azar y recibe rojos; al final avisa menos, en mejores horas, y casi todo es verde.", principal=True)
f.img(mosaico("sarsa", "fotos_s", "Fotos del entrenamiento de SARSA"), "fotos_sarsa", "Fotos del entrenamiento de SARSA",
      "La misma secuencia para SARSA. Se puede comparar con la de Q-learning foto por foto.")

# 7 recorrido de un dia con la politica final
fin = FOTOS["qlearning"][-1]
sab = [p for p in fin["traza"] if p["d"] == 5]
fig, axs = plt.subplots(3, 3, figsize=(15, 6.5))
acum = 0.0
pasos = np.linspace(0, len(sab) - 1, 9).astype(int)
acums = np.cumsum([p["r"] for p in sab])
for ax, k in zip(axs.flat, pasos):
    fila = caps[5:6]
    ax.imshow(fila, cmap=plt.matplotlib.colors.ListedColormap(["#F1EAE3", "#F7E3EA", "#FFFFFF"]), aspect="auto", vmin=0, vmax=2)
    for p in sab[:k + 1]:
        x = p["h"] - C.H0
        if p["a"]:
            ax.add_patch(plt.Circle((x, 0), 0.35, color=COL_RES[p["resultado"]]))
            ax.text(x, 0, LETRA[p["accion"]], ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    x = sab[k]["h"] - C.H0
    ax.add_patch(plt.Rectangle((x - 0.5, -0.5), 1, 1, fill=False, ec=MARINO, lw=2.5))
    ax.set_yticks([])
    ax.set_xticks(range(0, C.NH, 2), [f"{C.H0 + h}" for h in range(0, C.NH, 2)], fontsize=7)
    ax.grid(False)
    ax.set_title(f"{sab[k]['h']}:00  accion {sab[k]['accion']}  R acumulada {acums[k]:.2f}", fontsize=9)
fig.suptitle("Recorrido de un sabado con la politica final: el recuadro azul es la hora en que decide el agente", fontsize=12)
fig.tight_layout()
f.img(fig, "recorrido_sabado", "Recorrido de un dia paso a paso",
      "Como la bolita del ejercicio de clase: el agente avanza hora por hora, decide y acumula recompensa. Este recorrido es el que el dashboard repite en vivo.", principal=True)

# 8 recompensa acumulada en la semana, inicio frente a final
fig, ax = plt.subplots(figsize=(10, 4.3))
for ft, c, lab in ((FOTOS["qlearning"][0], AZUL_POLVO, "Episodio 0, al azar"), (FOTOS["qlearning"][len(FOTOS["qlearning"]) // 2], ORO, "Mitad del entrenamiento"),
                   (FOTOS["qlearning"][-1], BORGONA, "Politica final")):
    ax.plot(np.cumsum([p["r"] for p in ft["traza"]]), color=c, lw=2.2, label=f"{lab}, R {ft['retorno']:.1f}")
ax.set_xlabel("Decision dentro de la semana")
ax.set_ylabel("Recompensa acumulada")
ax.set_title("Recompensa acumulada dentro de una misma semana")
ax.legend()
f.img(fig, "recompensa_acumulada", "Recompensa acumulada dentro de la semana",
      "La misma semana y la misma persona: la politica final acumula mas recompensa porque elige mejor cuando hablar y cuando callar.")

# 9 acciones a lo largo del entrenamiento
tipos = ["silencio"] + C.TIPOS
props = np.array([[sum(p["accion"] == t for p in ft["traza"]) / len(ft["traza"]) for t in tipos] for ft in FOTOS["qlearning"]])
fig, ax = plt.subplots(figsize=(10, 4.3))
ax.stackplot([ft["ep"] for ft in FOTOS["qlearning"]], props.T, labels=tipos, colors=["#D8CFC7", AZUL_POLVO, BORGONA, ORO, MARINO], alpha=0.9)
ax.set_xscale("symlog", linthresh=100)
ax.set_xlabel("Episodio")
ax.set_ylabel("Proporcion de decisiones")
ax.set_title("Que decide el agente a medida que aprende, Q-learning")
ax.legend(fontsize=8, loc="upper right")
f.img(fig, "acciones_en_el_tiempo", "Distribucion de acciones durante el entrenamiento",
      "El silencio crece: el agente aprende que no todas las horas merecen un aviso. Los avisos de estudio y dormir se mantienen porque son los que mas recompensa traen.")

# 10 cobertura de estados
fig, ax = plt.subplots(figsize=(9, 4))
for a in ("qlearning", "sarsa"):
    ax.plot([ft["ep"] for ft in FOTOS[a]], [ft["visitados"] for ft in FOTOS[a]], "o-", color=ALGO_COLOR[a], label=A.NOMBRES[a])
ax.set_xscale("symlog", linthresh=100)
ax.set_xlabel("Episodio")
ax.set_ylabel("Estados con valor aprendido")
env0 = nuevo_env(0)
ax.set_title(f"Cobertura del espacio de estados, de {env0.NS:,} posibles".replace(",", "."))
ax.legend()
f.img(fig, "cobertura_estados", "Estados visitados durante el entrenamiento",
      "Solo una fraccion de los estados posibles ocurre en la practica. La tabla Q aprende donde la vida real pasa.")
f.metrica("estados_posibles", env0.NS, "Tamano del espacio de estados del coach")
f.metrica("estados_visitados", FOTOS["qlearning"][-1]["visitados"], "Estados con algun valor aprendido al final, Q-learning semilla 0")

# 11 tiempo de computo
fig, ax = plt.subplots(figsize=(7.5, 4))
ax.bar([A.NOMBRES[a] for a in A.ALGORITMOS], [DUR[a] for a in A.ALGORITMOS], color=[ALGO_COLOR[a] for a in A.ALGORITMOS])
for i, a in enumerate(A.ALGORITMOS):
    ax.text(i, DUR[a] + 0.5, f"{DUR[a]:.0f} s", ha="center")
ax.set_ylabel(f"Segundos por {N_EP} semanas")
ax.set_title("Costo de computo por algoritmo")
f.img(fig, "tiempo_computo", "Tiempo de entrenamiento",
      "Dyna-Q hace pasos de planificacion extra por cada paso real y cuesta varias veces mas. Los metodos TD simples corren en segundos en una laptop.")

# 12 balance recompensa y castigo
pos = [sum(p["r"] for p in ft["traza"] if p["r"] > 0) for ft in FOTOS["qlearning"]]
neg = [sum(p["r"] for p in ft["traza"] if p["r"] < 0) for ft in FOTOS["qlearning"]]
x = np.arange(len(pos))
fig, ax = plt.subplots(figsize=(10, 4.3))
ax.bar(x, pos, color=SALVIA, label="Recompensas")
ax.bar(x, neg, color=BORGONA, label="Castigos")
ax.plot(x, np.array(pos) + np.array(neg), "o-", color=MARINO, label="Neto")
ax.set_xticks(x, [ft["ep"] for ft in FOTOS["qlearning"]], rotation=45, fontsize=7)
ax.set_xlabel("Episodio de la foto")
ax.set_title("Recompensas y castigos en cada foto del entrenamiento")
ax.legend()
f.img(fig, "balance_recompensas", "Balance de recompensas y castigos",
      "Los castigos se reducen con el entrenamiento mientras las recompensas suben: el agente aprende a no molestar sin dejar de ayudar.")

f.cerrar(f"Se entrenaron {len(A.ALGORITMOS)} algoritmos con {len(SEMILLAS)} semillas y {N_EP} semanas cada uno. Se guardaron {sum(len(v) for v in FOTOS.values())} fotos.",
         hallazgos=["La exploracion inicial produce muchos castigos; el calendario de epsilon los reduce rapido.",
                    "Dyna-Q no aprovecha su modelo porque el entorno es muy aleatorio y el modelo guarda solo la ultima transicion.",
                    "Las fotos muestran como el agente pasa de avisar al azar a avisar en pocas horas bien elegidas."])
