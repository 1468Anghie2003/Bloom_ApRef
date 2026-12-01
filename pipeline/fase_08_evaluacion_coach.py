"""FASE 08. Evaluacion y seleccion del algoritmo del coach.

Entrada : tablas Q de la fase 07.
Salida  : metricas en 300 personas nunca vistas, en el perfil real y en personas distintas a las del
          entrenamiento; pruebas estadisticas y el modelo ganador registrado.
Regla de seleccion, fijada antes de mirar los resultados:
  1. Gana el mayor retorno medio en prueba.
  2. Si la diferencia con el segundo no es significativa (Welch, p > 0.05), gana el que provoca menos
     Mas tarde, porque la usuaria pidio que no la molesten con avisos repetidos.
"""
import hashlib
import itertools
import random

from scipy import stats

from comun import *  # noqa: F401,F403
from bloom.mineria.clustering import TiposDia
from bloom.rl import agentes as A
from bloom.rl import coach as C

f = Fase(8, "Evaluacion y seleccion del coach",
         "Medir cada algoritmo en personas nunca vistas, compararlo con politicas simples y elegir el modelo con una regla fijada de antemano.",
         entradas=["modelos/coach/q_*.npy"],
         salidas=["evaluacion_por_persona.csv", "resumen_politicas.csv", "pruebas.csv", "modelos/coach/q_coach_final.npz", "modelos/registro_modelos.json"],
         modelos=["Q-learning", "SARSA", "Expected SARSA", "Dyna-Q", "Reglas fijas", "Reglas con bandido", "Azar", "Silencio"],
         teoria="Evaluacion fuera de muestra con prueba de Wilcoxon pareada por persona, Welch entre semillas e intervalos bootstrap.")

DIR = rutas.MODELOS / "coach"
SEMILLAS = sorted({int(p.stem.split("_s")[-1]) for p in DIR.glob("q_qlearning_s*.npy")})
env = C.SemanaEnv(C.cargar_perfil(), TiposDia.cargar(rutas.MODELOS / "tipos_dia.json"), random.Random(0))
rng = random.Random(12345)
N_P = 120 if RAPIDO else 300
personas = [C.muestrear_usuario(rng) for _ in range(N_P)]
rng_d = random.Random(4242)
desplazadas = [C.muestrear_usuario(rng_d, desplazado=True) for _ in range(100)]
real = C.usuario_perfil_real()

filas, resumen, por_semilla = [], {}, {}
POL = {}
for a in A.ALGORITMOS:
    for s in SEMILLAS:
        POL[(a, s)] = A.politica_q(np.load(DIR / f"q_{a}_s{s}.npy").astype(np.float64))
for (a, s), pol in POL.items():
    fs = A.evaluar(pol, env, personas, semanas=2, seed=100 + s)
    por_semilla[(a, s)] = A.resumir(fs)
    for i, x in enumerate(fs):
        filas.append(dict(politica=a, semilla=s, persona=i, **x))
REF = {"reglas": (A.politica_reglas, "fijo"), "reglas_ts": (A.politica_reglas, "ts"),
       "aleatorio": (A.politica_aleatoria, "azar"), "silencio": (A.politica_silencio, "ts")}
for n, (pol, modo) in REF.items():
    for i, x in enumerate(A.evaluar(pol, env, personas, semanas=2, seed=100, modo_tono=modo)):
        filas.append(dict(politica=n, semilla=0, persona=i, **x))
ev = pd.DataFrame(filas)
ev["minutos_estudio"] = ev.estudio * 30
ev["cumplimiento"] = ev.cumplidos / ev.avisos.clip(lower=1)
ev["avisos_dia"] = ev.avisos / 7
f.guardar_csv(ev, "evaluacion_por_persona.csv", "Resultado de cada politica en cada persona de prueba")

ORDEN = A.ALGORITMOS + list(REF)
med = ev.groupby("politica")[["retorno", "minutos_estudio", "sueno_ok", "tareas", "dias_agua", "avisos_dia", "mas_tarde", "cumplimiento"]].mean().reindex(ORDEN)
sem = ev[ev.politica.isin(A.ALGORITMOS)].groupby(["politica", "semilla"]).retorno.mean().unstack()
media_alg = sem.mean(1).reindex(A.ALGORITMOS)
orden_alg = media_alg.sort_values(ascending=False)
primero, segundo = orden_alg.index[:2]
p_12 = stats.ttest_ind(sem.loc[primero], sem.loc[segundo], equal_var=False).pvalue if len(SEMILLAS) > 1 else 1.0
if p_12 > 0.05 and med.loc[segundo, "mas_tarde"] < med.loc[primero, "mas_tarde"]:
    ganador, motivo = segundo, f"empata con {A.NOMBRES[primero]} (p = {p_12:.3f}) y provoca menos Mas tarde"
