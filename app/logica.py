"""Reglas de la app: perfil por usuaria, plan de la semana, checklist del dia, puntos, progreso,
asistente emocional y finanzas."""
import copy
import datetime as dt
import json
import random
from pathlib import Path

from bloom import rutas
from bloom.mineria import analitica as M
from bloom.rl import coach as C
from bloom.rl import planificador as P
from bloom.rl.vivo import CoachVivo, PlanVivo

import almacen as A

DIAS = C.DIAS
PUNTOS = dict(estudio=15, repaso=20, gym=15, hogar=10, cachorros=8, preparacion=8, ocio=5, rutina=5, ducha=5, dormir=15, agua_meta=10)
_cache = {}


def hoy():
    return dt.date.today()


def lunes(d=None):
    d = d or hoy()
    return d - dt.timedelta(days=d.weekday())


# perfil
GESTIONADAS = ("ocupado", "paralelo")


def _sembrar_actividades(uid, base):
    """La primera vez, los bloques fijos del perfil (clases, pasantia, trabajo, ingles, iglesia) pasan a ser
    actividades editables con fechas de inicio y fin."""
    if A.q("SELECT id FROM actividades WHERE usuario_id=? LIMIT 1", (uid,), uno=True):
        return
    grupos = {}
    for i, d in enumerate(DIAS):
        for b in base["semana"][d]:
            if b["tipo"] in GESTIONADAS:
                k = (b["act"], b["ini"], b["fin"], b["categoria"], b["tipo"], b.get("negociable", True))
                grupos.setdefault(k, []).append(i)
    for (t, ini, fin, cat, tipo, neg), dias in grupos.items():
        A.ex("INSERT INTO actividades(usuario_id, titulo, categoria, tipo, dias, ini, fin, origen, silencio, negociable) VALUES(?,?,?,?,?,?,?,?,?,?)",
             (uid, t, cat, tipo, json.dumps(dias), ini, fin, "perfil", int(cat == "universidad"), int(bool(neg))))


def actividades(uid, solo_activas=False):
    filas = A.q("SELECT * FROM actividades WHERE usuario_id=? ORDER BY categoria, ini", (uid,))
    for f in filas:
        f["dias"] = json.loads(f["dias"] or "[]")
    return [f for f in filas if f["activo"]] if solo_activas else filas


def vigente(act, fecha):
    f = str(fecha)
    return bool(act["activo"]) and (not act["desde"] or act["desde"] <= f) and (not act["hasta"] or f <= act["hasta"])


def perfil_usuario(uid, lun=None):
    """Perfil de la semana que empieza en lun: rutina base mas las actividades vigentes esa semana."""
    p = A.carpeta(uid) / "perfil.json"
    if not p.exists():
        base = json.loads(Path(rutas.perfil_ruta()).read_text(encoding="utf-8"))
        p.write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    base = json.loads(p.read_text(encoding="utf-8"))
    aj = A.usuario(uid)["ajustes"]
    for k in ("despertar", "despertar_finde", "dormir", "agua_meta_vasos", "estudio_meta_min", "max_avisos_dia"):
        if aj.get(k):
            base[k] = aj[k]
    _sembrar_actividades(uid, base)
    lun = lun or lunes()
    con_pas = aj.get("pasantia", True)
    for i, d in enumerate(DIAS):
        bl = [b for b in base["semana"][d] if b["tipo"] not in GESTIONADAS]
        fecha = lun + dt.timedelta(days=i)
        for a in actividades(uid):
            if i in a["dias"] and vigente(a, fecha) and (con_pas or a["categoria"] != "pasantia"):
                bl.append(dict(id=f"act{a['id']}", ini=a["ini"], fin=a["fin"], act=a["titulo"], tipo=a["tipo"], categoria=a["categoria"],
                               negociable=bool(a["negociable"]), aula=a.get("aula"), silencio=bool(a["silencio"])))
        base["semana"][d] = sorted(bl, key=lambda b: b["ini"])
    for k in ("flex_gym_dias",):
        if aj.get(k):
            for f in base.get("flexibles", []):
                if f["id"] == "gym":
                    f["dias"] = aj[k]
    if aj.get("estudio_veces"):
        for f in base.get("flexibles", []):
            if f["id"] == "estudio":
                f["veces"] = int(aj["estudio_veces"])
    return C.perfil_efectivo(base, True)


