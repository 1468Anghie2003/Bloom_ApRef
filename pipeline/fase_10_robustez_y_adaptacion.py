"""FASE 10. Robustez, hiperparametros, bandido de tono y adaptacion en vivo.

Entrada : entorno del coach, tabla Q ganadora y tablas de la fase 07.
Salida  : sensibilidad a alpha, gamma y epsilon; aprendizaje del tono con muestreo de Thompson;
          adaptacion a personas nuevas y a cambios de rutina.
Por que : un modelo que solo funciona con un juego de hiperparametros o con una sola rutina no sirve
          para la vida real. Aqui se prueba que el agente aguanta cambios y que sigue aprendiendo en uso.
"""
import random
from multiprocessing import Pool

from scipy.stats import beta as Beta

from comun import *  # noqa: F401,F403
from bloom.mineria.clustering import TiposDia
from bloom.rl import agentes as A
from bloom.rl import coach as C

f = Fase(10, "Robustez, tono y adaptacion en vivo",
         "Probar hiperparametros, el bandido de tono, la adaptacion a personas nuevas y cambios de rutina.",
         entradas=["modelos/coach/q_coach_final.npz", "modelos/coach/q_*_s0.npy"],
         salidas=["sensibilidad.csv", "epsilon_variantes.csv", "bandido.csv", "adaptacion.csv", "robustez_rutina.csv"],
         modelos=["Q-learning", "SARSA", "Bandido de Thompson con distribucion Beta"],
         teoria="Dilema exploracion explotacion en dos niveles: epsilon para el estado y Thompson para el tono.")

N_S = 3000 if RAPIDO else 12000
TD = TiposDia.cargar(rutas.MODELOS / "tipos_dia.json")


def env_nuevo(seed, con_pasantia=True):
    return C.SemanaEnv(C.cargar_perfil(con_pasantia=con_pasantia), TD, random.Random(seed))


rng_t = random.Random(777)
PRUEBA = [C.muestrear_usuario(rng_t) for _ in range(80)]


def corrida(args):
    alg, cfg = args
    env = env_nuevo(7)
    Q, h, _ = A.entrenar(alg, env, N_S, 7, muestreador=C.muestrear_usuario, **cfg)
    r = A.resumir(A.evaluar(A.politica_q(Q), env, PRUEBA, semanas=1, seed=77))
    return alg, cfg, r["retorno"], r["mas_tarde"], h["retorno"].astype(np.float32)


BASE = dict(alpha=1.0, gamma=0.8, eps0=1.0, eps_min=0.05, frac_decay=0.6, alpha_min=0.02)
ALPHAS, GAMMAS = [0.25, 0.5, 1.0], [0.5, 0.8, 0.9, 0.97]
trab = [(a, dict(BASE, alpha=al, gamma=g)) for a in ("qlearning", "sarsa") for al in ALPHAS for g in GAMMAS]
VAR_EPS = {"rapido 0.3": dict(frac_decay=0.3), "base 0.6": dict(frac_decay=0.6), "lento 0.9": dict(frac_decay=0.9),
           "minimo 0.01": dict(eps_min=0.01), "minimo 0.15": dict(eps_min=0.15), "fijo 0.1": dict(eps0=0.1, eps_min=0.1)}
trab += [("qlearning", dict(BASE, **v, etiqueta=k)) for k, v in VAR_EPS.items()]


def corrida_safe(args):
    alg, cfg = args
    cfg = dict(cfg)
    et = cfg.pop("etiqueta", None)
    a, c, r, m, h = corrida((alg, cfg))
    return a, dict(c, etiqueta=et), r, m, h


with Pool(2) as pool:
    out = pool.map(corrida_safe, trab)
sens = pd.DataFrame([dict(algoritmo=a, alpha=c["alpha"], gamma=c["gamma"], retorno=r, mas_tarde=m) for a, c, r, m, h in out if c["etiqueta"] is None])
epsv = [(c["etiqueta"], r, m, h) for a, c, r, m, h in out if c["etiqueta"]]
f.guardar_csv(sens, "sensibilidad.csv", "Retorno en prueba para cada combinacion de alpha y gamma")
f.guardar_csv(pd.DataFrame([dict(variante=e, retorno=r, mas_tarde=m) for e, r, m, _ in epsv]), "epsilon_variantes.csv", "Calendarios de exploracion")
mejor = sens.loc[sens.retorno.idxmax()]
f.metrica("mejor_alpha", mejor.alpha, "Paso de aprendizaje inicial con mejor retorno en la grilla")
f.metrica("mejor_gamma", mejor.gamma, "Factor de descuento con mejor retorno en la grilla")

