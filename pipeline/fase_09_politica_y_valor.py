"""FASE 09. Politica aprendida y funcion de valor.

Entrada : tabla Q ganadora (fase 08) y tablas de visitas (fase 07).
Salida  : mapas de la politica, de la funcion de valor y de la ventaja; explicacion de decisiones.
Por que : un agente que no se puede explicar no se puede defender. Aqui se abre la tabla Q para mostrar
          que aprendio y por que decide lo que decide.
"""
import random

from comun import *  # noqa: F401,F403
from bloom.mineria.clustering import TiposDia
from bloom.rl import agentes as A
from bloom.rl import coach as C

f = Fase(9, "Politica aprendida y funcion de valor",
         "Interpretar la tabla Q: que hace el agente, cuanto valora cada situacion y por que.",
         entradas=["modelos/coach/q_coach_final.npz", "modelos/coach/n_*.npy"],
         salidas=["valor_por_estado.csv", "explicaciones.csv"],
         modelos=["Politica codiciosa pi(s) = argmax_a Q(s,a)", "V(s) = max_a Q(s,a)", "Ventaja A(s,a) = Q(s,a) - V(s)"],
         teoria="La funcion de valor resume la recompensa futura esperada; la politica codiciosa sobre Q es la politica aprendida.")

fin = np.load(rutas.MODELOS / "coach" / "q_coach_final.npz")
Q = fin["Q"].astype(np.float64)
alg, semilla = str(fin["algoritmo"]), int(fin["semilla"])
Nv = np.load(rutas.MODELOS / "coach" / f"n_{alg}_s{semilla}.npy")
td = TiposDia.cargar(rutas.MODELOS / "tipos_dia.json")
FORMA = (td.k, C.NF, 3, 3, 3, 3, 3, 3, 2)
CAMPOS = ["tipo_dia", "franja", "agua", "estudio", "tareas", "animo", "avisos", "propension", "fatiga"]
vis = Nv.sum(1) > 0
idx = np.where(vis)[0]
dec = np.array(np.unravel_index(idx, FORMA)).T
V = np.array([Q[s][Nv[s] > 0].max() for s in idx])
pi = np.array([np.flatnonzero(Nv[s] > 0)[np.argmax(Q[s][Nv[s] > 0])] for s in idx])
vdf = pd.DataFrame(dec, columns=CAMPOS).assign(estado=idx, V=V, accion=[(["silencio"] + C.TIPOS)[a] for a in pi], visitas=Nv[idx].sum(1))
f.guardar_csv(vdf, "valor_por_estado.csv", "Valor, accion elegida y visitas de cada estado visitado")
f.metrica("estados_interpretados", len(idx), "Estados visitados en el entrenamiento del modelo ganador")
FR = ["5-7h", "8-11h", "12-14h", "15-18h", "19-20h", "21h", "22h"]
ACC = ["silencio"] + C.TIPOS
COLA = {"silencio": "#D8CFC7", "agua": AZUL_POLVO, "estudio": BORGONA, "tarea": ORO, "dormir": MARINO}

# 1 politica en la semana del perfil real
env = C.SemanaEnv(C.cargar_perfil(), td, random.Random(31))
cnt = {}
for w in range(30):
    traza, _ = A.episodio_trazado(A.politica_q(Q), env, C.usuario_perfil_real(), seed=w)
    for p in traza:
        cnt.setdefault((p["d"], p["h"]), {}).setdefault(p["accion"], 0)
        cnt[(p["d"], p["h"])][p["accion"]] += 1
M = np.full((7, C.NH), np.nan)
fig, ax = plt.subplots(figsize=(13, 4.3))
for (d, h), c in cnt.items():
    top = max(c, key=c.get)
    M[d, h - C.H0] = ACC.index(top)
    if top != "silencio":
        ax.text(h - C.H0, d, f"{top}\n{100 * c[top] / sum(c.values()):.0f}%", ha="center", va="center", fontsize=6.5, color="white")
ax.imshow(M, cmap=plt.matplotlib.colors.ListedColormap([COLA[a] for a in ACC]), vmin=-0.5, vmax=4.5, aspect="auto")
ax.set_yticks(range(7), DIAS_ES)
ax.set_xticks(range(C.NH), [f"{h}h" for h in range(C.H0, C.H1 + 1)], fontsize=8)
ax.grid(False)
ax.set_title(f"Politica aprendida por {A.NOMBRES[alg]} en la semana de la usuaria: accion mas frecuente en 30 semanas")
f.img(fig, "politica_semana", "Mapa de la politica en la semana de la usuaria",
      "Cada celda muestra lo que el agente hace con mas frecuencia a esa hora. Celdas vacias son horas ocupadas donde no decide. Avisa de estudio en las micro ventanas de la manana, del almuerzo y del regreso, y de dormir a las 21:00. Las celdas de 8h a 11h entre semana aparecen solo cuando una clase se suspende.", principal=True)

