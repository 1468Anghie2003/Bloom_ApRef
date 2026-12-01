"""FASE 04. Malla curricular, prerrequisitos y ruta de avance.

Entrada : config/menciones/ia_ciencia_datos.json y materias aprobadas.
Salida  : grafo de prerrequisitos, ruta critica, recomendacion del proximo semestre y ruta minima a titularse.
Por que : no basta listar materias. La malla es un grafo dirigido; la profundidad de cada nodo dice
          cuantas materias dependen de el. Tomar primero las de mayor profundidad acorta la carrera.
"""
import networkx as nx

from comun import *  # noqa: F401,F403
from bloom.academico import malla as M

f = Fase(4, "Malla, prerrequisitos y ruta de avance",
         "Modelar la malla como grafo dirigido para recomendar materias y estimar cuanto falta para titularse.",
         entradas=["config/menciones/ia_ciencia_datos.json", "Materias aprobadas del usuario"],
         salidas=["estado_malla.csv", "recomendacion.csv", "ruta_minima.csv"],
         modelos=["Grafo dirigido aciclico", "Profundidad por busqueda en profundidad", "Planificacion codiciosa por niveles"],
         teoria="Un grafo dirigido aciclico permite ordenar materias topologicamente; la ruta critica marca el minimo de semestres.")

malla = M.cargar("ia_ciencia_datos")
u = cargar_json(rutas.usuario_ruta())
est = M.estado(malla, u["aprobadas"], u["en_curso"])
df = pd.DataFrame(est["materias"])
f.guardar_csv(df.drop(columns=["prerrequisitos", "faltan", "desbloquea"]).assign(
    faltan=df.faltan.map(" ".join), desbloquea=df.desbloquea.map(" ".join)), "estado_malla.csv", "Estado de cada materia")
f.metrica("avance_pct", est["porcentaje"], "Porcentaje de la malla aprobado", "%")
top, todas = M.recomendar(malla, u["aprobadas"], u["en_curso"], u.get("prioridades", []))
f.guardar_csv(pd.DataFrame(todas).assign(razones=lambda x: x.razones.map("; ".join)), "recomendacion.csv", "Ranking de materias para el proximo semestre")
ruta = M.ruta_minima(malla, u["aprobadas"], u["en_curso"], 6)
f.guardar_csv(pd.DataFrame([dict(semestre_futuro=i + 1, materias=" ".join(r), cantidad=len(r)) for i, r in enumerate(ruta)]),
              "ruta_minima.csv", "Semestres minimos restantes tomando hasta 6 materias")
f.metrica("semestres_restantes", len(ruta), "Semestres minimos para terminar con 6 materias por semestre, contando el actual en curso")

G = nx.DiGraph()
base = [m for m in est["materias"] if m["semestre"] != "E"]
for m in base:
    G.add_node(m["sigla"], **m)
for m in base:
    for r in m["prerrequisitos"]:
        if r in G:
            G.add_edge(r, m["sigla"])
pos = {}
for s in range(1, 10):
    col = [m["sigla"] for m in base if m["semestre"] == s]
    for i, sg in enumerate(col):
        pos[sg] = (s, -i + len(col) / 2)
COLE = {"aprobada": SALVIA, "en_curso": LILA, "disponible": BORGONA, "bloqueada": "#D8CFC7", "simulada": ORO}

# 1 grafo de la malla
fig, ax = plt.subplots(figsize=(15, 7.5))
nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#B9AAA0", arrows=True, arrowsize=9, width=0.8,
                       connectionstyle="arc3,rad=0.08", min_target_margin=12)
for estado, c in COLE.items():
    nodos = [n for n in G if G.nodes[n]["estado"] == estado]
    nx.draw_networkx_nodes(G, pos, nodelist=nodos, node_color=c, node_size=780, ax=ax, edgecolors="white", linewidths=1.5, label=estado)
nx.draw_networkx_labels(G, pos, {n: n.replace("-", "\n") for n in G}, font_size=6.2, ax=ax,
                        font_color="white")