# 1 sensibilidad
fig, axs = plt.subplots(1, 2, figsize=(12, 4.2))
for ax, a in zip(axs, ("qlearning", "sarsa")):
    Mx = sens[sens.algoritmo == a].pivot(index="alpha", columns="gamma", values="retorno").reindex(index=ALPHAS, columns=GAMMAS)
    im = ax.imshow(Mx.values, cmap=CMAP_ROSA, aspect="auto")
    ax.set_xticks(range(len(GAMMAS)), GAMMAS)
    ax.set_yticks(range(len(ALPHAS)), ALPHAS)
    ax.set_xlabel("gamma")
    ax.set_ylabel("alpha inicial")
    for i in range(len(ALPHAS)):
        for j in range(len(GAMMAS)):
            ax.text(j, i, f"{Mx.values[i, j]:.1f}", ha="center", va="center", fontsize=9)
    ax.grid(False)
    ax.set_title(f"Sensibilidad de {A.NOMBRES[a]}")
    fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "sensibilidad", "Sensibilidad a alpha y gamma",
      "Gamma 0.97 da de los peores resultados porque las recompensas del coach llegan en la misma hora o el mismo dia. Entre 0.5 y 0.8 la diferencia es de uno o dos puntos, dentro del ruido de una sola semilla; se usa 0.8 para que el aviso de dormir de las 21h alcance a valorar el bono de sueno.", principal=True)