# 2 valor por tipo de dia y franja
piv = vdf.groupby(["tipo_dia", "franja"]).V.mean().unstack().reindex(index=range(td.k), columns=range(C.NF))
fig, ax = plt.subplots(figsize=(10, 4))
im = ax.imshow(piv.values, cmap=CMAP_ROSA, aspect="auto")
ax.set_yticks(range(td.k), td.nombres, fontsize=8)
ax.set_xticks(range(C.NF), FR)
for i in range(td.k):
    for j in range(C.NF):
        if not np.isnan(piv.values[i, j]):
            ax.text(j, i, f"{piv.values[i, j]:.1f}", ha="center", va="center", fontsize=8)
ax.grid(False)
ax.set_title("Funcion de valor V(s) promedio por tipo de dia y franja")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "valor_tipo_franja", "Funcion de valor por tipo de dia y franja",
      "El valor es mas alto temprano porque queda todo el dia por delante. Los fines de semana valen mas porque hay mas oportunidades de cumplir.", principal=True)

# 3 distribucion de Q por accion
fig, ax = plt.subplots(figsize=(9, 4.3))
datos = [Q[idx, a][Nv[idx, a] > 0] for a in range(C.NA)]
vp = ax.violinplot(datos, showmedians=True)
for b, a in zip(vp["bodies"], ACC):
    b.set_facecolor(COLA[a])
    b.set_alpha(0.75)
ax.set_xticks(range(1, C.NA + 1), ACC)
ax.set_ylabel("Q(s,a)")
ax.set_title("Distribucion de los valores Q por accion")
f.img(fig, "q_por_accion", "Distribucion de Q por accion",
      "Los avisos de dormir y de estudio alcanzan los valores mas altos; el agua aporta poco porque la usuaria toma agua sin que se lo pidan.")

# 4 y 5 accion segun animo y segun avisos del dia
for campo, et, nombre, expl in (("animo", ["bajo", "medio", "alto"], "accion_segun_animo",
                                 "Con animo bajo el agente elige mas silencio: aprendio que insistir cuando la persona esta mal produce Mas tarde."),
                                ("avisos", ["0", "1 a 3", "4 o mas"], "accion_segun_avisos",
                                 "Mientras mas avisos lleva el dia, mas silencio. Es la fatiga aprendida sin que nadie la programe.")):
    tab = pd.crosstab(vdf[campo], vdf.accion, normalize="index").reindex(columns=ACC, fill_value=0)
    fig, ax = plt.subplots(figsize=(8, 4))
    abajo = np.zeros(len(tab))
    for a in ACC:
        ax.bar([et[i] for i in tab.index], tab[a], bottom=abajo, color=COLA[a], label=a)
        abajo += tab[a].values
    ax.set_ylabel("Proporcion de estados")
    ax.set_xlabel(campo.capitalize())
    ax.set_title(f"Accion elegida segun {campo}")
    ax.legend(fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.15))
    f.img(fig, nombre, f"Accion elegida segun {campo}", expl)

# 6 acuerdo con SARSA
otro = "sarsa" if alg != "sarsa" else "qlearning"
Q2 = np.load(rutas.MODELOS / "coach" / f"q_{otro}_s0.npy")
acuerdo = np.array([np.argmax(Q[s][Nv[s] > 0]) == np.argmax(Q2[s][Nv[s] > 0]) for s in idx])
ac = pd.Series(acuerdo).groupby(vdf.franja.values).mean() * 100
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar([FR[i] for i in ac.index], ac.values, color=LILA)
ax.axhline(acuerdo.mean() * 100, color=BORGONA, ls="--", label=f"Total {acuerdo.mean() * 100:.0f} %")
ax.set_ylim(0, 105)
ax.set_ylabel("% de estados con la misma accion")
ax.set_title(f"Coincidencia entre {A.NOMBRES[alg]} y {A.NOMBRES[otro]}")
ax.legend()
f.img(fig, "acuerdo_politicas", "Coincidencia entre politicas",
      "Dos algoritmos distintos llegan en gran parte a las mismas decisiones. Las diferencias estan en estados poco visitados.")
