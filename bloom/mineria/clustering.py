"""Tipos de dia con aprendizaje no supervisado.

Se simulan miles de dias a partir de la rutina real con incertidumbre
de calendario, se agrupan con K-means eligiendo k por silueta y se
contrasta con HDBSCAN. El tipo de dia resultante entra al estado del
agente de RL y reduce el espacio de estados.
"""
import json
import random
from pathlib import Path

import numpy as np

from ..rl.coach import DIAS, capacidades, cargar_perfil, generar_dia, rasgos_dia
from .. import rutas

RASGOS = ["horas_libres", "micro_ventanas", "horas_ocupadas", "examen", "tareas", "fin_de_semana"]


class TiposDia:
    def __init__(self, centros, media, desv, nombres):
        self.c = [list(map(float, c)) for c in centros]
        self.media = list(map(float, media))
        self.desv = list(map(float, desv))
        self.nombres = nombres
        self.k = len(self.c)

    def tipo(self, x):
        z = [(x[i] - self.media[i]) / self.desv[i] for i in range(len(x))]
        mejor, dmin = 0, 1e18
        for j, c in enumerate(self.c):
            dist = 0.0
            for i in range(len(z)):
                dist += (z[i] - c[i]) ** 2
            if dist < dmin:
                mejor, dmin = j, dist
        return mejor

    def guardar(self, ruta):
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(dict(centros=self.c, media=self.media, desv=self.desv, nombres=self.nombres,
                           rasgos=RASGOS), f, ensure_ascii=False, indent=2)

    @staticmethod
    def cargar(ruta):
        with open(ruta, encoding="utf-8") as f:
            j = json.load(f)
        return TiposDia(j["centros"], j["media"], j["desv"], j["nombres"])


def simular_dias(perfil, n=4000, seed=0):
    rng = random.Random(seed)
    caps = capacidades(perfil)
    tb = [len(perfil["tareas_por_dia"][d]) for d in DIAS]
    X, dias = [], []
    for _ in range(n):
        d = rng.randrange(7)
        cap, ex, ta = generar_dia(caps[d], d, tb[d], rng)
        X.append(rasgos_dia(cap, ex, ta, d))
        dias.append(d)
    return np.array(X, float), np.array(dias)


def nombrar(centros_orig):
    nombres = []
    for c in centros_orig:
        libres, micro, ocup, ex, ta, finde = c
        if finde > 0.5:
            n = "Sabado de tareas" if ta > 5 else "Domingo"
        elif libres >= 2:
            n = "Dia laboral con hueco"
        else:
            n = "Dia laboral cargado"
        if ex > 0.5:
            n += " con examen"
        base, i = n, 2
        while n in nombres:
            n = f"{base} {i}"
            i += 1
        nombres.append(n)
    return nombres


def ajustar(perfil=None, salida=None, graficar=True):
    from sklearn.cluster import KMeans, HDBSCAN
    from sklearn.metrics import silhouette_score

    perfil = perfil or cargar_perfil()
    salida = Path(salida or BASE / "resultados")
    salida.mkdir(exist_ok=True, parents=True)
    X, dias = simular_dias(perfil)
    media, desv = X.mean(0), X.std(0) + 1e-9
    Z = (X - media) / desv

    sil = {}
    modelos = {}
    for k in range(3, 7):
        km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(Z)
        sil[k] = float(silhouette_score(Z, km.labels_, sample_size=2000, random_state=0))
        modelos[k] = km
    # Se limita k a 5 para no inflar el espacio de estados de la tabla Q
    k = max((kk for kk in sil if kk <= 5), key=lambda kk: sil[kk])
    km = modelos[k]
    centros_orig = km.cluster_centers_ * desv + media
    nombres = nombrar(centros_orig)
    td = TiposDia(km.cluster_centers_, media, desv, nombres)
    (BASE / "modelos").mkdir(exist_ok=True)
    td.guardar(BASE / "modelos" / "tipos_dia.json")

    hd = HDBSCAN(min_cluster_size=80).fit(Z)
    n_hd = len(set(hd.labels_)) - (1 if -1 in hd.labels_ else 0)
    ruido = float((hd.labels_ == -1).mean())

    reporte = dict(k_elegido=k, silueta=sil, nombres=nombres,
                   centros={nombres[i]: dict(zip(RASGOS, map(lambda v: round(float(v), 2), centros_orig[i])))
                            for i in range(k)},
                   tamanos={nombres[i]: int((km.labels_ == i).sum()) for i in range(k)},
                   hdbscan=dict(clusters=n_hd, proporcion_ruido=round(ruido, 3)),
                   dia_semana_por_tipo={nombres[i]: {DIAS[d]: int(((km.labels_ == i) & (dias == d)).sum())
                                                      for d in range(7)} for i in range(k)})
    with open(salida / "clustering_reporte.json", "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)

    if graficar:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from sklearn.decomposition import PCA
        from estilo import aplicar, PALETA
        aplicar()
        P = PCA(2, random_state=0).fit_transform(Z)
        rng = np.random.default_rng(0)
        P = P + rng.normal(0, 0.06, P.shape)
        fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
        for i in range(k):
            m = km.labels_ == i
            ax[0].scatter(P[m, 0], P[m, 1], s=8, alpha=0.5, color=PALETA[i % len(PALETA)], label=nombres[i])
        ax[0].set_title("Tipos de dia descubiertos con K-means")
        ax[0].set_xlabel("Componente principal 1")
        ax[0].set_ylabel("Componente principal 2")
        ax[0].legend(fontsize=8)
        ks = list(sil)
        ax[1].plot(ks, [sil[x] for x in ks], marker="o", color=PALETA[0])
        ax[1].axvline(k, ls="--", color=PALETA[3])
        ax[1].set_title("Silueta por numero de grupos")
        ax[1].set_xlabel("k")
        ax[1].set_ylabel("Coeficiente de silueta")
        fig.tight_layout()
        fig.savefig(salida / "01_tipos_de_dia.png", dpi=160)
        plt.close(fig)
    return td, reporte


if __name__ == "__main__":
    td, rep = ajustar()
    print(json.dumps(rep, ensure_ascii=False, indent=2))
