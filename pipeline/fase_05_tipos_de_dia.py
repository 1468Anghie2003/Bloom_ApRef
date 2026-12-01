"""FASE 05. Tipos de dia con aprendizaje no supervisado.

Entrada : rutina de la fase 01 con incertidumbre de calendario (examenes sorpresa, clases libres, imprevistos).
Salida  : modelo de tipos de dia (centroides de K-means) que entra al estado del agente de RL.
Por que : sin agrupar, el agente tendria que aprender por separado cada combinacion de horas libres.
          K-means resume miles de dias en pocos tipos y reduce el tamano de la tabla Q.
Modelos : K-means con eleccion de k por silueta e inercia; HDBSCAN y OPTICS para contrastar.
"""
from sklearn.cluster import HDBSCAN, OPTICS, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_samples, silhouette_score

from comun import *  # noqa: F401,F403
from bloom.mineria.clustering import RASGOS, TiposDia, nombrar, simular_dias
from bloom.rl.coach import cargar_perfil

f = Fase(5, "Tipos de dia con aprendizaje no supervisado",
         "Agrupar dias simulados en pocos tipos para que el agente de RL generalice entre dias parecidos.",
         entradas=["Rutina de la fase 01", "Incertidumbre de calendario simulada"],
         salidas=["dias_simulados.csv", "metricas_k.csv", "modelos/tipos_dia.json"],
         modelos=["K-means", "HDBSCAN", "OPTICS", "PCA para visualizar"],
         teoria="Aprendizaje no supervisado: encontrar estructura sin etiquetas. Los grupos pasan a ser parte del estado del MDP.")

perfil = cargar_perfil()
X, dias = simular_dias(perfil, n=4000, seed=rutas.SEMILLA)
media, desv = X.mean(0), X.std(0) + 1e-9
Z = (X - media) / desv
f.guardar_csv(pd.DataFrame(X, columns=RASGOS).assign(dia=dias), "dias_simulados.csv", "4000 dias simulados con sus rasgos")
f.log("simulacion", "Dias simulados", "Examen sorpresa 15 %, clase libre 12 %, imprevisto 10 %", metrica="dias", valor=len(X))

filas, modelos_k = [], {}
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=10, random_state=rutas.SEMILLA).fit(Z)
    modelos_k[k] = km
    filas.append(dict(k=k, inercia=km.inertia_, silueta=silhouette_score(Z, km.labels_, sample_size=2000, random_state=rutas.SEMILLA),
                      davies_bouldin=davies_bouldin_score(Z, km.labels_), calinski=calinski_harabasz_score(Z, km.labels_)))
mk = pd.DataFrame(filas)
f.guardar_csv(mk, "metricas_k.csv", "Metricas de calidad de K-means para k de 2 a 8")
cand = mk[(mk.k >= 3) & (mk.k <= 6)]
k = int(cand.loc[cand.silueta.idxmax(), "k"])
km = modelos_k[k]
f.metrica("k_elegido", k, "Numero de tipos de dia elegido por silueta entre 3 y 6, tope para no inflar la tabla Q")
f.metrica("silueta", round(float(mk[mk.k == k].silueta.iloc[0]), 3), "Silueta del modelo elegido; mas cerca de 1 es mejor")
centros = km.cluster_centers_ * desv + media
nombres = nombrar(centros)
td = TiposDia(km.cluster_centers_, media, desv, nombres)
td.guardar(rutas.MODELOS / "tipos_dia.json")
f._archivo(rutas.MODELOS / "tipos_dia.json", "Modelo de tipos de dia que usa el agente")

hd = HDBSCAN(min_cluster_size=80).fit(Z)
op = OPTICS(min_samples=40, xi=0.05).fit(Z[:1500])
n_hd = len(set(hd.labels_)) - (1 if -1 in hd.labels_ else 0)
f.metrica("hdbscan_grupos", n_hd, "Grupos que encuentra HDBSCAN; detecta subtipos finos que no convienen al estado")
f.metrica("hdbscan_ruido_pct", round(100 * (hd.labels_ == -1).mean(), 1), "Porcentaje de dias que HDBSCAN deja como ruido", "%")
P = PCA(2, random_state=rutas.SEMILLA).fit(Z)
Pz = P.transform(Z) + np.random.default_rng(rutas.SEMILLA).normal(0, 0.07, (len(Z), 2))

