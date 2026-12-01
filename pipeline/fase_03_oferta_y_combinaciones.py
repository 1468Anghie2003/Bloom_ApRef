"""FASE 03. Limpieza de la oferta y combinaciones de inscripcion.

Entrada : oferta extraida en la fase 02 y perfil de la usuaria.
Salida  : calidad de datos, matriz de choques, todas las combinaciones validas con su puntaje y planes B.
Por que : el dia del sorteo hay 20 minutos para inscribirse. El sistema arma de antemano todas las
          combinaciones sin choques, las ordena con las reglas de la usuaria y prepara un plan B por si
          el paralelo preferido se queda sin cupo.
Reglas  : sin choques; ingles intocable; puentes de maximo 2 horas salvo uno de hasta 6 que sirva para
          ir al trabajo; evitar viernes, sabado y clases a las 8:00; sumar si es el docente preferido.
"""
import itertools

from comun import *  # noqa: F401,F403
from bloom.academico import combinador as cb
from bloom.rl.coach import cargar_perfil

f = Fase(3, "Oferta academica y combinaciones de inscripcion",
         "Limpiar la oferta y generar todas las combinaciones de horario validas con su puntaje y planes B.",
         entradas=["salidas/fase_02/datos/oferta_materias.csv", "datos_fuente/ofertas/oferta_2-2026.json", "config/perfil_base.json"],
         salidas=["calidad_datos.csv", "combinaciones.csv", "planes_b.json"],
         modelos=["Busqueda exhaustiva con poda por choques", "Funcion de puntaje por reglas", "Aprendizaje de preferencias por pares"],
         teoria="Optimizacion combinatoria con restricciones duras y blandas. Las duras eliminan opciones, las blandas las ordenan.")

of = leer_datos(2, "oferta_materias.csv")
calidad = pd.DataFrame([dict(campo=c, vacios_pct=round(100 * (of[c].isna() | (of[c].astype(str) == "")).mean(), 1))
                        for c in ["sigla", "materia", "paralelo", "docente", "dia", "ini", "fin", "aula"]])
f.guardar_csv(calidad, "calidad_datos.csv", "Porcentaje de valores vacios por campo")
dups = of.duplicated().sum()
of = of.drop_duplicates()
f.log("limpieza", "Duplicados eliminados", metrica="duplicados", valor=int(dups))

oferta = cargar_json(rutas.DATOS_FUENTE / "ofertas" / "oferta_2-2026.json")["materias"]
perfil = cargar_perfil()
fijos = cb.compromisos(perfil)
elegidas = [m["sigla"] for m in oferta]
preferidos = {"INF-244": "C"}
res = cb.combinaciones(oferta, elegidas, True, preferidos, top=10_000, fijos_perfil=fijos)
res["opciones"].sort(key=lambda o: -o["puntaje"])
total = int(np.prod([len(m["paralelos"]) for m in oferta]))
f.metrica("combinaciones_posibles", total, "Producto de paralelos de las materias elegidas")
f.metrica("combinaciones_validas", res["total_validas"], "Combinaciones sin choques entre clases. El ingles virtual no cuenta como choque")
comb = pd.DataFrame([dict(rank=i + 1, puntaje=o["puntaje"], **{k: v["paralelo"] for k, v in o["eleccion"].items()},
                          **{"c_" + k: v for k, v in o["desglose"].items()}) for i, o in enumerate(res["opciones"])]).fillna(0)
f.guardar_csv(comb, "combinaciones.csv", "Todas las combinaciones validas ordenadas por puntaje")
mejor = res["opciones"][0]
planes = cb.plan_b(oferta, elegidas, mejor, True, preferidos, fijos_perfil=fijos)
f.guardar_json(dict(recomendada=mejor, planes_b=planes), "planes_b.json", "Opcion recomendada y plan B por cada materia con varios paralelos")

# 1 horas semanales por materia
fig, ax = plt.subplots(figsize=(9, 4))
o26 = of[of.gestion == "2-2026"].copy()
o26["h"] = (o26.fin.map(minutos) - o26.ini.map(minutos)) / 60
hs = o26.groupby(["sigla", "paralelo"]).h.sum().groupby("sigla").mean().sort_values()
ax.barh([f"{s}" for s in hs.index], hs.values, color=[BORGONA, MARINO, LILA, ROSA][:len(hs)])
ax.set_xlabel("Horas de clase por semana")
ax.set_title("Carga horaria semanal por materia, segundo 2026")
f.img(fig, "horas_por_materia", "Horas semanales por materia",
      "Cada materia pide entre 4 y 6 horas semanales. Es lo que el combinador debe encajar en la semana sin tocar el ingles.")