ax.set_xticks(range(1, 10), [f"Sem {s}" for s in range(1, 10)])
ax.tick_params(left=False, labelleft=False, bottom=True, labelbottom=True)
ax.legend(scatterpoints=1, fontsize=9, loc="upper right")
ax.set_title("Malla de IA y Ciencias de Datos como grafo de prerrequisitos")
ax.grid(False)
f.img(fig, "grafo_malla", "Grafo de la malla coloreado por estado",
      "Verde aprobada, lila en curso, borgona disponible, gris bloqueada. Cada flecha va del prerrequisito a la materia que habilita. Esta misma vista es interactiva en la app.", principal=True)

# 2 profundidad
prof = M.profundidad(malla)
pf = sorted(((s, prof[s]) for s in G), key=lambda x: -x[1])[:18][::-1]
fig, ax = plt.subplots(figsize=(8, 6))
ax.barh([s for s, _ in pf], [v for _, v in pf], color=[COLE[G.nodes[s]["estado"]] for s, _ in pf])
ax.set_xlabel("Largo de la cadena que depende de la materia")
ax.set_title("Ruta critica: materias de mayor profundidad")
f.img(fig, "profundidad", "Profundidad de cada materia",
      "Mientras mas larga la cadena que cuelga de una materia, mas semestres atrasa reprobarla o postergarla. Es el criterio principal de la recomendacion.")

# 3 grado de salida
gs = sorted(((n, G.out_degree(n)) for n in G), key=lambda x: -x[1])[:15][::-1]
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.barh([n for n, _ in gs], [v for _, v in gs], color=MARINO)
ax.set_xlabel("Materias que habilita directamente")
ax.set_title("Materias que mas destraban")
f.img(fig, "grado_salida", "Grado de salida en el grafo",
      "Cuenta cuantas materias se habilitan directamente al aprobar cada una. Complementa a la profundidad.")

# 4 avance por semestre
av = df[df.semestre != "E"].groupby(["semestre", "estado"]).size().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(9, 4.3))
abajo = np.zeros(len(av))
for e in ["aprobada", "en_curso", "disponible", "bloqueada"]:
    if e in av:
        ax.bar(av.index.astype(str), av[e], bottom=abajo, color=COLE[e], label=e)
        abajo += av[e].values
ax.set_xlabel("Semestre")
ax.set_ylabel("Materias")
ax.set_title(f"Avance por semestre: {est['porcentaje']} % de la malla")
ax.legend(fontsize=8)
f.img(fig, "avance_semestre", "Avance por semestre",
      "La usuaria cursa materias de varios semestres a la vez. El grafico muestra donde estan los huecos que atrasan la titulacion.")

# 5 areas
ar = df[df.semestre != "E"].groupby("area").estado.apply(lambda s: (s == "aprobada").mean() * 100)
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.bar(ar.index, ar.values, color=PALETA[:len(ar)])
ax.set_ylabel("% aprobado")
ax.set_ylim(0, 105)
ax.set_title("Avance por area de conocimiento")
f.img(fig, "avance_area", "Avance por area",
      "Las areas de estadistica e inteligencia artificial son prioridad de la usuaria; el recomendador les da puntos extra.")

# 6 recomendacion
rec = pd.DataFrame(todas).head(10)[::-1]
fig, ax = plt.subplots(figsize=(9, 5))
ax.barh(rec.sigla + " " + rec.nombre.str.slice(0, 26), rec.puntaje, color=[BORGONA if s in [t["sigla"] for t in top] else BEIGE for s in rec.sigla])
ax.set_xlabel("Puntaje de recomendacion")
ax.set_title("Materias recomendadas para el proximo semestre")
f.img(fig, "recomendacion", "Ranking de materias para el proximo semestre",
      "Supone que aprueba lo que cursa ahora. Borgona son las seis recomendadas. El puntaje combina profundidad, cuantas habilita, semestre y prioridades.", principal=True)

