"""FASE 02. Extraccion de documentos academicos.

Entrada : PDF de horarios del sistema de la carrera (2023 y 2026) y record academico en PDF.
Salida  : oferta de materias en tabla, validacion del lector y resumen del record.
Por que : el sistema solo entrega PDF minutos antes del sorteo. El lector convierte ese PDF en
          datos en segundos. El PDF trae texto encimado: el horario se dibuja sobre el nombre
          del docente. Se separan las capas leyendo los caracteres en el orden en que se dibujaron.
Privacidad: del record solo se guardan siglas y conteos. Cedula y registro nunca se leen a disco.
"""
from comun import *  # noqa: F401,F403
from bloom.academico import horarios, record

f = Fase(2, "Extraccion de documentos academicos",
         "Leer los PDF de horarios y el record academico y convertirlos en tablas limpias.",
         entradas=["PDF de horarios del sistema (2023 y 2026)", "Record academico en PDF"],
         salidas=["oferta_materias.csv", "validacion_lector.csv", "resumen_record.csv"],
         modelos=["Lector por capas de caracteres con pdfplumber", "Expresiones regulares"],
         teoria="Mineria de texto sobre documentos: extraccion estructurada por posicion y orden de dibujo de los caracteres.")

DOCS = rutas.PRIVADO / "documentos_entregados"
CACHE = rutas.DATOS_FUENTE / "ofertas"
CACHE.mkdir(parents=True, exist_ok=True)
fuentes = {"2-2023": "horarios_2-2023.pdf", "1-2026": "horario_mio1_2026.pdf", "2-2026": "horario_mio2_2026.pdf"}
ofertas = {}
for gestion, archivo in fuentes.items():
    ruta = DOCS / archivo
    if ruta.exists():
        datos = horarios.leer(ruta)
        with open(CACHE / f"oferta_{gestion}.json", "w", encoding="utf-8") as fh:
            json.dump(datos, fh, ensure_ascii=False, indent=1)
        f.log("lectura", f"PDF leido: {archivo}", datos["titulo"], metrica="materias", valor=len(datos["materias"]))
    else:
        datos = cargar_json(CACHE / f"oferta_{gestion}.json")
        f.log("lectura", f"Sin PDF, se usa la copia procesada de {gestion}", tipo="aviso")
    ofertas[gestion] = datos

filas, valid = [], []
for g, datos in ofertas.items():
    for m in datos["materias"]:
        sin_horario = sum(1 for p in m["paralelos"] if not p["horarios"])
        valid.append(dict(gestion=g, sigla=m["sigla"], paralelos=len(m["paralelos"]), sin_horario=sin_horario,
                          con_docente=sum(1 for p in m["paralelos"] if p["docente"]), ok=sin_horario == 0 and len(m["paralelos"]) > 0))
        for p in m["paralelos"]:
            for h in p["horarios"]:
                for d in h["dias"]:
                    filas.append(dict(gestion=g, semestre=m["semestre"], sigla=m["sigla"], prefijo=m["sigla"][:3],
                                      materia=m["nombre"], paralelo=p["paralelo"], docente=p["docente"] or "",
                                      dia=d, ini=h["ini"], fin=h["fin"], aula=h["aula"]))
of = pd.DataFrame(filas)
va = pd.DataFrame(valid)
f.guardar_csv(of, "oferta_materias.csv", "Una fila por materia, paralelo, dia y bloque horario")
f.guardar_csv(va, "validacion_lector.csv", "Control de calidad del lector por materia")
f.metrica("bloques_extraidos", len(of), "Bloques horarios extraidos de los tres PDF")
f.metrica("materias_validas_pct", round(100 * va.ok.mean(), 1), "Porcentaje de materias con todos sus paralelos con horario", "%")