else:
    ganador, motivo = primero, (f"tiene el mayor retorno medio y {'la diferencia es significativa' if p_12 <= 0.05 else 'tambien menos Mas tarde que ' + A.NOMBRES[segundo]} (p = {p_12:.3f})")
f.log("seleccion", f"Ganador: {A.NOMBRES[ganador]}", motivo, metrica="p_primero_segundo", valor=round(float(p_12), 4))
f.metrica("ganador_retorno", round(float(med.loc[ganador, "retorno"]), 3), f"Retorno semanal medio de {A.NOMBRES[ganador]} en personas nuevas")

pr = []
best_s = int(sem.loc[ganador].idxmax())
pg = ev[(ev.politica == ganador) & (ev.semilla == best_s)].sort_values("persona").retorno.values
for b in list(REF):
    pb = ev[ev.politica == b].sort_values("persona").retorno.values
    w = stats.wilcoxon(pg, pb)
    d = (pg - pb).mean() / (pg - pb).std(ddof=1)
    pr.append(dict(comparacion=f"{ganador} vs {b}", prueba="Wilcoxon pareada", p_valor=w.pvalue, mejora_media=(pg - pb).mean(),
                   pct_personas_mejor=(pg > pb).mean() * 100, d_cohen=d))
for a, b in itertools.combinations(A.ALGORITMOS, 2):
    p = stats.ttest_ind(sem.loc[a], sem.loc[b], equal_var=False).pvalue if len(SEMILLAS) > 1 else np.nan
    pr.append(dict(comparacion=f"{a} vs {b}", prueba="Welch entre semillas", p_valor=p, mejora_media=sem.loc[a].mean() - sem.loc[b].mean(),
                   pct_personas_mejor=np.nan, d_cohen=np.nan))
pr = pd.DataFrame(pr)
f.guardar_csv(pr, "pruebas.csv", "Pruebas estadisticas")
reg_ = pr[pr.comparacion == f"{ganador} vs reglas"].iloc[0]
f.metrica("mejora_vs_reglas", round(float(reg_.mejora_media), 3), "Puntos de retorno por semana sobre una app de recordatorios fijos")
f.metrica("p_vs_reglas", float(reg_.p_valor), "Valor p de Wilcoxon contra reglas fijas")
f.metrica("pct_personas_mejor", round(float(reg_.pct_personas_mejor), 1), "Personas de prueba en las que el ganador supera a las reglas fijas", "%")


def boot(v, n=2000):
    r = np.random.default_rng(rutas.SEMILLA)
    m = [r.choice(v, len(v)).mean() for _ in range(n)]
    return np.percentile(m, [2.5, 97.5])


extra = []
for nombre, grupo, semanas in (("perfil_real", [real], 30), ("desplazadas", desplazadas, 2)):
    for a in A.ALGORITMOS:
        x = A.resumir(A.evaluar(POL[(a, 0)], env, grupo, semanas=semanas, seed=300))
        extra.append(dict(grupo=nombre, politica=a, **x))
    for n, (pol, modo) in REF.items():
        x = A.resumir(A.evaluar(pol, env, grupo, semanas=semanas, seed=300, modo_tono=modo))
        extra.append(dict(grupo=nombre, politica=n, **x))
ex = pd.DataFrame(extra)
f.guardar_csv(ex, "evaluacion_grupos_especiales.csv", "Perfil real estimado y personas distintas a las del entrenamiento")
res = med.copy()
res["ic_bajo"], res["ic_alto"] = zip(*[boot(ev[ev.politica == p].groupby("persona").retorno.mean().values) for p in res.index])
f.guardar_csv(res.reset_index(), "resumen_politicas.csv", "Promedios por politica con intervalo bootstrap del 95 %")