# 2 matriz de choques
sig = [m["sigla"] for m in oferta]
C = np.zeros((len(sig), len(sig)))
for i, j in itertools.combinations(range(len(oferta)), 2):
    pares = list(itertools.product(oferta[i]["paralelos"], oferta[j]["paralelos"]))
    ch = sum(any(cb.choca(a, b) for a in cb.bloques(p) for b in cb.bloques(q)) for p, q in pares)
    C[i, j] = C[j, i] = ch / len(pares)
fig, ax = plt.subplots(figsize=(6.5, 5.2))
im = ax.imshow(C, cmap=CMAP_ROSA, vmin=0, vmax=1)
ax.set_xticks(range(len(sig)), sig, rotation=30)
ax.set_yticks(range(len(sig)), sig)
for i in range(len(sig)):
    for j in range(len(sig)):
        ax.text(j, i, f"{C[i, j]:.2f}", ha="center", va="center", fontsize=9, color="white" if C[i, j] > 0.5 else NEGRO)
ax.grid(False)
ax.set_title("Proporcion de pares de paralelos que chocan")
fig.colorbar(im, ax=ax, shrink=0.8)
f.img(fig, "matriz_choques", "Matriz de choques entre materias",
      "Valor 1 significa que todas las combinaciones de paralelos de ese par chocan. Esta matriz explica por que algunas combinaciones desaparecen antes de puntuar.", principal=True)

# 3 espacio de busqueda
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(["Posibles", "Sin choques", "Recomendada"], [total, res["total_validas"], 1], color=[BEIGE, LILA, BORGONA])
for i, v in enumerate([total, res["total_validas"], 1]):
    ax.text(i, v + 0.1, str(v), ha="center", fontsize=11)
ax.set_title("Espacio de busqueda del combinador")
f.img(fig, "espacio_busqueda", "Del total de combinaciones a la recomendada",
      "La busqueda es exhaustiva: revisa todas las combinaciones, descarta las que chocan y ordena las demas. Con 5 o 6 materias toma menos de un segundo.")

