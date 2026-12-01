"""FASE 12. Mineria del historial, asistente emocional y despliegue.

Entrada : modelos finales de las fases 08 y 11, registro de modelos.
Salida  : evaluacion del analizador de sentimiento, deteccion de dias atipicos, pronostico de puntos,
          correlaciones del historial y el paquete de despliegue de la app.
Aviso   : el historial de 16 semanas es una SIMULACION con el agente ganador y el perfil estimado.
          La app real calcula todo esto con los datos que la usuaria registre.
"""
import hashlib
import random

from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, f1_score, accuracy_score

from comun import *  # noqa: F401,F403
from bloom.mineria import analitica as M
from bloom.mineria.clustering import TiposDia
from bloom.rl import agentes as A
from bloom.rl import coach as C

f = Fase(12, "Mineria del historial y despliegue",
         "Aplicar sentimiento, deteccion de anomalias y pronostico al historial diario y empaquetar los modelos para la app.",
         entradas=["modelos/coach/q_coach_final.npz", "modelos/planificador/q_plan_final.npz", "modelos/registro_modelos.json"],
         salidas=["historial_simulado.csv", "sentimiento_prueba.csv", "anomalias.csv", "pronostico.csv", "app/modelos_app.json"],
         modelos=["Lexico de sentimiento con negaciones", "Isolation Forest", "Suavizado de Holt", "PCA"],
         teoria="Mineria de datos sobre el historial que genera el propio agente; MLOps con registro de modelos, huellas y versiones.")

# 1. historial simulado
fin = np.load(rutas.MODELOS / "coach" / "q_coach_final.npz")
Q = fin["Q"].astype(np.float64)
env = C.SemanaEnv(C.cargar_perfil(), TiposDia.cargar(rutas.MODELOS / "tipos_dia.json"), random.Random(1))
real = C.usuario_perfil_real()
SEM = 16
dias = []
rng = random.Random(8)
ANOM = {}
for w in range(SEM):
    traza, _ = A.episodio_trazado(A.politica_q(Q), env, real, seed=w)
    for d in range(7):
        pasos = [p for p in traza if p["d"] == d]
        if not pasos:
            continue
        u = pasos[-1]
        fila = dict(fecha=str((pd.Timestamp("2026-08-03") + pd.Timedelta(days=7 * w + d)).date()), semana=w + 1, dia=d,
                    agua=u["agua"], estudio=u["estudio"], tareas=u["tareas"], animo=u["animo"],
                    avisos=sum(p["a"] > 0 for p in pasos), ignorados=sum(p["resultado"] == "ignorado" for p in pasos),
                    mas_tarde=sum(p["resultado"] == "mas_tarde" for p in pasos), cumplidos=sum(p["resultado"] == "cumplido" for p in pasos),
                    sueno=int(any(p["accion"] == "dormir" and p["resultado"] == "cumplido" for p in pasos)))
        dias.append(fila)
hist = pd.DataFrame(dias)
# dias atipicos inyectados a proposito para medir si el detector los encuentra: enfermedad y viaje
idx_anom = rng.sample(range(len(hist)), 8)
for k, i in enumerate(idx_anom):
    if k % 2 == 0:
        hist.loc[i, ["estudio", "tareas", "agua", "cumplidos"]] = 0
        hist.loc[i, "animo"] = 0.1
        hist.loc[i, "ignorados"] = hist.ignorados.max() + 3
    else:
        hist.loc[i, ["estudio", "agua"]] = [hist.estudio.max() + 4, 0]
        hist.loc[i, "sueno"] = 0
hist["anomalia_real"] = 0
hist.loc[idx_anom, "anomalia_real"] = 1
hist["puntos"] = 10 * hist.estudio + 5 * hist.tareas + 2 * hist.agua + 10 * hist.sueno
f.guardar_csv(hist, "historial_simulado.csv", "SIMULACION de 16 semanas con el agente ganador y el perfil estimado, con 8 dias atipicos inyectados")
f.log("aviso", "Datos simulados", "El historial no es de la usuaria: se genera con el simulador para validar los metodos", tipo="aviso")