def excepcion_de(uid, fecha):
    """Excepcion del dia: la marcada ese dia o una regla con fechas y dias de la semana."""
    datos = A.dia(uid, str(fecha))
    if datos.get("excepcion"):
        e = datos["excepcion"]
        return e if isinstance(e, dict) else dict(causa=str(e), efecto="pausa")
    for r in A.q("SELECT * FROM excepciones WHERE usuario_id=? ORDER BY id DESC", (uid,)):
        dias = json.loads(r["dias"] or "[]")
        if (not r["desde"] or r["desde"] <= str(fecha)) and (not r["hasta"] or str(fecha) <= r["hasta"]) and (not dias or fecha.weekday() in dias):
            return dict(causa=r["causa"], efecto=r["efecto"], id=r["id"], nota=r["nota"])
    return None


def actividad_ahora(uid, ahora=None):
    ahora = ahora or dt.datetime.now()
    t = ahora.strftime("%H:%M")
    for a in actividades(uid, True):
        if ahora.weekday() in a["dias"] and vigente(a, ahora.date()) and a["ini"] <= t < a["fin"]:
            return a
    return None


def modo_aviso(uid, ahora=None):
    """dormida: no llega nada del coach. silencio: llega sin sonido (clases). normal: con sonido."""
    ahora = ahora or dt.datetime.now()
    aj = A.usuario(uid)["ajustes"]
    perfil = perfil_usuario(uid)
    t = ahora.strftime("%H:%M")
    desp = perfil["despertar_finde"] if ahora.weekday() >= 5 else perfil["despertar"]
    dormida = A.dia(uid, str(ahora.date())).get("checks", {}).get("h_dormir")
    if aj.get("no_molestar_dormida", True) and (t >= perfil["dormir"] or t < desp or (dormida and t >= "20:00")):
        return "dormida"
    a = actividad_ahora(uid, ahora)
    if aj.get("silencio_en_clases", True) and a and (a["silencio"] or a["categoria"] == "universidad"):
        return "silencio"
    if aj.get("sonido_avisos", True) is False:
        return "silencio"
    return "normal"


def coach(uid):
    k = ("coach", uid)
    if k not in _cache:
        _cache[k] = CoachVivo(A.carpeta(uid), perfil_usuario(uid))
    return _cache[k]


def planificador(uid):
    k = ("plan", uid)
    if k not in _cache:
        _cache[k] = PlanVivo(A.carpeta(uid))
    return _cache[k]


def invalidar(uid):
    _cache.pop(("coach", uid), None)
    for f in A.carpeta(uid).glob("plan_*.json"):
        f.unlink()


# plan semanal
def plan_semana(uid, lun=None, forzar=False):
    lun = lun or lunes()
    ruta = A.carpeta(uid) / f"plan_{lun}.json"
    if ruta.exists() and not forzar:
        return json.loads(ruta.read_text(encoding="utf-8"))
    dom = lun + dt.timedelta(days=6)
    ev = [dict(dia=(dt.date.fromisoformat(e["fecha"]) - lun).days, ini=e["ini"], fin=e["fin"], titulo=e["titulo"], id=f"ev{e['id']}",
               categoria=e["categoria"])
          for e in A.q("SELECT * FROM eventos WHERE usuario_id=? AND fecha BETWEEN ? AND ?", (uid, str(lun), str(dom)))]
    exs = [((dt.date.fromisoformat(e["fecha"]) - lun).days, e["titulo"])
           for e in A.q("SELECT * FROM examenes WHERE usuario_id=? AND fecha BETWEEN ? AND ?", (uid, str(lun), str(dom + dt.timedelta(days=1))))]
    exs = [(min(6, d), t) for d, t in exs if d >= 1]
    quitar = set()
    for r in A.q("SELECT * FROM quitados WHERE usuario_id=?", (uid,)):
        if not r["fecha"]:
            quitar.add(r["bloque"])
        else:
            d = (dt.date.fromisoformat(r["fecha"]) - lun).days
            if 0 <= d <= 6:
                quitar.add((d, r["bloque"]))
    perfil = perfil_usuario(uid, lun)
    perfil["flexibles"] = [f for f in perfil.get("flexibles", []) if f["id"] not in quitar]
    plan = planificador(uid).planificar(perfil, ev, exs, quitar)
    # quitar solo hoy tambien aplica a bloques flexibles colocados por el agente
    plan["bloques"] = [b for b in plan["bloques"] if b["id"] not in quitar and (b["dia"], b["id"]) not in quitar
                       and _base_id(b["id"]) not in quitar]
    plan["lunes"] = str(lun)
    plan["fechas"] = [str(lun + dt.timedelta(days=i)) for i in range(7)]
    plan["examenes"] = [dict(dia=d, titulo=t) for d, t in exs]
    plan["generado"] = dt.datetime.now().isoformat(timespec="seconds")
    ruta.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return plan