# 1 codo
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(mk.k, mk.inercia, "o-", color=BORGONA, lw=2)
ax.axvline(k, ls="--", color=LILA)
ax.set_xlabel("k")
ax.set_ylabel("Inercia")
ax.set_title("Metodo del codo para K-means")
f.img(fig, "codo", "Metodo del codo", "La inercia baja rapido hasta pocos grupos y luego se aplana. La linea marca el k elegido.")

# 2 silueta, DB y CH
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
for ax, c, t, col in zip(axs, ["silueta", "davies_bouldin", "calinski"], ["Silueta, mayor es mejor", "Davies Bouldin, menor es mejor", "Calinski Harabasz, mayor es mejor"], [BORGONA, MARINO, LILA]):
    ax.plot(mk.k, mk[c], "o-", color=col, lw=2)
    ax.axvline(k, ls="--", color=ROSA)
    ax.set_title(t, fontsize=10.5)
    ax.set_xlabel("k")
f.img(fig, "metricas_k", "Tres metricas de calidad por k",
      "Las tres metricas coinciden en una zona de k pequenos. Se elige por silueta y con tope de 6 para que el estado del agente siga siendo manejable.", principal=True)

# 3 PCA
fig, ax = plt.subplots(figsize=(8.5, 6))
for i in range(k):
    m = km.labels_ == i
    ax.scatter(Pz[m, 0], Pz[m, 1], s=7, alpha=0.5, color=PALETA[i], label=f"{nombres[i]} ({m.sum()})")
cz = P.transform(km.cluster_centers_)
ax.scatter(cz[:, 0], cz[:, 1], marker="*", s=380, color=NEGRO, edgecolor="white")
ax.set_xlabel(f"Componente 1, {P.explained_variance_ratio_[0] * 100:.0f} % var.")
ax.set_ylabel(f"Componente 2, {P.explained_variance_ratio_[1] * 100:.0f} % var.")
ax.set_title("Tipos de dia en el plano de componentes principales")
ax.legend(fontsize=8)
f.img(fig, "pca_tipos", "Tipos de dia proyectados con PCA",
      "Cada punto es un dia simulado. Las estrellas son los centroides. Los grupos se separan sobre todo por la carga de la jornada y por si hay examen.", principal=True)

# 4 centroides
fig, ax = plt.subplots(figsize=(9, 3.8))
im = ax.imshow(km.cluster_centers_, cmap=CMAP_DIV, aspect="auto", vmin=-2, vmax=2)
ax.set_yticks(range(k), nombres)
ax.set_xticks(range(len(RASGOS)), [r.replace("_", " ") for r in RASGOS], rotation=20)
for i in range(k):
    for j in range(len(RASGOS)):
        ax.text(j, i, f"{centros[i, j]:.1f}", ha="center", va="center", fontsize=8)
ax.grid(False)
ax.set_title("Centroides: valor real en cada celda, color estandarizado")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "centroides", "Perfil de cada tipo de dia",
      "Permite nombrar cada grupo: los dias laborales cargados tienen casi cero horas libres; el sabado concentra tareas y horas libres.")

# 5 tamanos
fig, ax = plt.subplots(figsize=(7.5, 4))
tam = np.bincount(km.labels_)
ax.bar(range(k), tam, color=PALETA[:k])
ax.set_xticks(range(k), nombres, rotation=15, fontsize=8)
ax.set_title("Cantidad de dias por tipo")
f.img(fig, "tamanos", "Tamano de cada grupo", "Los grupos son desbalanceados porque la semana tiene 4 dias laborales parecidos y un solo sabado.")

# 6 composicion por dia de la semana
comp = pd.crosstab(dias, km.labels_, normalize="index")
fig, ax = plt.subplots(figsize=(9, 4))
abajo = np.zeros(7)
for i in range(k):
    v = comp[i].reindex(range(7), fill_value=0).values if i in comp else np.zeros(7)
    ax.bar(DIAS_ES, v, bottom=abajo, color=PALETA[i], label=nombres[i])
    abajo += v