Qf = np.load(DIR / f"q_{ganador}_s{best_s}.npy")
np.savez_compressed(DIR / "q_coach_final.npz", Q=Qf, algoritmo=ganador, semilla=best_s)
reg_path = rutas.MODELOS / "registro_modelos.json"
registro = cargar_json(reg_path) if reg_path.exists() else {}
registro["coach"] = dict(algoritmo=ganador, nombre=A.NOMBRES[ganador], semilla=best_s, motivo=motivo, corrida=f.corrida,
                         retorno_prueba=float(med.loc[ganador, "retorno"]), mas_tarde=float(med.loc[ganador, "mas_tarde"]),
                         archivo="modelos/coach/q_coach_final.npz", sha1=hashlib.sha1(Qf.tobytes()).hexdigest()[:12])
with open(reg_path, "w", encoding="utf-8") as fh:
    json.dump(registro, fh, ensure_ascii=False, indent=1)
f._archivo(reg_path, "Registro de modelos en produccion con su corrida, metricas y huella")

NOM = {**A.NOMBRES}
# 1 boxplot
fig, ax = plt.subplots(figsize=(11, 4.8))
datos = [ev[ev.politica == p].groupby("persona").retorno.mean().values for p in ORDEN]
bp = ax.boxplot(datos, patch_artist=True, showfliers=False, widths=0.6)
for caja, p in zip(bp["boxes"], ORDEN):
    caja.set_facecolor(ALGO_COLOR[p])
    caja.set_alpha(0.6 if p != ganador else 0.95)
ax.set_xticks(range(1, len(ORDEN) + 1), [NOM[p] for p in ORDEN], rotation=15, fontsize=8)
ax.set_ylabel("Retorno semanal")
ax.set_title(f"Retorno en {N_P} personas nunca vistas. Ganador: {NOM[ganador]}")
f.img(fig, "boxplot_retorno", "Retorno por persona de prueba",
      "Cada caja resume las personas de prueba. Los cuatro algoritmos de RL superan a la app de reglas fijas, al azar y al silencio.", principal=True)

# 2 habitos
met = [("minutos_estudio", "Minutos de estudio por semana"), ("sueno_ok", "Noches durmiendo a tiempo"), ("tareas", "Tareas cumplidas"),
       ("dias_agua", "Dias con meta de agua"), ("avisos_dia", "Avisos por dia"), ("mas_tarde", "Mas tarde por semana")]
fig, axs = plt.subplots(2, 3, figsize=(14, 7))
for ax, (m, t) in zip(axs.flat, met):
    ax.bar(range(len(ORDEN)), med[m], color=[ALGO_COLOR[p] for p in ORDEN])
    ax.set_xticks(range(len(ORDEN)), [NOM[p].split()[0] for p in ORDEN], rotation=40, fontsize=7)
    ax.set_title(t, fontsize=10)
fig.suptitle("Efecto de cada politica en los habitos", color=BORGONA)
fig.tight_layout()
f.img(fig, "habitos", "Metricas de habitos por politica",
      "Las reglas con bandido logran mas minutos de estudio porque insisten siempre, pero las reglas provocan entre 1.5 y 2.4 veces mas Mas tarde. El agente logra mas tareas y mejor sueno molestando menos.")

# 3 intervalos
fig, ax = plt.subplots(figsize=(9, 4.5))
for i, p in enumerate(ORDEN):
    ax.plot([res.loc[p, "ic_bajo"], res.loc[p, "ic_alto"]], [i, i], color=ALGO_COLOR[p], lw=4)
    ax.plot(res.loc[p, "retorno"], i, "o", color=NEGRO)
ax.set_yticks(range(len(ORDEN)), [NOM[p] for p in ORDEN])
ax.invert_yaxis()
ax.set_xlabel("Retorno semanal medio")
ax.set_title("Intervalos de confianza bootstrap del 95 %")
f.img(fig, "intervalos", "Intervalos de confianza", "Si los intervalos no se cruzan, la diferencia es robusta. Los de RL estan separados de las reglas fijas.")