def _base_id(bid):
    """estudio_3_1 -> estudio, gym_0 -> gym, limpiar_cuarto_0 -> limpiar_cuarto."""
    import re
    return re.sub(r"(_\d+)+(_comp)?$", "", bid or "")


# checklist del dia
def checklist(uid, fecha=None):
    fecha = fecha or hoy()
    d = fecha.weekday()
    plan = plan_semana(uid, lunes(fecha))
    datos = A.dia(uid, str(fecha))
    hechos = datos.get("checks", {})
    items = []
    for b in plan["fijos"]:
        if b["dia"] == d and b["tipo"] == "rutina":
            items.append(dict(id=f"f_{b['id']}", titulo=b["titulo"], ini=b["ini"], fin=b["fin"], tipo="rutina",
                              categoria=b["categoria"], puntos=PUNTOS["rutina"]))
    for b in plan["bloques"]:
        if b["dia"] == d:
            items.append(dict(id=f"p_{b['id']}", titulo=b["titulo"], ini=b["ini"], fin=b["fin"], tipo=b["tipo"], categoria=b["tipo"],
                              puntos=PUNTOS.get(b["tipo"], 8), s=b["s"], a=b["a"], franja=b["franja"], alternativas=b["alternativas"]))
    ref = dt.date.fromisoformat(A.usuario(uid)["ajustes"].get("ducha_ref", "2026-01-01"))
    if (fecha - ref).days % max(1, int(A.usuario(uid)["ajustes"].get("ducha_cada", 2))) == 0:
        items.append(dict(id="h_ducha", titulo="Ducha", tipo="habito", categoria="cuidado", puntos=PUNTOS["ducha"]))
    perfil = perfil_usuario(uid)
    items.append(dict(id="h_dormir", titulo=f"Dormir a las {perfil['dormir']}", ini=perfil["dormir"], tipo="habito", categoria="salud",
                      puntos=PUNTOS["dormir"]))
    for h in A.q("SELECT * FROM habitos WHERE usuario_id=? AND activo=1", (uid,)):
        dias = json.loads(h["dias"] or "[]")
        if not dias or d in dias:
            items.append(dict(id=f"u_{h['id']}", titulo=h["titulo"], tipo="propio", categoria=h["categoria"], puntos=h["puntos"]))
    items.sort(key=lambda x: x.get("ini") or "99")
    for it in items:
        it["hecho"] = bool(hechos.get(it["id"]))
    return items


def resumen_dia(uid, fecha=None):
    fecha = fecha or hoy()
    datos = A.dia(uid, str(fecha))
    items = checklist(uid, fecha)
    perfil = perfil_usuario(uid)
    agua = datos.get("agua", 0)
    puntos = sum(i["puntos"] for i in items if i["hecho"]) + 2 * agua + (PUNTOS["agua_meta"] if agua >= perfil["agua_meta_vasos"] else 0)
    estudio = sum(1 for i in items if i["hecho"] and i["tipo"] in ("estudio", "repaso"))
    datos.update(puntos=puntos, estudio=estudio * 30, tareas=sum(1 for i in items if i["hecho"] and i["tipo"] not in ("estudio", "repaso")),
                 sueno=int(bool(datos.get("checks", {}).get("h_dormir"))))
    A.guardar_dia(uid, str(fecha), datos)
    return dict(fecha=str(fecha), dia=DIAS[fecha.weekday()], items=items, agua=agua, agua_meta=perfil["agua_meta_vasos"],
                agua_litros=round(agua * 0.25, 2), puntos=puntos, puntos_posibles=sum(i["puntos"] for i in items) + 2 * perfil["agua_meta_vasos"] + 10,
                estudio_min=estudio * 30, estudio_meta=perfil["estudio_meta_min"], excepcion=excepcion_de(uid, fecha),
                despertar=perfil["despertar_finde"] if fecha.weekday() >= 5 else perfil["despertar"], dormir=perfil["dormir"],
                animo=datos.get("animo"))