f.metrica("acuerdo_politicas_pct", round(acuerdo.mean() * 100, 1), f"Estados en que {alg} y {otro} eligen la misma accion", "%")

# 7 visitas
vv = vdf.groupby(["tipo_dia", "franja"]).visitas.sum().unstack().reindex(index=range(td.k), columns=range(C.NF)).fillna(0)
fig, ax = plt.subplots(figsize=(10, 4))
im = ax.imshow(np.log10(vv.values + 1), cmap=CMAP_LILA, aspect="auto")
ax.set_yticks(range(td.k), td.nombres, fontsize=8)
ax.set_xticks(range(C.NF), FR)
ax.grid(False)
ax.set_title("Experiencia acumulada: log10 de visitas por tipo de dia y franja")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "visitas", "Mapa de visitas", "Donde hay mas visitas, la estimacion de Q es mas confiable. Las franjas de lunes a jueves concentran la experiencia.")

# 8 explicacion de una decision
ej = vdf[(vdf.franja == 1) & (vdf.visitas > 50)].sort_values("visitas", ascending=False).iloc[0]
s = int(ej.estado)
fig, ax = plt.subplots(figsize=(8, 4))
vals = [Q[s, a] if Nv[s, a] > 0 else np.nan for a in range(C.NA)]
ax.bar(ACC, vals, color=[COLA[a] for a in ACC], edgecolor=[NEGRO if a == ej.accion else "white" for a in ACC], linewidth=2)
for i, v in enumerate(vals):
    if not np.isnan(v):
        ax.text(i, v + 0.05, f"{v:.2f}", ha="center")
ax.set_ylabel("Q(s,a)")
ax.set_title(f"Por que eligio '{ej.accion}': {td.nombres[int(ej.tipo_dia)]}, franja {FR[int(ej.franja)]}, {int(ej.avisos)} nivel de avisos")
f.img(fig, "explicacion_decision", "Explicacion de una decision concreta",
      "La app muestra este mismo grafico en el Laboratorio: el agente elige la accion con mayor Q entre las que permiten las reglas.", principal=True)
f.guardar_csv(pd.DataFrame([dict(estado=s, accion=ACC[a], Q=vals[a]) for a in range(C.NA)]), "explicaciones.csv", "Valores Q del estado de ejemplo")

# 9 ventaja
adv = np.concatenate([Q[s][Nv[s] > 0] - Q[s][Nv[s] > 0].max() for s in idx])
fig, ax = plt.subplots(figsize=(8, 4))
ax.hist(adv[adv < 0], bins=50, color=ROSA, edgecolor="white")
ax.set_xlabel("A(s,a) = Q(s,a) - V(s) para acciones no elegidas")
ax.set_title("Cuanto se pierde por no elegir la mejor accion")
nota(ax, f"Mediana {np.median(adv[adv < 0]):.2f}")
f.img(fig, "ventaja", "Distribucion de la ventaja",
      "Ventajas cercanas a cero indican decisiones casi indiferentes; las muy negativas son errores caros que el agente aprendio a evitar.")

# 10 valor segun propension y fatiga
pv = vdf.groupby(["propension", "fatiga"]).V.mean().unstack()
fig, ax = plt.subplots(figsize=(7, 4))
for j, c in zip(pv.columns, [SALVIA, BORGONA]):
    ax.plot(["baja", "media", "alta"][:len(pv)], pv[j], "o-", color=c, lw=2, label="se cansa rapido" if j else "tolera avisos")
ax.set_xlabel("Propension a estudiar estimada del historial")
ax.set_ylabel("V(s) medio")
ax.set_title("El valor depende de quien es la persona")
ax.legend()
f.img(fig, "valor_por_persona", "Valor segun rasgos observables de la persona",
      "Estas dos variables las estima la app con el historial de respuestas. Permiten que una sola tabla Q sirva para personas distintas.")

f.cerrar(f"La politica de {A.NOMBRES[alg]} se interpreto sobre {len(idx)} estados visitados.",
         hallazgos=["El agente avisa de estudio en las micro ventanas y guarda silencio en las horas de mayor carga.",
                    "La fatiga y el animo aparecen como reglas aprendidas: mas avisos o animo bajo llevan a silencio.",
                    f"Coincide con {A.NOMBRES[otro]} en {acuerdo.mean() * 100:.0f} % de los estados."])