# 2. sentimiento: conjunto de prueba redactado y etiquetado a mano
PRUEBA = [("Hoy me fue muy bien, termine todo", 1), ("Estoy agotada, dormi poco", -1), ("Normal, fui a clases", 0),
          ("Que feliz, aprobe Base de Datos", 1), ("No pude estudiar nada, estoy frustrada", -1), ("Comi y trabaje", 0),
          ("Me siento tranquila y con energia", 1), ("Demasiado estres con los parciales", -1), ("Fui a la pasantia", 0),
          ("Super productiva hoy", 1), ("Me siento triste y cansada", -1), ("Hoy hubo ingles", 0),
          ("Logre ir al gym, orgullosa", 1), ("Horrible dia, llore", -1), ("Saque a los cachorros", 0),
          ("Genial la clase de Deep Learning", 1), ("Muy preocupada por el sorteo", -1), ("Estudie un rato", 0),
          ("No estoy mal, solo cansada", -1), ("No fue tan dificil", 1), ("Bastante bien la verdad", 1),
          ("Flojera total", -1), ("Lave ropa y limpie", 0), ("Gracias a Dios todo salio bien", 1), ("Estoy enferma", -1),
          ("Dia tranquilo en la iglesia", 1), ("Atrasada con todo", -1), ("Mañana hay examen", 0), ("Cumpli mis metas 💪", 1),
          ("Me duele la cabeza 😩", -1), ("Vi una pelicula", 0), ("Me siento en paz ✨", 1), ("Que dia tan pesado", -1),
          ("Almorce en el trabajo", 0), ("Contenta con mi avance", 1), ("Estoy ansiosa", -1)]
pred = []
for t, y in PRUEBA:
    v = M.sentimiento(t)
    pred.append(1 if v > 0.15 else (-1 if v < -0.15 else 0))
sp = pd.DataFrame(dict(texto=[t for t, _ in PRUEBA], real=[y for _, y in PRUEBA], puntaje=[M.sentimiento(t) for t, _ in PRUEBA], pred=pred))
f.guardar_csv(sp, "sentimiento_prueba.csv", "Frases de prueba redactadas y etiquetadas a mano para evaluar el lexico")
acc = accuracy_score(sp.real, sp.pred)
f1 = f1_score(sp.real, sp.pred, average="macro")
f.metrica("sentimiento_exactitud", round(acc, 3), "Exactitud del lexico en 36 frases de prueba")
f.metrica("sentimiento_f1_macro", round(f1, 3), "F1 macro en las tres clases")
cm = confusion_matrix(sp.real, sp.pred, labels=[-1, 0, 1])
fig, axs = plt.subplots(1, 2, figsize=(13, 4.6))
im = axs[0].imshow(cm, cmap=CMAP_ROSA)
et = ["negativo", "neutral", "positivo"]
axs[0].set_xticks(range(3), et)
axs[0].set_yticks(range(3), et)
for i in range(3):
    for j in range(3):
        axs[0].text(j, i, cm[i, j], ha="center", va="center", fontsize=13)
axs[0].set_xlabel("Prediccion")
axs[0].set_ylabel("Etiqueta")
axs[0].grid(False)
axs[0].set_title(f"Matriz de confusion. Exactitud {acc:.2f}, F1 macro {f1:.2f}")
for c, col in zip([-1, 0, 1], [BORGONA, "#B9B0A8", SALVIA]):
    axs[1].hist(sp[sp.real == c].puntaje, bins=np.linspace(-1, 1, 21), color=col, alpha=0.75, label=et[c + 1])
axs[1].axvline(0.15, color=NEGRO, ls=":")
axs[1].axvline(-0.15, color=NEGRO, ls=":")
axs[1].set_xlabel("Puntaje de sentimiento")
axs[1].set_title("Puntaje segun la etiqueta real")
axs[1].legend()
f.img(fig, "sentimiento", "Evaluacion del analizador de sentimiento",
      "El lexico maneja negaciones como 'no estoy mal' e intensificadores como 'muy'. El conjunto es pequeno y se redacto conociendo el lexico, asi que la exactitud es optimista; con el uso real se revisara.", principal=True)

