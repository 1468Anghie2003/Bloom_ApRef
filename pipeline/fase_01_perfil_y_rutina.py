"""FASE 01. Perfil, rutina y capacidad semanal.

Entrada : config/perfil_base.json (rutina, metas y tareas flexibles).
Salida  : bloques fijos en tabla, capacidad horaria por dia y balance de tiempo.
Por que : el agente necesita saber en que horas puede actuar. Esta fase convierte la
          rutina descrita por la usuaria en una matriz de capacidad (0 ocupada, 1 micro
          ventana, 2 libre) que define el entorno de aprendizaje por refuerzo.
"""
from comun import *  # noqa: F401,F403
from bloom.rl.coach import DIAS, capacidades, cargar_perfil

f = Fase(1, "Perfil, rutina y capacidad semanal",
         "Traducir la rutina real en datos que el agente pueda usar: bloques fijos, horas libres y metas.",
         entradas=["config/perfil_base.json"],
         salidas=["bloques_fijos.csv", "capacidad_horaria.csv", "balance_semanal.csv"],
         modelos=["Ninguno, es preparacion del entorno"],
         teoria="El entorno es todo lo que rodea al agente. Aqui se define su forma: dias, horas, bloques fijos y metas.")

perfiles = {"con_pasantia": cargar_perfil(con_pasantia=True), "sin_pasantia": cargar_perfil(con_pasantia=False)}
p = perfiles["con_pasantia"]
f.log("carga", "Perfil cargado", f"Despertar {p['despertar']}, dormir {p['dormir']}, agua {p['agua_meta_vasos']} vasos, estudio {p['estudio_meta_min']} min diarios")

filas = []
for clave, per in perfiles.items():
    for i, d in enumerate(DIAS):
        for b in per["semana"][d]:
            filas.append(dict(escenario=clave, dia=i, dia_nombre=d, ini=b["ini"], fin=b["fin"], titulo=b["act"],
                              tipo=b["tipo"], categoria=b["categoria"], negociable=b.get("negociable", True),
                              horas=(minutos(b["fin"]) - minutos(b["ini"])) / 60))
bloques = pd.DataFrame(filas)
f.guardar_csv(bloques, "bloques_fijos.csv", "Bloques fijos de la semana con y sin pasantia")
f.metrica("bloques_fijos", int((bloques.escenario == "con_pasantia").sum()), "Cantidad de bloques fijos en una semana con pasantia")

caps = {k: np.array(capacidades(v)) for k, v in perfiles.items()}
cap_df = pd.DataFrame([dict(escenario=k, dia=DIAS[d], hora=5 + h, capacidad=int(c[d, h]))
                       for k, c in caps.items() for d in range(7) for h in range(c.shape[1])])
f.guardar_csv(cap_df, "capacidad_horaria.csv", "Capacidad por hora: 0 ocupada, 1 micro ventana, 2 libre")

con = bloques[(bloques.escenario == "con_pasantia") & (bloques.tipo != "paralelo")]
horas_cat = con.groupby("categoria").horas.sum().sort_values()
sueno = sum(((24 - 22.5) + (5.5 if i < 5 else 6.0)) for i in range(7))
libres = {k: [(c[d] == 2).sum() for d in range(7)] for k, c in caps.items()}
micro = {k: [(c[d] == 1).sum() for d in range(7)] for k, c in caps.items()}
bal = pd.DataFrame(dict(dia=DIAS, libres_con=libres["con_pasantia"], micro_con=micro["con_pasantia"],
                        libres_sin=libres["sin_pasantia"], micro_sin=micro["sin_pasantia"],
                        carga_horas=[con[con.dia == d].horas.sum() for d in range(7)]))
f.guardar_csv(bal, "balance_semanal.csv", "Horas libres, micro ventanas y carga por dia")

# 1 semana tipo
fig, ax = plt.subplots(figsize=(13, 5.2))
gantt_semana(ax, [dict(dia=r.dia, ini=r.ini, fin=r.fin, titulo=r.titulo, categoria=r.categoria, tipo=r.tipo)
                  for r in bloques[bloques.escenario == "con_pasantia"].itertuples()], "Semana tipo con pasantia: bloques fijos")
for d in range(7):
    ax.axvspan(22.5, 23, color=LILA_BEBE, alpha=0.5)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in CAT_COLOR.values()][:9]
ax.legend(handles, list(CAT_COLOR)[:9], ncol=9, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, -0.2))
f.img(fig, "semana_tipo", "Semana tipo con pasantia",
      "Cada barra es un bloque fijo de la rutina. La franja lila al final es la hora de dormir. Las barras delgadas son el ingles virtual, que se escucha en paralelo al trabajo y al camino. De lunes a jueves casi no quedan horas libres completas.", principal=True)

# 2 horas por categoria
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(horas_cat.index, horas_cat.values, color=[CAT_COLOR.get(c, LILA) for c in horas_cat.index])
for i, v in enumerate(horas_cat.values):
    ax.text(v + 0.3, i, f"{v:.1f} h", va="center", fontsize=8)