def estado_coach(uid, ahora=None):
    ahora = ahora or dt.datetime.now()
    fecha = ahora.date()
    datos = A.dia(uid, str(fecha))
    items = checklist(uid, fecha)
    plan = plan_semana(uid, lunes(fecha))
    t = ahora.strftime("%H:%M")
    ocupado = any(b["dia"] == fecha.weekday() and b["ini"] <= t < b["fin"] and b["tipo"] in ("ocupado", "evento")
                  for b in plan["fijos"])
    examen = any(e["dia"] in (fecha.weekday(), fecha.weekday() + 1) for e in plan.get("examenes", []))
    return dict(agua=datos.get("agua", 0), estudio_bloques=sum(1 for i in items if i["hecho"] and i["tipo"] in ("estudio", "repaso")),
                tareas_pend=sum(1 for i in items if not i["hecho"] and i["tipo"] in ("hogar", "cachorros", "preparacion", "rutina")),
                tareas_tot=sum(1 for i in items if i["tipo"] in ("hogar", "cachorros", "preparacion")),
                animo=datos.get("animo", 1.0), avisos=datos.get("avisos", 0), examen=int(examen),
                ult_tipo=datos.get("ult_tipo", -1), ult_hora=datos.get("ult_hora", -9),
                durmiendo=bool(datos.get("checks", {}).get("h_dormir")), excepcion=excepcion_de(uid, fecha), ocupado_ahora=ocupado)


# textos de avisos con tres tonos
TEXTOS = {
    "agua": {"suave": ["Un vaso de agua te vendria bien ahora.", "Tu cuerpo agradece un poco de agua."],
             "animado": ["Hora de hidratarse, que las ideas brillantes tambien tienen sed.", "Un vasito de agua y seguimos conquistando el dia."],
             "firme": ["Toma un vaso de agua ahora, por favor.", "Agua pendiente. Un vaso y listo."]},
    "estudio": {"suave": ["Si tienes un momento, 30 minutos de estudio te acercan a tu meta.", "Un bloque corto de estudio cuando puedas."],
                "animado": ["Media hora de estudio y Nacho te aplaude con las dos patitas.", "Tu yo del futuro ya te esta agradeciendo estos 30 minutos."],
                "firme": ["Es momento de tu bloque de estudio de 30 minutos.", "Estudio ahora. Treinta minutos con el celular lejos."]},
    "tarea": {"suave": ["Queda una tarea de hoy, cuando tengas un espacio.", "Hay algo pendiente en tu lista de hoy."],
              "animado": ["Una tarea mas y tu lista queda impecable.", "Canela supervisa: falta una tarea y te la sabes."],
              "firme": ["Tienes una tarea pendiente. Hazla ahora.", "Resuelve la tarea pendiente antes de seguir."]},
    "dormir": {"suave": ["Se acerca la hora de dormir. Ve bajando el ritmo.", "Es buen momento para preparar tu descanso."],
               "animado": ["Las estrellas ya salieron y tu cama te extrana.", "Modo descanso: manana hay mucho que conquistar."],
               "firme": ["Hora de dormir. Deja todo para manana.", "Apaga pantallas y a descansar."]},
}


def texto_aviso(accion, tono, rng=random):
    return rng.choice(TEXTOS[accion][tono])