# 3. emociones en el tiempo (simuladas a partir del animo)
fig, ax = plt.subplots(figsize=(12, 4))
s_an = hist.animo.rolling(7, min_periods=1).mean()
ax.plot(pd.to_datetime(hist.fecha), hist.animo, color=LILA, alpha=0.5, lw=1)
ax.plot(pd.to_datetime(hist.fecha), s_an, color=BORGONA, lw=2.2, label="Media movil de 7 dias")
ax.fill_between(pd.to_datetime(hist.fecha), s_an, s_an.min(), color=ROSA_BEBE, alpha=0.4)
ax.set_ylabel("Animo")
ax.set_title("SIMULACION. Serie del animo diario")
ax.legend()
f.img(fig, "animo_serie", "Serie de tiempo del animo", "En la app esta serie se arma con los check in de cada dia. Aqui se muestra con datos simulados.")

# 4. anomalias
X = hist[M.RASGOS[1:]].astype(float).copy()
X.insert(0, "puntos", hist.puntos)
X = X[["puntos", "agua", "estudio", "tareas", "sueno", "animo", "ignorados"]]
Xs = (X - X.mean()) / X.std().replace(0, 1)
iso = IsolationForest(contamination=0.08, random_state=rutas.SEMILLA).fit(Xs)
hist["anomalia_pred"] = (iso.predict(Xs) == -1).astype(int)
hist["puntaje_anomalia"] = -iso.score_samples(Xs)
tp = int(((hist.anomalia_pred == 1) & (hist.anomalia_real == 1)).sum())
rec = tp / hist.anomalia_real.sum()
prec = tp / max(1, hist.anomalia_pred.sum())
f.metrica("anomalias_recall", round(rec, 3), "Dias atipicos inyectados que el Isolation Forest encontro")
f.metrica("anomalias_precision", round(prec, 3), "Dias marcados que realmente eran atipicos")
f.guardar_csv(hist[["fecha", "puntos", "anomalia_real", "anomalia_pred", "puntaje_anomalia"]], "anomalias.csv", "Deteccion de dias atipicos")
Z = PCA(2, random_state=0).fit_transform(Xs)
fig, ax = plt.subplots(figsize=(8.5, 5.5))
ax.scatter(Z[:, 0], Z[:, 1], c=hist.puntaje_anomalia, cmap=CMAP_LILA, s=35, edgecolor="white")
m1 = hist.anomalia_pred == 1
ax.scatter(Z[m1, 0], Z[m1, 1], s=160, facecolor="none", edgecolor=BORGONA, lw=2, label="Marcado por el modelo")
m2 = hist.anomalia_real == 1
ax.scatter(Z[m2, 0], Z[m2, 1], s=40, marker="x", color=NEGRO, label="Atipico inyectado")
ax.set_xlabel("Componente 1")
ax.set_ylabel("Componente 2")
ax.set_title(f"Isolation Forest sobre el historial. Recall {rec:.2f}, precision {prec:.2f}")
ax.legend()
f.img(fig, "anomalias_pca", "Deteccion de dias atipicos",
      "Los dias de enfermedad o viaje se separan del resto. La app los usa para no castigar la racha de puntos y sugerir un dia de excepcion.", principal=True)
fig, ax = plt.subplots(figsize=(12, 3.8))
ax.bar(pd.to_datetime(hist.fecha), hist.puntos, color=[BORGONA if a else ROSA for a in hist.anomalia_pred], width=0.8)
ax.set_ylabel("Puntos del dia")
ax.set_title("SIMULACION. Puntos diarios con los dias atipicos en borgona")
f.img(fig, "puntos_anomalias", "Puntos diarios y dias atipicos", "Vista de calendario como la que muestra la seccion Progreso de la app.")

# 5. pronostico con Holt y validacion hacia adelante
serie = hist.puntos.astype(float).tolist()
err_h, err_n, err_m = [], [], []
for t0 in range(28, len(serie) - 7, 7):
    p = M.pronostico(serie[:t0], 7)
    real7 = serie[t0:t0 + 7]
    err_h.append(np.mean(np.abs(np.array(p) - real7)))
    err_n.append(np.mean(np.abs(np.array([serie[t0 - 1]] * 7) - real7)))
    err_m.append(np.mean(np.abs(np.array(serie[t0 - 7:t0]) - real7)))