# 4 distribucion de puntajes
fig, ax = plt.subplots(figsize=(8, 4))
ax.hist(comb.puntaje, bins=max(5, len(comb) // 2), color=LILA, edgecolor="white")
ax.axvline(mejor["puntaje"], color=BORGONA, lw=2.5, label="Recomendada")
ax.set_xlabel("Puntaje")
ax.set_ylabel("Combinaciones")
ax.set_title("Distribucion de puntajes de las combinaciones validas")
ax.legend()
f.img(fig, "distribucion_puntajes", "Distribucion de puntajes",
      "La recomendada es la de mayor puntaje. El puntaje resume las reglas: puentes, dias que se quieren evitar, clases a las 8:00 y docente preferido.")

# 5 desglose de componentes
comp = [c for c in comb.columns if c.startswith("c_")]
fig, ax = plt.subplots(figsize=(10, 4.5))
abajo = np.zeros(min(6, len(comb)))
top = comb.head(6)
for k, c in enumerate(comp):
    v = top[c].values
    ax.bar(top["rank"].astype(str), v, bottom=np.where(v < 0, 0, 0) + 0, color=PALETA[k % len(PALETA)], label=c[2:].replace("_", " "), alpha=0.85)
ax.plot(top["rank"].astype(str), top.puntaje, "o-", color=NEGRO, label="Puntaje total")
ax.axhline(0, color="#999", lw=0.8)
ax.set_xlabel("Posicion en el ranking")
ax.set_title("Componentes del puntaje en las mejores opciones")
ax.legend(fontsize=7, ncol=3)
f.img(fig, "desglose_puntaje", "Componentes del puntaje",
      "Muestra que regla suma o resta en cada opcion. Asi la recomendacion es explicable y no una caja negra.")

# 6 semana recomendada
fig, ax = plt.subplots(figsize=(12, 4.2))
blo = []
DIAS_PDF = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"]
for d, cl in mejor["semana"].items():
    for s, a, b in cl:
        blo.append(dict(dia=DIAS_PDF.index(d), ini=a, fin=b, titulo=s, categoria="universidad"))
for fj in fijos:
    for d in fj["dias"]:
        blo.append(dict(dia=DIAS_PDF.index(d), ini=fj["ini"], fin=fj["fin"], titulo=fj["nombre"],
                        categoria="ingles" if "ngles" in fj["nombre"] else ("pasantia" if "asant" in fj["nombre"] else "trabajo")))
gantt_semana(ax, blo, "Semana de la combinacion recomendada con sus compromisos", h0=7, h1=22)
f.img(fig, "semana_recomendada", "Semana de la opcion recomendada",
      "Las clases elegidas se encajan con la pasantia, el trabajo y el ingles. La vista es la misma que la app muestra el dia del sorteo.", principal=True)

# 7 planes B
fig, ax = plt.subplots(figsize=(8, 4))
pb = [(s, o["puntaje"] if o else np.nan) for s, o in planes.items()]
if pb:
    ax.bar([s for s, _ in pb], [mejor["puntaje"] - v for _, v in pb], color=ROSA)
ax.set_ylabel("Puntos que se pierden")
ax.set_title("Costo de cada plan B frente a la recomendada")
f.img(fig, "costo_plan_b", "Costo de cada plan B",
      "Si el paralelo elegido se llena, el plan B ya esta calculado. La barra muestra cuanto empeora la semana con la segunda opcion.")

# 8 efecto de preferencias y pasantia
esc = {}
for nombre, pas, pref in (("con pasantia y docente", True, preferidos), ("con pasantia sin docente", True, {}),
                          ("sin pasantia y docente", False, preferidos), ("sin pasantia sin docente", False, {})):
    fj = cb.compromisos(cargar_perfil(con_pasantia=pas))
    r = cb.combinaciones(oferta, elegidas, pas, pref, top=1, fijos_perfil=fj)
    esc[nombre] = r["opciones"][0]["puntaje"] if r["opciones"] else np.nan
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(list(esc), list(esc.values()), color=[BORGONA, ROSA, MARINO, AZUL_POLVO])
ax.set_ylabel("Puntaje de la mejor opcion")
ax.set_title("Efecto del docente preferido y de la pasantia")
ax.tick_params(axis="x", labelsize=8)
f.img(fig, "escenarios", "Escenarios de preferencia",
      "Sin pasantia la semana se libera y el puntaje sube. Marcar un docente preferido cambia el orden de las opciones pero nunca habilita choques.")

# 9 sensibilidad de reglas
orig = dict(cb.PESOS)
sens = {}
for regla in ["viernes", "dia_en_la_u", "hora_choque", "hora_muerta", "temprano", "docente_preferido"]:
    cb.PESOS.update(orig)
    cb.PESOS[regla] = 0.0
    r = cb.combinaciones(oferta, elegidas, True, preferidos, top=1, fijos_perfil=fijos)
    sens[regla] = r["opciones"][0]["eleccion"] != mejor["eleccion"]
cb.PESOS.update(orig)
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.bar(list(sens), [int(v) for v in sens.values()], color=[BORGONA if v else BEIGE for v in sens.values()])
ax.set_yticks([0, 1], ["No cambia", "Cambia"])
ax.set_title("Si se apaga una regla, cambia la recomendacion?")
ax.tick_params(axis="x", labelsize=8)
f.img(fig, "sensibilidad_reglas", "Sensibilidad de la recomendacion a cada regla",
      "Identifica que reglas deciden la recomendacion en este semestre. Las que no la cambian estan cubiertas por otras restricciones.")

# 10 calidad de datos
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(calidad.campo, calidad.vacios_pct, color=[ROSA if v > 50 else SALVIA for v in calidad.vacios_pct])
for i, v in enumerate(calidad.vacios_pct):
    ax.text(v + 1, i, f"{v} %", va="center", fontsize=8)
ax.set_xlim(0, 110)
ax.set_xlabel("% vacios")
ax.set_title("Calidad de datos de la oferta extraida")
f.img(fig, "calidad_datos", "Valores vacios por campo",
      "El unico campo con muchos vacios es docente. Todos los campos que necesita el combinador estan completos.")

f.cerrar(f"{res['total_validas']} de {total} combinaciones son validas. La recomendada suma {mejor['puntaje']} puntos y cada materia con varios paralelos tiene plan B.",
         hallazgos=["La busqueda exhaustiva es suficiente porque el espacio es pequeno: el problema real es la falta de tiempo en el sorteo, no el calculo.",
                    "El docente casi nunca esta en el PDF, por eso la preferencia es un boton opcional y no una regla."])