# asistente emocional
def emoji_para(texto, s):
    t = M._norm(texto)
    if any(w in t for w in ("sueno", "dormi poco", "cansada", "cansado")):
        return "dormida" if s > -0.6 else "agotada"
    if any(w in t for w in ("ansiosa", "nervios", "estres", "estresada")):
        return "ansiosa"
    if any(w in t for w in ("enojada", "molesta", "rabia")):
        return "enojada"
    if any(w in t for w in ("preocupada", "miedo")):
        return "preocupada"
    if any(w in t for w in ("aprobe", "logre", "cumpli", "termine")):
        return "fiesta" if s > 0.4 else "fuerte"
    if s >= 0.6:
        return "radiante"
    if s >= 0.3:
        return "feliz"
    if s >= 0.1:
        return "aliviada"
    if s > -0.15:
        return "neutral"
    if s > -0.5:
        return "pensativa"
    return "llorando"


RESP = {
    "alto": ["Que alegria leer eso. Guardemos este dia como prueba de lo que eres capaz.",
             "Ese entusiasmo se contagia. Aprovechalo para el bloque de estudio de hoy.",
             "Excelente. Hoy te ganaste una pelicula sin culpa el fin de semana."],
    "medio": ["Gracias por contarme. Un dia tranquilo tambien suma.", "Anotado. Vamos paso a paso, sin prisa y sin pausa.",
              "Un dia normal bien llevado vale oro. Sigue asi."],
    "bajo": ["Lamento que el dia pese. Hoy basta con lo esencial: agua, un bloque corto y dormir temprano.",
             "Esta bien no estar al cien. Bajare la frecuencia de avisos para darte espacio.",
             "Respira. Lo que no salio hoy se reorganiza manana, para eso estoy."],
}


def responder(uid, texto):
    """Asistente emocional: NLP offline con contexto de la conversacion del dia y datos reales del dia."""
    from bloom.mineria import conversacion as CV
    hoy_ = str(hoy())
    previos = A.q("SELECT * FROM checkins WHERE usuario_id=? AND substr(fechahora,1,10)=? ORDER BY id DESC LIMIT 1", (uid, hoy_))
    ctx = dict(nombre=A.usuario(uid)["nombre"].split()[0])
    if previos:
        try:
            meta = json.loads(previos[0].get("tema") or "{}")
            ctx.update(emocion=meta.get("principal"), tema=(meta.get("temas") or [None])[0], pregunta=meta.get("pregunta"))
        except ValueError:
            pass
    res = resumen_dia(uid)
    ex = A.q("SELECT * FROM examenes WHERE usuario_id=? AND fecha>=? ORDER BY fecha LIMIT 1", (uid, hoy_))
    dd = dict(res, examen_proximo=f"{ex[0]['titulo']} el {ex[0]['fecha'][8:]}/{ex[0]['fecha'][5:7]}" if ex else None)
    r = CV.responder(texto, ctx, dd)
    datos = A.dia(uid, hoy_)
    datos["animo"] = round(max(0.0, min(2.0, 1.0 + 0.9 * r["sentimiento"])), 2)
    if r["accion"] in ("suavizar_avisos", "pausar_avisos"):
        datos["avisos_suaves"] = True
    A.guardar_dia(uid, hoy_, datos)
    rid = A.ex("INSERT INTO checkins(usuario_id, fechahora, texto, sentimiento, emoji, respuesta, emociones, tema) VALUES(?,?,?,?,?,?,?,?)",
               (uid, dt.datetime.now().isoformat(timespec="seconds"), texto, r["sentimiento"], r["emoji"], r["respuesta"],
                json.dumps(r["emociones"]), json.dumps(dict(temas=r["temas"], pregunta=r["pregunta"], principal=r["principal"], intencion=r["intencion"]))))
    return dict(id=rid, sentimiento=r["sentimiento"], emoji=r["emoji"], respuesta=r["respuesta"], animo=datos["animo"],
                emociones=r["emociones"], temas=r["temas"], intencion=r["intencion"], banda="alto" if r["sentimiento"] > .25 else "bajo" if r["sentimiento"] < -.15 else "medio")