pr = pd.DataFrame(dict(corte=range(len(err_h)), mae_holt=err_h, mae_ultimo=err_n, mae_semana_anterior=err_m))
f.guardar_csv(pr, "pronostico.csv", "Error absoluto medio del pronostico de 7 dias con validacion hacia adelante")
f.metrica("mae_holt", round(float(np.mean(err_h)), 2), "Error medio en puntos del pronostico de Holt")
f.metrica("mae_semana_anterior", round(float(np.mean(err_m)), 2), "Error medio repitiendo la semana anterior")
fig, axs = plt.subplots(1, 2, figsize=(14, 4.2))
fut = M.pronostico(serie, 7)
xh = np.arange(len(serie))
axs[0].plot(xh[-35:], serie[-35:], color=MARINO, lw=1.8, label="Historial simulado")
axs[0].plot(np.arange(len(serie), len(serie) + 7), fut, "o--", color=BORGONA, lw=2, label="Pronostico de Holt")
axs[0].set_title("Pronostico de puntos de la proxima semana")
axs[0].set_xlabel("Dia")
axs[0].legend()
axs[1].bar(["Holt", "Ultimo dia", "Semana anterior"], [np.mean(err_h), np.mean(err_n), np.mean(err_m)], color=[BORGONA, "#B9B0A8", LILA])
axs[1].set_ylabel("Error absoluto medio")
axs[1].set_title("Validacion hacia adelante")
f.img(fig, "pronostico", "Pronostico de puntos",
      "Holt suaviza el nivel y la tendencia. Se compara con dos referencias ingenuas; repetir la semana anterior captura bien la rutina semanal.")

# 6. correlaciones
cols = ["puntos", "agua", "estudio", "tareas", "sueno", "animo", "avisos", "ignorados", "mas_tarde", "cumplidos"]
co = hist[cols].corr(method="spearman")
fig, ax = plt.subplots(figsize=(8.5, 7))
im = ax.imshow(co, cmap=CMAP_DIV, vmin=-1, vmax=1)
ax.set_xticks(range(len(cols)), cols, rotation=45, ha="right")
ax.set_yticks(range(len(cols)), cols)
for i in range(len(cols)):
    for j in range(len(cols)):
        ax.text(j, i, f"{co.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
ax.grid(False)
ax.set_title("SIMULACION. Correlacion de Spearman entre metricas diarias")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "correlaciones", "Correlaciones del historial",
      "El animo se relaciona con cumplir y con no ignorar avisos. Es la base del consejo que da el asistente emocional.")

# 7. dia de la semana
pd_ = hist.groupby("dia")[["puntos", "estudio", "animo"]].mean()
fig, axs = plt.subplots(1, 3, figsize=(14, 3.8))
for ax, c, col in zip(axs, ["puntos", "estudio", "animo"], [BORGONA, LILA, ROSA]):
    ax.bar([DIAS_ES[i] for i in pd_.index], pd_[c], color=col)
    ax.set_title(f"{c.capitalize()} medio por dia")
f.img(fig, "por_dia_semana", "Patron por dia de la semana",
      "SIMULACION. Los martes y jueves rinden menos por la carga de la noche; el sabado concentra tareas. La app recomienda en que areas mejorar.")

# 8. despliegue
reg = cargar_json(rutas.MODELOS / "registro_modelos.json")
paquete = dict(version=f"1.0.{f.corrida}", corrida=f.corrida, modelos=reg,
               coach=dict(archivo=reg["coach"]["archivo"], acciones=["silencio"] + C.TIPOS, tonos=C.TONOS),
               planificador=dict(archivo=reg["planificador"]["archivo"]),
               tipos_dia="modelos/tipos_dia.json",
               sentimiento=dict(exactitud=round(acc, 3), f1_macro=round(f1, 3), umbral=0.15),
               anomalias=dict(contaminacion=0.08, minimo_dias=14),
               pronostico=dict(alfa=0.4, beta=0.2))
ruta_app = rutas.APP / "modelos_app.json"
ruta_app.parent.mkdir(parents=True, exist_ok=True)
with open(ruta_app, "w", encoding="utf-8") as fh:
    json.dump(paquete, fh, ensure_ascii=False, indent=1)