# 7 ruta minima
fig, ax = plt.subplots(figsize=(11, 4.5))
for i, r in enumerate(ruta):
    for j, s in enumerate(r):
        ax.add_patch(plt.Rectangle((i, j), 0.9, 0.85, color=PALETA[i % len(PALETA)], alpha=0.85))
        ax.text(i + 0.45, j + 0.42, s, ha="center", va="center", color="white", fontsize=8)
ax.set_xlim(0, len(ruta))
ax.set_ylim(0, 6.2)
ax.set_xticks([i + 0.45 for i in range(len(ruta))], [f"Semestre +{i + 1}" for i in range(len(ruta))])
ax.set_yticks([])
ax.grid(False)
ax.set_title(f"Ruta minima a la titulacion: {len(ruta)} semestres con hasta 6 materias")
f.img(fig, "ruta_minima", "Ruta minima a la titulacion",
      "Plan codicioso por niveles del grafo. No es un horario: es el orden de materias que respeta los prerrequisitos y minimiza semestres.")

# 8 sensibilidad a la carga
ks = list(range(3, 9))
sem = [len(M.ruta_minima(malla, u["aprobadas"], u["en_curso"], k)) for k in ks]
fig, ax = plt.subplots(figsize=(7.5, 4))
ax.plot(ks, sem, "o-", color=BORGONA, lw=2.2)
for k, s in zip(ks, sem):
    ax.text(k, s + 0.1, str(s), ha="center")
ax.set_xlabel("Materias por semestre")
ax.set_ylabel("Semestres restantes")
ax.set_title("Cuanto acelera tomar mas materias")
f.img(fig, "sensibilidad_carga", "Semestres restantes segun materias por semestre",
      "A partir de cierto numero de materias no se gana tiempo: los prerrequisitos en cadena ponen un piso. Ese piso es la ruta critica.")

# 9 simulacion: que se abre si apruebo
disp = [m for m in est["materias"] if m["estado"] in ("disponible", "en_curso") and m["semestre"] != "E"]
abre = []
for m in disp:
    e2 = M.estado(malla, u["aprobadas"] + [m["sigla"]], [x for x in u["en_curso"] if x != m["sigla"]])
    nuevas = sum(1 for a, b in zip(est["materias"], e2["materias"]) if a["estado"] == "bloqueada" and b["estado"] == "disponible")
    abre.append((m["sigla"], nuevas))
abre.sort(key=lambda x: x[1])
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh([a for a, _ in abre], [b for _, b in abre], color=ROSA)
ax.set_xlabel("Materias nuevas que se habilitan")
ax.set_title("Simulacion: que se abre si apruebo cada materia")
f.img(fig, "simulacion_aprobar", "Simulacion de aprobacion",
      "Es la misma logica del mapa interactivo de la app: al marcar una materia como aprobada se recalcula que se desbloquea.")

# 10 matriz de prerrequisitos
orden = [m["sigla"] for m in base]
A = nx.to_numpy_array(G, nodelist=orden)
fig, ax = plt.subplots(figsize=(9, 8))
ax.imshow(A, cmap=CMAP_LILA, aspect="auto")
ax.set_xticks(range(len(orden)), orden, rotation=90, fontsize=5.5)
ax.set_yticks(range(len(orden)), orden, fontsize=5.5)
ax.grid(False)
ax.set_title("Matriz de adyacencia de prerrequisitos")
f.img(fig, "matriz_adyacencia", "Matriz de adyacencia",
      "Fila prerrequisito, columna materia que habilita. Todas las marcas quedan sobre la diagonal porque el grafo es aciclico.")

f.cerrar(f"Avance {est['porcentaje']} %. Recomendadas: {', '.join(t['sigla'] for t in top)}. Ruta minima de {len(ruta)} semestres.",
         hallazgos=[f"La materia con mas profundidad pendiente es {pf[-1][0]}.",
                    f"Con 6 materias por semestre la titulacion minima es en {len(ruta)} semestres, contando el que cursa.",
                    "Despues de cierto numero de materias por semestre no se gana tiempo por la cadena de prerrequisitos."])