ax.set_ylabel("Proporcion")
ax.set_title("Que tipos de dia aparecen cada dia de la semana")
ax.legend(fontsize=7, ncol=2)
f.img(fig, "composicion_semana", "Composicion por dia de la semana",
      "Un mismo lunes puede caer en distinto tipo si hay examen o clase libre. Por eso el tipo de dia aporta informacion que el nombre del dia no tiene.")

# 7 silueta por muestra
sv = silhouette_samples(Z[:1500], km.labels_[:1500])
fig, ax = plt.subplots(figsize=(8, 5))
y = 0
for i in range(k):
    v = np.sort(sv[km.labels_[:1500] == i])
    ax.fill_betweenx(np.arange(y, y + len(v)), 0, v, color=PALETA[i], alpha=0.8)
    ax.text(-0.05, y + len(v) / 2, nombres[i][:18], ha="right", fontsize=7)
    y += len(v) + 20
ax.axvline(sv.mean(), color=NEGRO, ls="--")
ax.set_yticks([])
ax.set_xlabel("Silueta")
ax.set_title("Silueta por muestra")
f.img(fig, "silueta_muestras", "Grafico de silueta",
      "Casi todas las muestras tienen silueta positiva: estan mas cerca de su grupo que del vecino.")

# 8 HDBSCAN
fig, ax = plt.subplots(figsize=(8.5, 6))
ax.scatter(Pz[hd.labels_ == -1, 0], Pz[hd.labels_ == -1, 1], s=6, color="#CFC6BF", label="ruido")
for i, lab in enumerate(sorted(set(hd.labels_) - {-1})):
    m = hd.labels_ == lab
    ax.scatter(Pz[m, 0], Pz[m, 1], s=6, color=PALETA[i % len(PALETA)], alpha=0.6)
ax.set_title(f"HDBSCAN: {n_hd} grupos por densidad")
ax.legend()
f.img(fig, "hdbscan", "Contraste con HDBSCAN",
      "HDBSCAN encuentra subgrupos mas finos. Seria util para describir, pero multiplicaria los estados del agente; por eso se queda K-means.")

# 9 OPTICS
fig, ax = plt.subplots(figsize=(10, 3.8))
reach = op.reachability_[op.ordering_]
reach[np.isinf(reach)] = np.nan
ax.plot(reach, color=MARINO, lw=1)
ax.fill_between(range(len(reach)), np.nan_to_num(reach), color=LILA_BEBE)
ax.set_title("Diagrama de alcanzabilidad de OPTICS")
ax.set_ylabel("Distancia de alcanzabilidad")
f.img(fig, "optics", "Diagrama de alcanzabilidad de OPTICS",
      "Los valles son grupos densos. La forma escalonada confirma que hay pocos grupos grandes y varios subtipos pequenos.")

# 10 reduccion del espacio de estados
sin, con = 2 ** 6 * 7 * 3 ** 6 * 3 * 2, k * 7 * 3 ** 6 * 3 * 2
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(["Sin agrupar", "Con tipos de dia"], [sin, con], color=[BEIGE, BORGONA])
ax.set_yscale("log")
for i, v in enumerate([sin, con]):
    ax.text(i, v * 1.15, f"{v:,}".replace(",", "."), ha="center")
ax.set_ylabel("Estados posibles, escala log")
ax.set_title("Tamano del espacio de estados del agente")
f.img(fig, "reduccion_estados", "Reduccion del espacio de estados",
      "Usar el tipo de dia en vez de describir hora por hora la disponibilidad reduce el espacio de estados en mas de un orden de magnitud.")
f.metrica("estados_con_tipos", con, "Estados posibles del agente coach usando tipos de dia")

f.cerrar(f"Se eligieron {k} tipos de dia: {', '.join(nombres)}.",
         hallazgos=["Los lunes a jueves comparten casi el mismo tipo, lo que permite aprender de cuatro dias a la vez.",
                    "HDBSCAN y OPTICS confirman estructura, pero con mas subgrupos de los convenientes para la tabla Q."])