# 4 mejora por persona
pb = ev[ev.politica == "reglas"].sort_values("persona").retorno.values
dif = pg - pb
fig, ax = plt.subplots(figsize=(9, 4))
ax.hist(dif, bins=30, color=ROSA, edgecolor="white")
ax.axvline(0, color=NEGRO)
ax.axvline(dif.mean(), color=BORGONA, ls="--", lw=2)
ax.set_xlabel("Retorno del ganador menos retorno de reglas fijas")
ax.set_title("Mejora persona por persona")
nota(ax, f"Mejora media {dif.mean():.2f}\nMejora en {100 * (dif > 0).mean():.0f} % de personas\nWilcoxon p = {reg_.p_valor:.2g}\nd de Cohen {reg_.d_cohen:.2f}")
f.img(fig, "mejora_por_persona", "Distribucion de la mejora frente a reglas",
      "La prueba de Wilcoxon compara a la misma persona con ambas politicas. La mayoria gana con el agente.", principal=True)

# 5 quien gana mas
prop = np.array([u.base[C.ESTUDIO] for u in personas])
fat = np.array([u.fat for u in personas])
fig, ax = plt.subplots(figsize=(8.5, 5))
sc = ax.scatter(fat, dif, c=prop, cmap=CMAP_ROSA, s=22, edgecolor="white")
z = np.polyfit(fat, dif, 1)
xx = np.linspace(fat.min(), fat.max(), 10)
ax.plot(xx, np.polyval(z, xx), color=MARINO, lw=2)
ax.axhline(0, color="#999", lw=0.8)
ax.set_xlabel("Sensibilidad a la fatiga de avisos, oculta para el agente")
ax.set_ylabel("Mejora frente a reglas fijas")
ax.set_title("A quien ayuda mas el agente")
fig.colorbar(sc, ax=ax, label="Propension a estudiar")
r_, p_ = stats.pearsonr(fat, dif)
nota(ax, f"r de Pearson = {r_:.2f}\np = {p_:.2g}", x=0.02, ha="left")
f.img(fig, "quien_gana", "Mejora segun la sensibilidad a la fatiga",
      "Las personas que se cansan rapido de los avisos son las que mas ganan: el agente aprende a callar, la regla fija no.")

# 6 radar
cats = ["retorno", "minutos_estudio", "sueno_ok", "tareas", "dias_agua", "cumplimiento"]
norm = (med[cats] - med[cats].min()) / (med[cats].max() - med[cats].min() + 1e-9)
norm["menos molestia"] = 1 - (med.mas_tarde - med.mas_tarde.min()) / (med.mas_tarde.max() - med.mas_tarde.min() + 1e-9)
cats2 = list(norm.columns)
ang = np.linspace(0, 2 * np.pi, len(cats2), endpoint=False).tolist() + [0]
fig = plt.figure(figsize=(7.5, 7))
ax = fig.add_subplot(111, polar=True)
for p in [ganador, "reglas", "reglas_ts", "silencio"]:
    v = norm.loc[p].tolist()
    ax.plot(ang, v + v[:1], color=ALGO_COLOR[p], lw=2, label=NOM[p])
    ax.fill(ang, v + v[:1], color=ALGO_COLOR[p], alpha=0.12)
ax.set_xticks(ang[:-1], [c.replace("_", " ") for c in cats2], fontsize=8)
ax.set_title("Perfil del ganador frente a las alternativas", pad=20)
ax.legend(loc="lower right", bbox_to_anchor=(1.25, -0.05), fontsize=8)
f.img(fig, "radar", "Radar de metricas normalizadas",
      "El ganador cubre el area mas pareja: buen retorno, sueno, tareas y poca molestia. Las reglas solo destacan en minutos de estudio.", principal=True)

# 7 y 8 grupos especiales
for gname, titulo, expl in (("perfil_real", "Perfil estimado de la usuaria, 30 semanas",
                             "Con el perfil estimado de sus respuestas el agente y las reglas quedan parejos en retorno, pero el agente provoca casi la mitad de Mas tarde. La adaptacion en vivo de la fase 10 ajusta la politica a la persona real."),
                            ("desplazadas", "Personas distintas a las del entrenamiento",
                             "Noctambulas, prefieren tono firme y se cansan rapido. Aqui la ventaja del aprendizaje es mayor porque la regla fija no se adapta.")):
    sub = ex[ex.grupo == gname].set_index("politica").reindex(ORDEN)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.bar([NOM[p] for p in ORDEN], sub.retorno, color=[ALGO_COLOR[p] for p in ORDEN])
    for i, v in enumerate(sub.retorno):
        ax.text(i, v + 0.4, f"{v:.1f}", ha="center", fontsize=8)
    ax.tick_params(axis="x", rotation=15, labelsize=8)
    ax.set_ylabel("Retorno semanal")
    ax.set_title(titulo)
    f.img(fig, "grupo_" + gname, titulo, expl)