def resumen_emociones(uid, dias=30):
    desde = str(hoy() - dt.timedelta(days=dias))
    tot, temas_ = {}, {}
    for c in A.q("SELECT emociones, tema FROM checkins WHERE usuario_id=? AND fechahora>=?", (uid, desde)):
        for k, v in json.loads(c.get("emociones") or "{}").items():
            tot[k] = round(tot.get(k, 0) + v, 2)
        for t in json.loads(c.get("tema") or "{}").get("temas", []):
            temas_[t] = temas_.get(t, 0) + 1
    return dict(emociones=tot, temas=temas_)


def historial_previo():
    """Una sola vez para la usuaria local: registra el 28 y 29 de noviembre de 2026 para que Progreso no empiece vacio.
    El 29 fue domingo todo el dia en la iglesia, como ella conto. El 28 es un sabado tipico simulado y queda marcado asi,
    para que lo edite en Progreso con lo que de verdad hizo."""
    loc = rutas.RAIZ / "config" / "usuario_local.json"
    if not loc.exists():
        return
    usuario = json.loads(loc.read_text(encoding="utf-8")).get("usuario")
    u = A.q("SELECT id FROM usuarios WHERE usuario=?", (usuario,), uno=True)
    if not u:
        return
    uid = u["id"]
    aj = A.usuario(uid)["ajustes"]
    if aj.get("historial_previo"):
        return
    for fecha, nota in ((dt.date(2026, 11, 28), "Sabado tipico simulado. Editalo con lo que hiciste."),
                        (dt.date(2026, 11, 29), "Todo el dia en la iglesia.")):
        if A.dia(uid, str(fecha)).get("checks"):
            continue
        items = checklist(uid, fecha)
        checks = {}
        if fecha.day == 28:
            for it in items:
                if it["tipo"] in ("rutina", "habito") or (it["tipo"] in ("gym", "hogar")) or (it["tipo"] == "estudio" and sum(1 for k in checks if k.startswith("p_estudio")) < 2):
                    checks[it["id"]] = True
            datos = dict(checks=checks, agua=6, animo=1.3, nota=nota, simulado=True, registrado_despues=True)
        else:
            for it in items:
                if it["tipo"] == "rutina":
                    checks[it["id"]] = True
            datos = dict(checks=checks, agua=5, animo=1.4, nota=nota, registrado_despues=True,
                         excepcion=dict(causa="Iglesia todo el dia", efecto="pausa"))
        A.guardar_dia(uid, str(fecha), datos)
        resumen_dia(uid, fecha)
    aj["historial_previo"] = True
    A.guardar_json(uid, "ajustes", aj)


def dias_registrados(uid, n=21):
    out = []
    for i in range(1, n + 1):
        f = hoy() - dt.timedelta(days=i)
        d = A.dia(uid, str(f))
        out.append(dict(fecha=str(f), dia=DIAS[f.weekday()], puntos=d.get("puntos"), agua=d.get("agua"), registrado=bool(d.get("checks") or d.get("agua")),
                        excepcion=(d.get("excepcion") or {}).get("causa") if isinstance(d.get("excepcion"), dict) else d.get("excepcion"),
                        nota=d.get("nota"), simulado=d.get("simulado", False)))
    return out