ax.set_title("Horas semanales por categoria de actividad fija")
ax.set_xlabel("Horas por semana")
f.img(fig, "horas_por_categoria", "Horas semanales por categoria",
      f"La universidad, la pasantia y el trabajo suman {horas_cat.get('universidad', 0) + horas_cat.get('pasantia', 0) + horas_cat.get('trabajo', 0):.0f} horas fijas a la semana. Es la carga que el agente no puede mover.")

# 3 capacidad heatmap
fig, axs = plt.subplots(1, 2, figsize=(13, 4))
for ax, (k, c) in zip(axs, caps.items()):
    im = ax.imshow(c, cmap=CMAP_ROSA, aspect="auto", vmin=0, vmax=2)
    ax.set_yticks(range(7), DIAS_ES)
    ax.set_xticks(range(c.shape[1]), [f"{5 + h}" for h in range(c.shape[1])], fontsize=8)
    ax.set_title("Capacidad horaria " + k.replace("_", " "))
    ax.grid(False)
    for d in range(7):
        for h in range(c.shape[1]):
            ax.text(h, d, int(c[d, h]), ha="center", va="center", fontsize=7, color="white" if c[d, h] == 2 else NEGRO)
fig.colorbar(im, ax=axs, shrink=0.8, ticks=[0, 1, 2], label="0 ocupada, 1 micro, 2 libre")
f.img(fig, "capacidad_horaria", "Matriz de capacidad horaria",
      "Es la forma en que el agente ve el dia. Solo puede decidir en horas con capacidad 1 o 2. Sin pasantia se abre el mediodia de lunes a jueves.", principal=True)

# 4 horas libres por dia
fig, ax = plt.subplots(figsize=(9, 4.3))
x = np.arange(7)
ax.bar(x - 0.2, bal.libres_con, 0.4, label="Libres con pasantia", color=BORGONA)
ax.bar(x - 0.2, bal.micro_con, 0.4, bottom=bal.libres_con, label="Micro ventanas con pasantia", color=ROSA)
ax.bar(x + 0.2, bal.libres_sin, 0.4, label="Libres sin pasantia", color=MARINO)
ax.bar(x + 0.2, bal.micro_sin, 0.4, bottom=bal.libres_sin, label="Micro ventanas sin pasantia", color=AZUL_POLVO)
ax.set_xticks(x, DIAS_ES)
ax.set_ylabel("Horas")
ax.set_title("Horas libres y micro ventanas por dia")
ax.legend(fontsize=8)
f.img(fig, "horas_libres_dia", "Horas libres por dia, con y sin pasantia",
      f"De lunes a jueves con pasantia hay solo {int(sum(bal.libres_con[:4]))} horas libres completas en total; el resto son micro ventanas como el transporte y el almuerzo. El fin de semana concentra el tiempo disponible.")
f.metrica("horas_libres_lunes_jueves", int(sum(bal.libres_con[:4])), "Horas libres completas de lunes a jueves con pasantia")
f.metrica("horas_libres_semana", int(bal.libres_con.sum()), "Horas libres completas en toda la semana con pasantia")

# 5 donut del tiempo
partes = dict(horas_cat)
partes["sueno"] = sueno
partes["libre"] = max(0, 7 * 24 - sum(partes.values()))
fig, ax = plt.subplots(figsize=(7, 6))
cols = [CAT_COLOR.get(k, BEIGE if k == "libre" else LILA_BEBE) for k in partes]
w, _ = ax.pie(list(partes.values()), colors=cols, startangle=90, wedgeprops=dict(width=0.38, edgecolor="white"))
ax.legend(w, [f"{k} {v:.0f} h" for k, v in partes.items()], loc="center left", bbox_to_anchor=(1, 0.5), fontsize=8)
ax.set_title("Las 168 horas de la semana")
f.img(fig, "donut_tiempo", "Distribucion de las 168 horas semanales",
      "El sueno y los compromisos fijos ocupan la mayor parte. Lo que queda libre es el espacio en que el planificador debe colocar estudio, gym y quehaceres.")

# 6 viernes con y sin pasantia
fig, axs = plt.subplots(2, 1, figsize=(12, 3.6), sharex=True)
for ax, k in zip(axs, perfiles):
    sub = bloques[(bloques.escenario == k) & (bloques.dia == 4)]
    gantt_semana(ax, [dict(dia=0, ini=r.ini, fin=r.fin, titulo=r.titulo, categoria=r.categoria, tipo=r.tipo) for r in sub.itertuples()],
                 "Viernes " + k.replace("_", " "))
    ax.set_yticks([0], ["Viernes"])
    ax.set_ylim(0.6, -0.6)
f.img(fig, "viernes_escenarios", "El viernes con y sin pasantia",
      "Cuando termina la pasantia, el viernes pasa a jornada completa de trabajo. El agente debe reorganizar la semana con un solo interruptor.")