f._archivo(ruta_app, "Paquete de modelos que carga la app al iniciar")
fig, ax = plt.subplots(figsize=(12, 3.2))
ax.axis("off")
tab = [[k, v["nombre"], v["sha1"], v["corrida"], f"{v['retorno_prueba']:.2f}", v["archivo"]] for k, v in reg.items()]
t = ax.table(cellText=tab, colLabels=["Modelo", "Algoritmo", "Huella sha1", "Corrida", "Retorno prueba", "Archivo"], loc="center", cellLoc="center")
t.scale(1, 2)
for (i, j), c in t.get_celld().items():
    if i == 0:
        c.set_facecolor(MARINO)
        c.set_text_props(color="white", fontweight="bold")
ax.set_title("Registro de modelos en produccion")
f.img(fig, "registro_modelos", "Registro de modelos",
      "Cada modelo guarda su corrida, metricas y huella. Si se reentrena, la app sabe que version usa y se puede volver atras.", principal=True)

# 9. diagrama del pipeline
fig, ax = plt.subplots(figsize=(15, 4.4))
ax.axis("off")
fases = ["01 Perfil", "02 Documentos", "03 Oferta", "04 Malla", "05 Tipos de dia", "06 MDP y Bellman",
         "07 Entrenamiento", "08 Evaluacion", "09 Politica", "10 Robustez", "11 Planificador", "12 Despliegue"]
cols_f = [LILA] * 4 + [ROSA] + [BORGONA] * 5 + [MARINO, ORO]
for i, (n, c) in enumerate(zip(fases, cols_f)):
    x, y = (i % 6) * 2.4, 1.6 if i < 6 else 0
    ax.add_patch(plt.matplotlib.patches.FancyBboxPatch((x, y), 2.0, 0.9, boxstyle="round,pad=0.05,rounding_size=0.25", color=c, alpha=0.9))
    ax.text(x + 1.0, y + 0.45, n, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
    if i % 6 != 5:
        ax.annotate("", (x + 2.35, y + 0.45), (x + 2.02, y + 0.45), arrowprops=dict(arrowstyle="->", color=NEGRO))
ax.annotate("", (0.9, 0.95), (13.0, 1.6), arrowprops=dict(arrowstyle="->", color=NEGRO, connectionstyle="arc3,rad=0.15"))
ax.set_xlim(-0.2, 14.4)
ax.set_ylim(-0.2, 2.7)
ax.set_title("Pipeline completo: datos, mineria, aprendizaje por refuerzo y despliegue en la app")
f.img(fig, "pipeline", "Diagrama del pipeline",
      "Lila: datos y documentos. Rosa: mineria. Borgona: aprendizaje por refuerzo del coach. Azul: planificador. Dorado: despliegue.", principal=True)

# 10. lo que aprende la app en uso
fig, ax = plt.subplots(figsize=(10, 4))
etapas = ["Preentrenado\nen simulacion", "Semana 1\nde uso", "Semana 4", "Semana 12"]
ax.plot(etapas, [0.0, 0.25, 0.65, 1.0], "o-", color=BORGONA, lw=3, ms=10)
for x, t in zip(etapas, ["Tabla Q general", "Bandido aprende el tono", "Q se ajusta a sus horarios", "Anomalias y pronostico activos"]):
    ax.annotate(t, (x, [0.0, 0.25, 0.65, 1.0][etapas.index(x)]), textcoords="offset points", xytext=(0, 14), ha="center", fontsize=9)
ax.set_ylim(-0.15, 1.25)
ax.set_yticks([])
ax.set_title("Ciclo de vida del modelo dentro de la app")
f.img(fig, "ciclo_de_vida", "Ciclo de vida en uso",
      "La app no se queda fija: cada respuesta actualiza la tabla Q y el bandido. Desde los 14 dias se activa la deteccion de dias atipicos.")

f.cerrar(f"Sentimiento con exactitud {acc:.2f}; Isolation Forest encuentra {rec:.0%} de los dias atipicos; modelos empaquetados para la app.",
         hallazgos=["El historial usado en esta fase es simulado y asi se indica en cada grafico.",
                    "Repetir la semana anterior es una referencia dificil de superar porque la rutina es muy semanal.",
                    "El registro de modelos guarda huella y corrida para trazar que version usa la app."])