# progreso
def progreso(uid, dias=60):
    fin = hoy()
    ini = fin - dt.timedelta(days=dias - 1)
    serie = {d["fecha"]: d for d in A.dias_rango(uid, str(ini), str(fin))}
    filas = []
    for i in range(dias):
        f = str(ini + dt.timedelta(days=i))
        d = serie.get(f, {})
        filas.append(dict(fecha=f, puntos=d.get("puntos", 0), agua=d.get("agua", 0), estudio=d.get("estudio", 0),
                          tareas=d.get("tareas", 0), sueno=d.get("sueno", 0), animo=d.get("animo"), ignorados=d.get("ignorados", 0),
                          avisos=d.get("avisos", 0), excepcion=d.get("excepcion"), registrado=bool(d)))
    reg = [x for x in filas if x["registrado"] and not x["excepcion"]]
    anom = M.anomalias([dict(x, animo=x["animo"] or 1) for x in reg]) if len(reg) >= 5 else {}
    for x in filas:
        x["atipico"] = anom.get(x["fecha"], 0)
    puntos = [x["puntos"] for x in reg]
    perfil = perfil_usuario(uid)
    rec = []
    if len(reg) >= 5:
        ult = reg[-14:]
        if sum(x["agua"] >= perfil["agua_meta_vasos"] for x in ult) < len(ult) / 2:
            rec.append(dict(area="Agua", texto="Llegaste a la meta de agua menos de la mitad de los dias recientes. Prueba dejar una botella a la vista."))
        if sum(x["estudio"] >= perfil["estudio_meta_min"] for x in ult) < len(ult) / 2:
            rec.append(dict(area="Estudio", texto="El estudio diario quedo corto varios dias. Los bloques de la manana suelen cumplirse mejor."))
        if sum(x["sueno"] for x in ult) < len(ult) / 2:
            rec.append(dict(area="Sueno", texto="Dormiste tarde varias noches. Activa el modo descanso desde las 21:30."))
    # finanzas por semana para graficos cruzados
    sem = {}
    for x in reg:
        k = str(lunes(dt.date.fromisoformat(x["fecha"])))
        s = sem.setdefault(k, dict(semana=k, puntos=0, estudio=0, agua=0, dias=0))
        s["puntos"] += x["puntos"]
        s["estudio"] += x["estudio"]
        s["agua"] += x["agua"]
        s["dias"] += 1
    checkins = A.q("SELECT fechahora, sentimiento, emoji FROM checkins WHERE usuario_id=? ORDER BY id DESC LIMIT 60", (uid,))
    return dict(dias=filas, pronostico=M.pronostico(puntos, 7) if puntos else [], recomendaciones=rec, semanas=list(sem.values()),
                total_puntos=sum(puntos), checkins=checkins[::-1], anteriores=dias_registrados(uid), emociones=resumen_emociones(uid))


# finanzas
def finanzas(uid, mes=None):
    mes = mes or hoy().strftime("%Y-%m")
    movs = A.q("SELECT * FROM finanzas WHERE usuario_id=? AND substr(fecha,1,7)=? ORDER BY fecha DESC, id DESC", (uid, mes))
    aj = A.usuario(uid)["ajustes"].get("finanzas", {})
    lun = str(lunes())
    sem_g = sum(m["monto"] for m in A.q("SELECT monto FROM finanzas WHERE usuario_id=? AND tipo='gasto' AND fecha>=?", (uid, lun)))
    ing = sum(m["monto"] for m in movs if m["tipo"] == "ingreso")
    gas = sum(m["monto"] for m in movs if m["tipo"] == "gasto")
    por_cat, por_fuente, por_dia = {}, {}, {}
    for m in movs:
        if m["tipo"] == "gasto":
            por_cat[m["categoria"]] = por_cat.get(m["categoria"], 0) + m["monto"]
            por_dia[m["fecha"]] = por_dia.get(m["fecha"], 0) + m["monto"]
        else:
            por_fuente[m["categoria"]] = por_fuente.get(m["categoria"], 0) + m["monto"]
    umb_s, umb_m = aj.get("umbral_semanal", 300), aj.get("umbral_mensual", 1200)
    alertas = []
    if sem_g > umb_s:
        alertas.append(f"Los gastos de esta semana suman Bs {sem_g:.0f} y superan tu limite de Bs {umb_s:.0f}.")
    if gas > umb_m:
        alertas.append(f"Los gastos del mes suman Bs {gas:.0f} y superan tu limite de Bs {umb_m:.0f}.")
    meses = A.q("SELECT substr(fecha,1,7) mes, tipo, SUM(monto) total FROM finanzas WHERE usuario_id=? GROUP BY mes, tipo ORDER BY mes", (uid,))
    return dict(mes=mes, movimientos=movs, ingresos=ing, gastos=gas, saldo=ing - gas, gasto_semana=sem_g, por_categoria=por_cat,
                por_fuente=por_fuente, por_dia=por_dia, alertas=alertas, historial=meses,
                config=dict(umbral_semanal=umb_s, umbral_mensual=umb_m,
                            fuentes=aj.get("fuentes", ["Pasantia", "Trabajo", "Familia", "Otros"]),
                            categorias=aj.get("categorias", ["Transporte", "Comida", "Universidad", "Cachorros", "Cuidado personal",
                                                             "Salidas", "Ropa", "Iglesia", "Otros"])))