rec_ruta = DOCS / "record_academico.pdf"
if rec_ruta.exists():
    rec = record.leer(rec_ruta)
    privado = rutas.PRIVADO / "record_procesado.json"
    with open(privado, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    rs = pd.DataFrame(rec["materias"])
    resumen = rs.groupby("semestre").agg(materias=("sigla", "count"), aprobadas=("aprobada", "sum")).reset_index()
    f.log("lectura", "Record academico leido", "Solo siglas y conteos se guardan fuera de la carpeta privada",
          metrica="aprobadas", valor=len(rec["aprobadas"]))
else:
    u = cargar_json(rutas.usuario_ruta())
    resumen = pd.DataFrame([dict(semestre=s, materias=0, aprobadas=0) for s in range(1, 6)])
    rs = pd.DataFrame(dict(sigla=u["aprobadas"], aprobada=True, semestre=0, nota=np.nan))
    f.log("lectura", "Sin record en PDF, se usa la lista de aprobadas del usuario", tipo="aviso")
f.guardar_csv(resumen, "resumen_record.csv", "Materias aprobadas por semestre de la malla, sin datos personales")

o26 = of[of.gestion.str.endswith("2026")]
o23 = of[of.gestion == "2-2023"]
mins_ = lambda s: s.map(minutos) / 60
of["h_ini"], of["h_fin"] = mins_(of.ini), mins_(of.fin)
of["duracion"] = of.h_fin - of.h_ini
DIAS_PDF = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"]

# 1 materias por gestion y prefijo
fig, ax = plt.subplots(figsize=(10, 4.5))
tab = of.groupby(["gestion", "prefijo"]).sigla.nunique().unstack(fill_value=0)
tab.plot(kind="bar", stacked=True, ax=ax, color=PALETA * 2, width=0.6)
ax.set_title("Materias extraidas por gestion y prefijo de sigla")
ax.set_ylabel("Materias")
ax.legend(ncol=6, fontsize=7)
ax.tick_params(axis="x", rotation=0)
f.img(fig, "materias_por_gestion", "Materias extraidas por gestion",
      "El PDF de 2023 es el horario completo de la carrera con el plan anterior. Los de 2026 son la oferta filtrada para la usuaria. El lector funciona con ambos formatos.", principal=True)

# 2 paralelos por materia
fig, ax = plt.subplots(figsize=(8, 4))
cnt = va.groupby("gestion").paralelos.value_counts().unstack(fill_value=0)
cnt.T.plot(kind="bar", ax=ax, color=[BORGONA, MARINO, LILA])
ax.set_xlabel("Paralelos por materia")
ax.set_ylabel("Materias")
ax.set_title("Cuantos paralelos ofrece cada materia")
ax.tick_params(axis="x", rotation=0)
f.img(fig, "paralelos_por_materia", "Distribucion de paralelos por materia",
      "La mayoria de las materias tiene un solo paralelo. Solo en las que tienen dos o mas existe la eleccion de docente y por eso el sistema pregunta por preferencia solo en esas.")

# 3 docente informado
fig, ax = plt.subplots(figsize=(7.5, 4))
dd = of.assign(con_doc=of.docente != "").groupby("gestion").con_doc.mean() * 100
ax.bar(dd.index, dd.values, color=[ROSA, BORGONA, MARINO])
for i, v in enumerate(dd.values):
    ax.text(i, v + 1, f"{v:.0f} %", ha="center")
ax.set_ylim(0, 110)
ax.set_ylabel("% de bloques con docente")
ax.set_title("El PDF rara vez informa el docente")
f.img(fig, "docente_informado", "Porcentaje de bloques con docente informado",
      "Confirma lo que conto la usuaria: el docente casi nunca figura. El combinador de horarios no puede depender de el y lo trata como preferencia opcional.")

# 4 y 5 mapas de calor de clases
for gest, nombre, sub in (("2026", "ocupacion_2026", o26), ("2023", "ocupacion_2023", o23)):
    M = np.zeros((6, 15))
    for r in sub.itertuples():
        if r.dia in DIAS_PDF:
            for h in range(int(minutos(r.ini) // 60), int(np.ceil(minutos(r.fin) / 60))):
                if 7 <= h < 22:
                    M[DIAS_PDF.index(r.dia), h - 7] += 1
    fig, ax = plt.subplots(figsize=(11, 3.8))
    im = ax.imshow(M, cmap=CMAP_ROSA, aspect="auto")
    ax.set_yticks(range(6), [d.capitalize() for d in DIAS_PDF])
    ax.set_xticks(range(15), [f"{h}h" for h in range(7, 22)], fontsize=8)
    ax.grid(False)
    ax.set_title(f"Bloques de clase por dia y hora, gestion {gest}")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Bloques")
    f.img(fig, nombre, f"Mapa de calor de clases {gest}",
          "Muestra en que horas se concentra la oferta. Las clases se juntan en la manana y en la tarde; los sabados casi no hay oferta.")

# 6 hora de inicio
fig, ax = plt.subplots(figsize=(8, 4))
for g, c in zip(of.gestion.unique(), [ROSA, BORGONA, MARINO]):
    ax.hist(of[of.gestion == g].h_ini, bins=np.arange(6.5, 22, 1), alpha=0.6, label=g, color=c)
ax.set_xlabel("Hora de inicio")
ax.set_ylabel("Bloques")
ax.set_title("Hora de inicio de los bloques de clase")
ax.legend()
f.img(fig, "hora_inicio", "Distribucion de la hora de inicio",
      "Hay picos a las 8:00 y a media tarde. La regla de evitar clases a las 8:00 solo se puede cumplir cuando la materia tiene otro paralelo.")

# 7 duracion
fig, ax = plt.subplots(figsize=(7.5, 4))
of.duracion.round(1).value_counts().sort_index().plot(kind="bar", ax=ax, color=LILA)
ax.set_xlabel("Horas por bloque")
ax.set_ylabel("Bloques")
ax.set_title("Duracion de los bloques de clase")
ax.tick_params(axis="x", rotation=0)
f.img(fig, "duracion_bloques", "Duracion de los bloques",
      "Casi todos los bloques duran 2 horas. Esto fija la granularidad que usa el combinador para medir puentes entre clases.")

# 8 aprobadas por semestre
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(resumen.semestre.astype(str), resumen.materias, color=BEIGE, label="Registradas")
ax.bar(resumen.semestre.astype(str), resumen.aprobadas, color=BORGONA, label="Aprobadas", width=0.5)
ax.set_xlabel("Semestre de la malla")
ax.set_ylabel("Materias")
ax.set_title("Record academico: materias aprobadas por semestre")
ax.legend()
f.img(fig, "record_por_semestre", "Materias aprobadas por semestre segun el record",
      "Se leyo el record sin guardar datos personales. Las materias aprobadas alimentan el mapa de prerrequisitos de la fase 04.")

# 9 validacion del lector
fig, ax = plt.subplots(figsize=(8, 4))
vv = va.groupby("gestion").agg(total=("sigla", "count"), ok=("ok", "sum"))
ax.bar(vv.index, vv.total, color=BEIGE, label="Materias detectadas")
ax.bar(vv.index, vv.ok, color=SALVIA, width=0.5, label="Con horario completo")
for i, (t, o) in enumerate(zip(vv.total, vv.ok)):
    ax.text(i, t + 1, f"{100 * o / t:.0f} %", ha="center")
ax.set_title("Validacion del lector de PDF")
ax.legend()
f.img(fig, "validacion_lector", "Validacion del lector",
      "Porcentaje de materias en las que todos los paralelos quedaron con dia, hora y aula. Las que fallan son materias sin horario publicado en el PDF.")

# 10 aulas mas usadas
fig, ax = plt.subplots(figsize=(9, 4.5))
au = of[of.aula != ""].aula.str.slice(0, 22).value_counts().head(12)[::-1]
ax.barh(au.index, au.values, color=MARINO)
ax.set_title("Aulas con mas bloques asignados")
ax.set_xlabel("Bloques")
f.img(fig, "aulas_frecuentes", "Aulas mas frecuentes",
      "Dato de contexto extraido del mismo PDF. Sirve para mostrar el aula en la tarjeta de cada opcion de horario.")

f.cerrar(f"Se extrajeron {len(of)} bloques de {of.sigla.nunique()} materias en tres gestiones.",
         hallazgos=[(f"Entre {dd.min():.0f} y {dd.max():.0f} % de los bloques trae docente segun la gestion." if dd.min() < dd.max() else f"El {dd.min():.0f} % de los bloques trae docente."),
                    "El lector por capas separa el horario del nombre del docente aunque esten encimados.",
                    "El record se procesa de forma local y solo salen siglas aprobadas."])