# 7 ventanas libres
ventanas = []
for d in range(7):
    fila = caps["con_pasantia"][d]
    largo = 0
    for v in list(fila) + [0]:
        if v > 0:
            largo += 1
        elif largo:
            ventanas.append(largo)
            largo = 0
fig, ax = plt.subplots(figsize=(8, 4))
ax.hist(ventanas, bins=range(1, max(ventanas) + 2), color=LILA, edgecolor="white", align="left")
ax.set_xlabel("Horas seguidas disponibles")
ax.set_ylabel("Cantidad de ventanas")
ax.set_title("Largo de las ventanas disponibles en la semana")
nota(ax, f"Ventanas: {len(ventanas)}\nMediana: {np.median(ventanas):.0f} h\nMaxima: {max(ventanas)} h")
f.img(fig, "ventanas_libres", "Histograma de ventanas disponibles",
      "La mayoria de las ventanas dura una hora. Por eso el estudio se divide en bloques de 30 minutos que caben en huecos cortos.")

# 8 carga diaria
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(DIAS_ES, bal.carga_horas, marker="o", color=BORGONA, lw=2.2)
ax.fill_between(range(7), bal.carga_horas, color=ROSA_BEBE, alpha=0.5)
for i, v in enumerate(bal.carga_horas):
    ax.text(i, v + 0.3, f"{v:.1f}", ha="center", fontsize=8)
ax.set_ylabel("Horas comprometidas")
ax.set_title("Carga diaria de compromisos fijos")
f.img(fig, "carga_diaria", "Carga diaria de compromisos fijos",
      "La carga cae fuerte el sabado. Esa diferencia la usa el planificador para compensar el estudio que no cabe entre semana.")

# 9 demanda vs oferta
dem = {}
for fl in p["flexibles"]:
    n = fl["veces"] * (len(fl["dias"]) if fl["tipo"] == "estudio" else 1)
    dem[fl["tipo"]] = dem.get(fl["tipo"], 0) + n * fl["dur_min"] / 60
oferta = float(bal.libres_con.sum() + 0.5 * bal.micro_con.sum())
fig, ax = plt.subplots(figsize=(8, 4.4))
ks = list(dem)
ax.bar(ks, [dem[k] for k in ks], color=[CAT_COLOR.get(k, LILA) for k in ks])
ax.axhline(oferta, color=MARINO, ls="--")
ax.text(len(ks) - 0.5, oferta + 0.4, f"Tiempo disponible aprox. {oferta:.0f} h", ha="right", color=MARINO, fontsize=9)
ax.set_ylabel("Horas por semana")
ax.set_title("Demanda semanal de tareas flexibles")
nota(ax, f"Demanda total {sum(dem.values()):.1f} h", x=0.02, ha="left")
f.img(fig, "demanda_vs_oferta", "Demanda de tareas flexibles frente al tiempo disponible",
      "La suma de estudio, gym, quehaceres y ocio cabe en la semana solo si se usa bien el fin de semana. Ese es el problema que resuelve el agente planificador.")
f.metrica("demanda_flexible_h", round(sum(dem.values()), 1), "Horas semanales que piden las tareas flexibles")
f.metrica("oferta_aprox_h", round(oferta, 1), "Horas libres mas la mitad de las micro ventanas")

# 10 dia por categoria
piv = con.pivot_table(index="dia", columns="categoria", values="horas", aggfunc="sum", fill_value=0).reindex(range(7), fill_value=0)
fig, ax = plt.subplots(figsize=(10, 4.4))
im = ax.imshow(piv.values, cmap=CMAP_LILA, aspect="auto")
ax.set_yticks(range(7), DIAS_ES)
ax.set_xticks(range(len(piv.columns)), piv.columns, rotation=30, fontsize=8)
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        if piv.values[i, j]:
            ax.text(j, i, f"{piv.values[i, j]:.1f}", ha="center", va="center", fontsize=7.5, color="white" if piv.values[i, j] > 3 else NEGRO)
ax.grid(False)
ax.set_title("Horas por dia y categoria")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "matriz_dia_categoria", "Matriz de horas por dia y categoria",
      "Resume la estructura de la semana: la universidad ocupa las mananas de lunes a jueves, la iglesia el domingo y el sabado queda abierto.")

f.cerrar("La rutina se convirtio en una matriz de capacidad de 7 dias por 18 horas. Con pasantia, de lunes a jueves no hay horas libres completas.",
         hallazgos=[f"De lunes a jueves hay {int(sum(bal.libres_con[:4]))} horas libres completas y {int(sum(bal.micro_con[:4]))} horas de micro ventanas.",
                    f"El sabado tiene {int(bal.libres_con[5])} horas libres y concentra la flexibilidad de la semana.",
                    "La meta de 90 minutos diarios de estudio no cabe completa entre semana y exige compensar el fin de semana."])