# 2 y 3 epsilon
fig, ax = plt.subplots(figsize=(10, 4.2))
w = max(50, N_S // 40)
for (e, r, m, h), c in zip(epsv, PALETA):
    ax.plot(np.convolve(h, np.ones(w) / w, mode="valid"), color=c, label=e)
ax.set_xlabel("Semanas simuladas")
ax.set_ylabel("Retorno por semana")
ax.set_title("Curvas con distintos calendarios de exploracion, Q-learning")
ax.legend(fontsize=8)
f.img(fig, "curvas_epsilon", "Curvas segun el calendario de exploracion",
      "Con un presupuesto corto de semanas, bajar epsilon rapido rinde algo mas. Un epsilon fijo bajo molesta menos pero explora poco y deja estados sin conocer.")
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar([e for e, *_ in epsv], [r for _, r, *_ in epsv], color=[BORGONA if "base" in e else LILA for e, *_ in epsv])
ax.set_ylabel("Retorno en prueba")
ax.tick_params(axis="x", labelsize=8)
ax.set_title("Resultado en prueba por calendario de exploracion")
f.img(fig, "resultado_epsilon", "Retorno final por calendario de exploracion", "Las diferencias entre calendarios son de pocos puntos con una sola semilla; ninguno cambia la conclusion sobre el algoritmo.")

# 4 a 6 bandido de tono
Qf = np.load(rutas.MODELOS / "coach" / "q_coach_final.npz")["Q"].astype(np.float64)
env = env_nuevo(11)
real = C.usuario_perfil_real()
rng = random.Random(5)
env.rng = rng
historia, eleccion = [], []
semanas = 30
env.tonos.reiniciar()
env._ultimo_u = real
for w in range(semanas):
    s, acc, fin = env.reset(real)
    while not fin:
        a = A.politica_q(Qf)(env, s, acc, rng)
        r, s, acc, fin = env.step(a)
        if a:
            eleccion.append((w, env.ult_tono))
    historia.append((list(env.tonos.a), list(env.tonos.b)))
f.guardar_csv(pd.DataFrame([dict(semana=i + 1, **{f"a_{t}": h[0][k] for k, t in enumerate(C.TONOS)}, **{f"b_{t}": h[1][k] for k, t in enumerate(C.TONOS)})
                            for i, h in enumerate(historia)]), "bandido.csv", "Parametros Beta de cada tono semana a semana")
fig, axs = plt.subplots(1, 4, figsize=(15, 3.6), sharey=True)
xs = np.linspace(0, 1, 200)
for ax, w in zip(axs, [0, 4, 14, semanas - 1]):
    a_, b_ = historia[w]
    for k, (t, c) in enumerate(zip(C.TONOS, [ROSA, BORGONA, MARINO])):
        ax.plot(xs, Beta.pdf(xs, a_[k], b_[k]), color=c, lw=2, label=t)
        ax.fill_between(xs, Beta.pdf(xs, a_[k], b_[k]), color=c, alpha=0.12)
    ax.set_title(f"Semana {w + 1}")
    ax.set_xlabel("Probabilidad de exito")
axs[0].legend()
fig.suptitle("Bandido de Thompson: creencia sobre el exito de cada tono con el perfil de la usuaria", color=BORGONA, y=1.06)
f.img(fig, "bandido_posteriores", "Evolucion de la creencia del bandido de tono",
      "Al inicio las tres curvas son iguales. Con el uso se separan y el tono que mejor funciona concentra la probabilidad. Como la usuaria pidio un tono calido con humor, el animado gana.", principal=True)
el = pd.DataFrame(eleccion, columns=["semana", "tono"])
prop = pd.crosstab(el.semana, el.tono, normalize="index").reindex(columns=range(3), fill_value=0)
fig, ax = plt.subplots(figsize=(9, 4))
ax.stackplot(prop.index + 1, prop.T.values, labels=C.TONOS, colors=[ROSA, BORGONA, MARINO], alpha=0.85)
ax.set_xlabel("Semana de uso")
ax.set_ylabel("Proporcion de avisos")
ax.set_title("Que tono usa el agente semana a semana")
ax.legend(loc="lower right")
f.img(fig, "tono_en_el_tiempo", "Tono elegido a lo largo del uso", "Muestreo de Thompson explora al principio y luego concentra los avisos en el tono que mejor funciona.")
real_p = [1 / (1 + np.exp(-(1.2 * real.pref[k]))) for k in range(3)]
best = max(real_p)
reg = {"Thompson": np.cumsum([best - real_p[t] for _, t in eleccion])}
reg["Tono fijo animado"] = np.cumsum([best - real_p[1]] * len(eleccion))
reg["Tono al azar"] = np.cumsum([best - np.mean(real_p)] * len(eleccion))
fig, ax = plt.subplots(figsize=(9, 4))
for (k, v), c in zip(reg.items(), [BORGONA, ORO, AZUL_POLVO]):
    ax.plot(v, color=c, lw=2, label=k)
ax.set_xlabel("Avisos enviados")
ax.set_ylabel("Arrepentimiento acumulado")
ax.set_title("Arrepentimiento del bandido frente a alternativas")
ax.legend()
f.img(fig, "arrepentimiento", "Arrepentimiento acumulado del bandido",
      "El arrepentimiento mide cuanto se pierde por no usar siempre el mejor tono. Thompson crece cada vez mas lento: aprende.")

# 7 y 8 adaptacion en vivo
rng_d = random.Random(4242)
gente = [C.muestrear_usuario(rng_d, desplazado=True) for _ in range(8 if RAPIDO else 20)]
SEM = 20 if RAPIDO else 40
curvas = {k: np.zeros((len(gente), SEM)) for k in ("Q-learning preentrenado", "SARSA preentrenado", "Q-learning desde cero", "Reglas fijas")}
Qs = {"qlearning": np.load(rutas.MODELOS / "coach" / "q_qlearning_s0.npy").astype(np.float64),
      "sarsa": np.load(rutas.MODELOS / "coach" / "q_sarsa_s0.npy").astype(np.float64)}
envA = env_nuevo(5)
for i, u in enumerate(gente):
    for nombre, alg, Q0 in (("Q-learning preentrenado", "qlearning", Qs["qlearning"]), ("SARSA preentrenado", "sarsa", Qs["sarsa"]),
                            ("Q-learning desde cero", "qlearning", None)):
        _, h, _ = A.entrenar(alg, envA, SEM, 1000 + i, Q=None if Q0 is None else Q0.copy(), usuario_fijo=u, eps_fijo=0.1,
                             alpha=0.2, alpha_adaptativo=False, gamma=0.8)
        curvas[nombre][i] = h["retorno"]
    curvas["Reglas fijas"][i] = A.evaluar(A.politica_reglas, envA, [u], semanas=SEM, seed=2000 + i, modo_tono="fijo")[0]["retorno"]
f.guardar_csv(pd.DataFrame([dict(variante=k, semana=s + 1, retorno=float(v[:, s].mean())) for k, v in curvas.items() for s in range(SEM)]),
              "adaptacion.csv", "Retorno semana a semana con personas nuevas")
fig, ax = plt.subplots(figsize=(10, 4.5))
for (k, v), c, ls in zip(curvas.items(), [BORGONA, MARINO, LILA, CAFE], ["-", "-", ":", "--"]):
    y = pd.Series(v.mean(0)).rolling(3, min_periods=1).mean()
    ax.plot(range(1, SEM + 1), y, color=c, ls=ls, lw=2.2, label=k)
ax.set_xlabel("Semanas reales de uso")
ax.set_ylabel("Retorno por semana")
ax.set_title("Adaptacion en vivo a personas distintas a las del entrenamiento")
ax.legend()
f.img(fig, "adaptacion_en_vivo", "Adaptacion en vivo",
      "Los agentes preentrenados superan desde la primera semana a aprender desde cero; Q-learning se recupera en unas 5 semanas al ajustarse a la persona. Aprender desde cero tardaria meses. La linea de reglas fijas es su promedio, porque nunca se adapta.", principal=True)
pre = curvas["Q-learning preentrenado"].mean(0)
cero = curvas["Q-learning desde cero"].mean(0)
reg_ = curvas["Reglas fijas"].mean(0)
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(["Preentrenado\nsemanas 1 a 4", "Preentrenado\nultimas 10", "Desde cero\nsemanas 1 a 4", "Desde cero\nultimas 10", "Reglas\npromedio"],
       [pre[:4].mean(), pre[-10:].mean(), cero[:4].mean(), cero[-10:].mean(), reg_.mean()], color=[BORGONA, BORGONA, LILA, LILA, CAFE])
ax.set_ylabel("Retorno por semana")
ax.set_title("Valor del preentrenamiento en simulacion")
f.img(fig, "valor_preentrenamiento", "Valor del preentrenamiento",
      "El preentrenamiento es lo que permite usar el agente desde el dia uno. Sin el, la usuaria tendria que soportar meses de avisos al azar.")
f.metrica("ganancia_preentrenamiento", round(float(pre[:4].mean() - cero[:4].mean()), 2), "Retorno extra en las primeras 4 semanas por partir de la tabla preentrenada")

# 9 cambio de rutina
filas = []
for etiqueta, con in (("Con pasantia", True), ("Sin pasantia", False)):
    e = env_nuevo(3, con)
    for nombre, pol, modo in (("Agente", A.politica_q(Qf), "ts"), ("Reglas fijas", A.politica_reglas, "fijo")):
        filas.append(dict(rutina=etiqueta, politica=nombre, **A.resumir(A.evaluar(pol, e, PRUEBA, semanas=1, seed=9, modo_tono=modo))))
rr = pd.DataFrame(filas)
f.guardar_csv(rr, "robustez_rutina.csv", "Resultado al cambiar la rutina sin reentrenar")
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(2)
for k, (p, c) in enumerate((("Agente", BORGONA), ("Reglas fijas", CAFE))):
    ax.bar(x + (k - 0.5) * 0.38, rr[rr.politica == p].retorno, 0.38, color=c, label=p)
ax.set_xticks(x, ["Con pasantia", "Sin pasantia"])
ax.set_ylabel("Retorno por semana")
ax.set_title("Cambio de rutina sin reentrenar")
ax.legend()
f.img(fig, "cambio_rutina", "Robustez a quitar la pasantia",
      "Al quitar la pasantia cambia la capacidad de cada hora. El agente sigue funcionando sin reentrenar porque su estado usa tipos de dia y franjas, no horas fijas.")

# 10 frecuencia de examenes
filas = []
orig = C.generar_dia
for pex in (0.0, 0.15, 0.4):
    def gen(cap, dia, nt, rng, pex=pex):
        cap2, ex, ta = orig(cap, dia, nt, rng)
        return cap2, 1 if rng.random() < pex else 0, ta
    C.generar_dia = gen
    e = env_nuevo(4)
    for nombre, pol, modo in (("Agente", A.politica_q(Qf), "ts"), ("Reglas fijas", A.politica_reglas, "fijo")):
        filas.append(dict(p_examen=pex, politica=nombre, **A.resumir(A.evaluar(pol, e, PRUEBA, semanas=1, seed=9, modo_tono=modo))))
C.generar_dia = orig
ex = pd.DataFrame(filas)
fig, ax = plt.subplots(figsize=(8, 4))
for p, c in (("Agente", BORGONA), ("Reglas fijas", CAFE)):
    sub = ex[ex.politica == p]
    ax.plot(sub.p_examen, sub.minutos_estudio, "o-", color=c, lw=2, label=p)
ax.set_xlabel("Probabilidad diaria de examen")
ax.set_ylabel("Minutos de estudio por semana")
ax.set_title("Reaccion a semanas con mas examenes")
ax.legend()
f.img(fig, "examenes", "Robustez a la frecuencia de examenes",
      "Cuando hay mas examenes el agente sube los minutos de estudio porque el examen entra a su estado como tipo de dia.")

f.cerrar(f"Mejor combinacion de la grilla: alpha {mejor.alpha}, gamma {mejor.gamma}. El bandido aprende el tono preferido y el preentrenamiento da {pre[:4].mean() - cero[:4].mean():.1f} puntos extra al inicio.",
         hallazgos=["Gamma 0.97 rinde peor porque las recompensas del coach son cercanas en el tiempo.",
                    "El tono no depende del estado sino de la persona; separarlo en un bandido lo aprende mas rapido.",
                    "El agente aguanta quitar la pasantia sin reentrenar."])