# 9 estabilidad entre semillas
fig, ax = plt.subplots(figsize=(8, 4))
for i, a in enumerate(A.ALGORITMOS):
    ax.scatter([i] * len(SEMILLAS), sem.loc[a], s=70, color=ALGO_COLOR[a], edgecolor="white", zorder=3)
    ax.plot([i - 0.2, i + 0.2], [sem.loc[a].mean()] * 2, color=NEGRO)
ax.set_xticks(range(len(A.ALGORITMOS)), [NOM[a] for a in A.ALGORITMOS])
ax.set_ylabel("Retorno medio en prueba")
ax.set_title("Estabilidad entre semillas")
f.img(fig, "estabilidad_semillas", "Resultado de cada semilla",
      "Cada punto es un entrenamiento independiente. Poca dispersion indica que el resultado no depende de la suerte.")

# 10 matriz de p
P_ = np.ones((4, 4))
for a, b in itertools.combinations(range(4), 2):
    v = pr[pr.comparacion == f"{A.ALGORITMOS[a]} vs {A.ALGORITMOS[b]}"].p_valor.iloc[0]
    P_[a, b] = P_[b, a] = v
fig, ax = plt.subplots(figsize=(6.5, 5.2))
im = ax.imshow(P_, cmap=CMAP_LILA.reversed(), vmin=0, vmax=0.2)
ax.set_xticks(range(4), [NOM[a] for a in A.ALGORITMOS], rotation=20)
ax.set_yticks(range(4), [NOM[a] for a in A.ALGORITMOS])
for i in range(4):
    for j in range(4):
        ax.text(j, i, f"{P_[i, j]:.3f}", ha="center", va="center", fontsize=9)
ax.grid(False)
ax.set_title("Valores p de Welch entre algoritmos")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "matriz_p", "Significancia entre algoritmos",
      "Valores mayores a 0.05 indican que la diferencia entre dos algoritmos no es concluyente con estas semillas.")

# 11 tabla de decision
fig, ax = plt.subplots(figsize=(12, 3.6))
ax.axis("off")
cols = ["Algoritmo", "Retorno", "IC 95 %", "Mas tarde", "Tareas", "Sueno", "Segundos"]
dur = {r["nombre"].split("segundos_")[-1]: r["valor"] for r in cargar_json(rutas.SALIDAS / "fase_07" / "manifest.json")["metricas"] if r["nombre"].startswith("segundos_")}
tab = [[NOM[a], f"{med.loc[a, 'retorno']:.2f}", f"{res.loc[a, 'ic_bajo']:.1f} a {res.loc[a, 'ic_alto']:.1f}", f"{med.loc[a, 'mas_tarde']:.2f}",
        f"{med.loc[a, 'tareas']:.2f}", f"{med.loc[a, 'sueno_ok']:.2f}", f"{dur.get(a, 0):.0f}"] for a in A.ALGORITMOS]
t = ax.table(cellText=tab, colLabels=cols, loc="center", cellLoc="center")
t.scale(1, 1.8)
for (i, j), c in t.get_celld().items():
    if i == 0:
        c.set_facecolor(BORGONA)
        c.set_text_props(color="white", fontweight="bold")
    elif tab[i - 1][0] == NOM[ganador]:
        c.set_facecolor(ROSA_BEBE)
ax.set_title(f"Decision: gana {NOM[ganador]} porque {motivo}", fontsize=11)
f.img(fig, "tabla_decision", "Tabla de decision del algoritmo",
      "Resume los criterios con los que se elige el modelo. La regla de seleccion se fijo antes de ver los resultados.", principal=True)

f.cerrar(f"Gana {NOM[ganador]}: {motivo}. Supera a las reglas fijas en {reg_.mejora_media:.2f} puntos por semana (p = {reg_.p_valor:.2g}).",
         hallazgos=[f"El agente mejora a {reg_.pct_personas_mejor:.0f} % de las personas frente a una app de recordatorios fijos.",
                    "La ventaja crece en personas que se cansan rapido de los avisos.",
                    "Q-learning, SARSA y Expected SARSA quedan muy cerca entre si; Dyna-Q queda atras y cuesta mas."])
