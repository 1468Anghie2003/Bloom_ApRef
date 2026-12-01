"""Servidor local de Bloom. Corre en http://127.0.0.1:5173 sin internet.

Arranque normal: el acceso directo de Inicio de Windows ejecuta iniciar_bloom.vbs, que abre este
servidor en segundo plano con pythonw. La ventana de la app se abre con abrir_bloom.vbs.
"""
import datetime as dt
import json
import logging
import os
import random
import sys
import time
from functools import wraps
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))

from flask import Flask, Response, abort, jsonify, request, send_from_directory  # noqa: E402

import almacen as A  # noqa: E402
import avisos as AV  # noqa: E402
import logica as L  # noqa: E402
from bloom import rutas  # noqa: E402
from bloom.academico import combinador as CB  # noqa: E402
from bloom.academico import horarios as HR  # noqa: E402
from bloom.academico import malla as ML  # noqa: E402
from bloom.academico import record as RC  # noqa: E402

(AQUI / "datos").mkdir(exist_ok=True)
logging.basicConfig(filename=AQUI / "datos" / "registro.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
WEB = AQUI / "web"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024


def ok(**k):
    return jsonify(dict(ok=True, **k))


def error(msg, code=400):
    return jsonify(dict(ok=False, error=msg)), code


def privado(f):
    @wraps(f)
    def w(*a, **k):
        uid = A.sesion(request.headers.get("X-Token"))
        if not uid:
            return error("sesion", 401)
        request.uid = uid
        return f(*a, **k)
    return w


@app.after_request
def cabeceras(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "SAMEORIGIN"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-store" if request.path.startswith("/api") else "max-age=600"
    return r


# paginas
@app.get("/")
def inicio():
    return send_from_directory(WEB, "index.html")


@app.get("/coach")
def pag_coach():
    return send_from_directory(WEB, "coach.html")


@app.get("/proceso")
def pag_proceso():
    return send_from_directory(WEB, "proceso.html")


@app.get("/web/<path:p>")
def estaticos(p):
    return send_from_directory(WEB, p)


@app.get("/audio/<path:p>")
def audio(p):
    return send_from_directory(rutas.AUDIOS, p)


@app.get("/salidas/<path:p>")
def salidas(p):
    return send_from_directory(rutas.SALIDAS, p)


# acceso
@app.get("/api/inicio")
def api_inicio():
    us = A.q("SELECT id, nombre, usuario FROM usuarios ORDER BY id")
    return ok(usuarios=us, menciones=ML.menciones(), activo=A.activo())


@app.post("/api/registro")
def api_registro():
    d = request.get_json(force=True)
    nombre, usuario, clave = (d.get("nombre") or "").strip(), (d.get("usuario") or "").strip().lower(), d.get("clave") or ""
    if not nombre or not usuario or len(clave) < 6:
        return error("Completa nombre, usuario y una contrasena de al menos 6 caracteres.")
    if A.q("SELECT id FROM usuarios WHERE usuario=?", (usuario,), uno=True):
        return error("Ese usuario ya existe.")
    ajustes = dict(paleta=d.get("paleta", "rosa"), modo=d.get("modo", "claro"), bloqueo_min=10, pasantia=True,
                   mascota_personal=d.get("mascota_personal") or dict(nombre="Canela", raza="cocker"),
                   mascota_academica=d.get("mascota_academica") or dict(nombre="Nacho", raza="caniche"))
    uid = A.crear_usuario(usuario, nombre, clave, d.get("mencion", "ia_ciencia_datos"), ajustes,
                          dict(aprobadas=[], en_curso=[], prioridades=[], docentes_favoritos=[], simuladas=[]))
    A.activo(uid)
    return ok(token=A.nueva_sesion(uid), uid=uid)


@app.post("/api/login")
def api_login():
    d = request.get_json(force=True)
    uid = int(d.get("uid") or 0)
    f = A.FALLOS.get(uid, [0, 0])
    if f[0] >= 5 and time.time() - f[1] < 60:
        return error(f"Demasiados intentos. Espera {int(60 - (time.time() - f[1]))} segundos.", 429)
    if not A.verificar(uid, d.get("clave", "")):
        A.FALLOS[uid] = [f[0] + 1, time.time()]
        return error("Contrasena incorrecta.", 401)
    A.FALLOS.pop(uid, None)
    A.activo(uid)
    return ok(token=A.nueva_sesion(uid), uid=uid)


@app.post("/api/desbloquear")
@privado
def api_desbloquear():
    if A.verificar(request.uid, request.get_json(force=True).get("clave", "")):
        return ok()
    return error("Contrasena incorrecta.", 401)


@app.post("/api/salir")
def api_salir():
    A.SESIONES.pop(request.headers.get("X-Token", ""), None)
    return ok()


@app.post("/api/clave")
@privado
def api_clave():
    d = request.get_json(force=True)
    if not A.verificar(request.uid, d.get("actual", "")):
        return error("La contrasena actual no coincide.", 401)
    if len(d.get("nueva", "")) < 6:
        return error("La nueva contrasena debe tener al menos 6 caracteres.")
    A.cambiar_clave(request.uid, d["nueva"])
    return ok()


@app.get("/api/yo")
@privado
def api_yo():
    u = A.usuario(request.uid)
    return ok(usuario=u)


@app.post("/api/ajustes")
@privado
def api_ajustes():
    u = A.usuario(request.uid)
    d = request.get_json(force=True)
    permitidos = {"paleta", "modo", "bloqueo_min", "pasantia", "despertar", "despertar_finde", "dormir", "agua_meta_vasos",
                  "estudio_meta_min", "max_avisos_dia", "avisos", "alarma_manana", "sonidos", "mascota_personal",
                  "mascota_academica", "ducha_ref", "fuente", "tamano", "no_molestar_dormida", "silencio_en_clases", "sonido_avisos",
                  "aviso_dormir_min", "flex_gym_dias", "estudio_veces", "ducha_cada", "explorar", "tono_fijo", "animaciones", "mascota_animo",
                  "volumen", "checkin_hora"}
    aj = u["ajustes"]
    for k, v in d.items():
        if k in permitidos:
            aj[k] = v
    if "nombre" in d and d["nombre"].strip():
        A.ex("UPDATE usuarios SET nombre=? WHERE id=?", (d["nombre"].strip(), request.uid))
    if "mencion" in d:
        A.ex("UPDATE usuarios SET mencion=? WHERE id=?", (d["mencion"], request.uid))
    A.guardar_json(request.uid, "ajustes", aj)
    if {"pasantia", "despertar", "despertar_finde", "dormir", "agua_meta_vasos", "estudio_meta_min", "max_avisos_dia", "flex_gym_dias", "estudio_veces"} & set(d):
        L.invalidar(request.uid)
    return ok(ajustes=aj)


@app.post("/api/latido")
@privado
def api_latido():
    AV.LATIDO["t"] = time.time()
    return ok(avisos=AV.tomar_cola(request.uid))


# area personal
@app.get("/api/hoy")
@privado
def api_hoy():
    f = request.args.get("fecha")
    return ok(**L.resumen_dia(request.uid, dt.date.fromisoformat(f) if f else None))


@app.post("/api/check")
@privado
def api_check():
    d = request.get_json(force=True)
    fecha = d.get("fecha") or str(L.hoy())
    datos = A.dia(request.uid, fecha)
    checks = datos.setdefault("checks", {})
    nuevo = bool(d.get("hecho"))
    antes = bool(checks.get(d["id"]))
    checks[d["id"]] = nuevo
    A.guardar_dia(request.uid, fecha, datos)
    aprendio = None
    if nuevo != antes and d["id"].startswith("p_") and d.get("s") is not None:
        aprendio = L.planificador(request.uid).aprender(int(d["s"]), int(d["a"]), d.get("tipo", "estudio"), nuevo)
    return ok(dia=L.resumen_dia(request.uid, dt.date.fromisoformat(fecha)), aprendio=aprendio)


@app.post("/api/dia_pasado")
@privado
def api_dia_pasado():
    """Registrar despues un dia en que no se uso la app: lo que se hizo, el agua, el animo y si fue un dia especial."""
    d = request.get_json(force=True)
    fecha = dt.date.fromisoformat(d["fecha"])
    if fecha > L.hoy():
        return error("Solo se pueden registrar dias que ya pasaron.")
    datos = A.dia(request.uid, str(fecha))
    datos["checks"] = {k: bool(v) for k, v in (d.get("checks") or {}).items()}
    datos["agua"] = max(0, min(20, int(d.get("agua", 0))))
    if d.get("animo") is not None:
        datos["animo"] = float(d["animo"])
    datos["excepcion"] = dict(causa=d["causa"], efecto="pausa") if d.get("causa") else None
    datos["nota"] = (d.get("nota") or "")[:300]
    datos["registrado_despues"] = True
    A.guardar_dia(request.uid, str(fecha), datos)
    return ok(dia=L.resumen_dia(request.uid, fecha))


@app.post("/api/agua")
@privado
def api_agua():
    d = request.get_json(force=True)
    fecha = str(L.hoy())
    datos = A.dia(request.uid, fecha)
    datos["agua"] = max(0, min(20, datos.get("agua", 0) + int(d.get("delta", 1))))
    A.guardar_dia(request.uid, fecha, datos)
    return ok(dia=L.resumen_dia(request.uid))


@app.post("/api/excepcion")
@privado
def api_excepcion():
    d = request.get_json(force=True)
    fecha = d.get("fecha") or str(L.hoy())
    datos = A.dia(request.uid, fecha)
    datos["excepcion"] = d.get("tipo")
    A.guardar_dia(request.uid, fecha, datos)
    return ok(dia=L.resumen_dia(request.uid))


@app.route("/api/excepciones", methods=["GET", "POST"])
@privado
def api_excepciones():
    """Dias sin metas por cualquier causa: una vez, un rango de fechas o repetida ciertos dias de la semana."""
    if request.method == "POST":
        d = request.get_json(force=True)
        causa = (d.get("causa") or "").strip()[:60]
        if not causa:
            return error("Escribe la causa.")
        A.ex("INSERT INTO excepciones(usuario_id, causa, desde, hasta, dias, efecto, nota) VALUES(?,?,?,?,?,?,?)",
             (request.uid, causa, d.get("desde") or str(L.hoy()), d.get("hasta") or None, json.dumps(d.get("dias") or []),
              d.get("efecto", "pausa"), (d.get("nota") or "")[:200]))
        aj = A.usuario(request.uid)["ajustes"]
        causas = aj.get("causas", ["Viaje", "Enfermedad", "Iglesia todo el dia", "Evento familiar", "Examenes"])
        if causa not in causas:
            causas.append(causa)
            aj["causas"] = causas
            A.guardar_json(request.uid, "ajustes", aj)
        L.invalidar(request.uid)
    filas = A.q("SELECT * FROM excepciones WHERE usuario_id=? ORDER BY desde DESC", (request.uid,))
    for f in filas:
        f["dias"] = json.loads(f["dias"] or "[]")
    aj = A.usuario(request.uid)["ajustes"]
    return ok(excepciones=filas, causas=aj.get("causas", ["Viaje", "Enfermedad", "Iglesia todo el dia", "Evento familiar", "Examenes"]),
              hoy=L.excepcion_de(request.uid, L.hoy()))


@app.delete("/api/excepciones/<int:i>")
@privado
def api_excepcion_borrar(i):
    A.ex("DELETE FROM excepciones WHERE id=? AND usuario_id=?", (i, request.uid))
    L.invalidar(request.uid)
    return ok()


@app.route("/api/actividades", methods=["GET", "POST"])
@privado
def api_actividades():
    """Actividades fijas con fechas: clases, pasantia, trabajo, ingles, iglesia o cualquier otra. Se agregan, editan,
    terminan o reanudan sin perder el historial."""
    if request.method == "POST":
        d = request.get_json(force=True)
        campos = dict(titulo=(d.get("titulo") or "").strip()[:80], categoria=d.get("categoria", "evento"), tipo=d.get("tipo", "ocupado"),
                      dias=json.dumps(sorted({int(x) for x in d.get("dias", [])})), ini=d.get("ini"), fin=d.get("fin"),
                      desde=d.get("desde") or None, hasta=d.get("hasta") or None, activo=int(d.get("activo", 1)),
                      aula=d.get("aula") or None, silencio=int(bool(d.get("silencio"))), negociable=int(d.get("negociable", 1)))
        if not campos["titulo"] or not campos["ini"] or not campos["fin"] or campos["ini"] >= campos["fin"] or campos["dias"] == "[]":
            return error("Falta el nombre, los dias o un horario valido.")
        if d.get("id"):
            A.ex(f"UPDATE actividades SET {', '.join(k + '=?' for k in campos)} WHERE id=? AND usuario_id=?", (*campos.values(), d["id"], request.uid))
        else:
            A.ex(f"INSERT INTO actividades(usuario_id, origen, {', '.join(campos)}) VALUES(?,?,{','.join('?' * len(campos))})",
                 (request.uid, "propia", *campos.values()))
        L.invalidar(request.uid)
    L.perfil_usuario(request.uid)
    acts = L.actividades(request.uid)
    hoy = L.hoy()
    for a in acts:
        a["vigente"] = L.vigente(a, hoy)
        a["estado"] = "vigente" if a["vigente"] else ("pausada" if not a["activo"] else "terminada" if a["hasta"] and a["hasta"] < str(hoy) else "programada")
    return ok(actividades=acts)


@app.post("/api/actividades/<int:i>/<accion>")
@privado
def api_actividad_accion(i, accion):
    hoy = L.hoy()
    if accion == "terminar":
        A.ex("UPDATE actividades SET hasta=? WHERE id=? AND usuario_id=?", (str(hoy - dt.timedelta(days=1)), i, request.uid))
    elif accion == "reanudar":
        A.ex("UPDATE actividades SET hasta=NULL, activo=1, desde=COALESCE(desde, ?) WHERE id=? AND usuario_id=?", (str(hoy), i, request.uid))
    elif accion == "pausar":
        A.ex("UPDATE actividades SET activo=0 WHERE id=? AND usuario_id=?", (i, request.uid))
    elif accion == "borrar":
        A.ex("DELETE FROM actividades WHERE id=? AND usuario_id=?", (i, request.uid))
    else:
        return error("Accion desconocida.")
    L.invalidar(request.uid)
    return ok()


@app.post("/api/mi_horario")
@privado
def api_mi_horario():
    """Guarda la combinacion elegida como clases del semestre y retira el bloque general de clases en esas fechas."""
    d = request.get_json(force=True)
    desde, hasta = d.get("desde") or str(L.hoy()), d.get("hasta")
    dia_idx = {"LUNES": 0, "MARTES": 1, "MIERCOLES": 2, "JUEVES": 3, "VIERNES": 4, "SABADO": 5}
    grupos = {}
    for s_ in d.get("sesiones", []):
        k = (s_["sigla"], s_["paralelo"], s_.get("materia", ""), s_["ini"], s_["fin"], s_.get("aula", ""))
        grupos.setdefault(k, set()).add(dia_idx.get(s_["dia"], 0))
    if not grupos:
        return error("La combinacion no tiene clases.")
    antes = str(dt.date.fromisoformat(desde) - dt.timedelta(days=1))
    for a in L.actividades(request.uid):
        if a["categoria"] == "universidad" and (not a["hasta"] or a["hasta"] >= desde):
            A.ex("UPDATE actividades SET hasta=? WHERE id=?", (antes, a["id"]))
    for (sig, par, mat, ini, fin, aula), dias in grupos.items():
        A.ex("INSERT INTO actividades(usuario_id, titulo, categoria, tipo, dias, ini, fin, desde, hasta, origen, aula, silencio, negociable) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (request.uid, f"{sig} {par} {_titulo_materia(mat)}".strip(), "universidad", "ocupado", json.dumps(sorted(dias)), ini, fin, desde, hasta,
              "horario", aula, 1, 0))
    L.invalidar(request.uid)
    return ok(clases=sum(len(v) for v in grupos.values()))


def _titulo_materia(m):
    romanos = {"I", "II", "III", "IV", "V", "VI"}
    return " ".join(w if w.upper() in romanos else w.capitalize() if i == 0 else w.lower() for i, w in enumerate((m or "").split()))


@app.get("/api/clases_proximas")
@privado
def api_clases_proximas():
    """Proximas sesiones de una materia segun el horario guardado, para programar examenes con su fecha y hora."""
    sig = request.args.get("sigla", "")
    hoy = L.hoy()
    out = []
    for a in L.actividades(request.uid):
        if a["categoria"] != "universidad" or (sig and not a["titulo"].startswith(sig)):
            continue
        for k in range(0, 60):
            f = hoy + dt.timedelta(days=k)
            if f.weekday() in a["dias"] and L.vigente(a, f):
                out.append(dict(fecha=str(f), ini=a["ini"], fin=a["fin"], titulo=a["titulo"], aula=a.get("aula")))
    out.sort(key=lambda x: (x["fecha"], x["ini"]))
    materias = sorted({a["titulo"] for a in L.actividades(request.uid) if a["categoria"] == "universidad" and L.vigente(a, hoy)})
    return ok(sesiones=out[:12], materias=materias)


@app.route("/api/habitos", methods=["GET", "POST"])
@privado
def api_habitos():
    if request.method == "POST":
        d = request.get_json(force=True)
        A.ex("INSERT INTO habitos(usuario_id, titulo, puntos, dias, categoria) VALUES(?,?,?,?,?)",
             (request.uid, d["titulo"][:80], int(d.get("puntos", 5)), json.dumps(d.get("dias", [])), d.get("categoria", "personal")))
    return ok(habitos=A.q("SELECT * FROM habitos WHERE usuario_id=? AND activo=1", (request.uid,)))


@app.delete("/api/habitos/<int:i>")
@privado
def api_habito_borrar(i):
    A.ex("UPDATE habitos SET activo=0 WHERE id=? AND usuario_id=?", (i, request.uid))
    return ok()


# semana
@app.get("/api/semana")
@privado
def api_semana():
    lun = request.args.get("lunes")
    plan = L.plan_semana(request.uid, dt.date.fromisoformat(lun) if lun else None)
    return ok(plan=plan, eventos=A.q("SELECT * FROM eventos WHERE usuario_id=? ORDER BY fecha, ini", (request.uid,)),
              quitados=A.q("SELECT * FROM quitados WHERE usuario_id=?", (request.uid,)),
              examenes=A.q("SELECT * FROM examenes WHERE usuario_id=? ORDER BY fecha", (request.uid,)),
              pasantia=A.usuario(request.uid)["ajustes"].get("pasantia", True))


@app.post("/api/semana/reorganizar")
@privado
def api_reorganizar():
    L.invalidar(request.uid)
    return ok(plan=L.plan_semana(request.uid, forzar=True))


@app.post("/api/evento")
@privado
def api_evento():
    d = request.get_json(force=True)
    if d.get("ini", "") >= d.get("fin", ""):
        return error("La hora de fin debe ser posterior al inicio.")
    A.ex("INSERT INTO eventos(usuario_id, fecha, ini, fin, titulo, categoria) VALUES(?,?,?,?,?,?)",
         (request.uid, d["fecha"], d["ini"], d["fin"], d.get("titulo", "Evento")[:60], d.get("categoria", "evento")))
    L.invalidar(request.uid)
    return ok(plan=L.plan_semana(request.uid, L.lunes(dt.date.fromisoformat(d["fecha"])), forzar=True))


@app.delete("/api/evento/<int:i>")
@privado
def api_evento_borrar(i):
    A.ex("DELETE FROM eventos WHERE id=? AND usuario_id=?", (i, request.uid))
    L.invalidar(request.uid)
    return ok()


@app.post("/api/quitar")
@privado
def api_quitar():
    d = request.get_json(force=True)
    fecha = d.get("fecha") if d.get("alcance") == "hoy" else None
    if d.get("alcance") == "hoy" and not fecha:
        fecha = str(L.hoy())
    bloque = d["bloque"]
    A.ex("INSERT INTO quitados(usuario_id, bloque, fecha) VALUES(?,?,?)", (request.uid, bloque, fecha))
    L.invalidar(request.uid)
    return ok(plan=L.plan_semana(request.uid, forzar=True))


@app.delete("/api/quitar/<int:i>")
@privado
def api_restaurar(i):
    A.ex("DELETE FROM quitados WHERE id=? AND usuario_id=?", (i, request.uid))
    L.invalidar(request.uid)
    return ok()


@app.post("/api/examen")
@privado
def api_examen():
    d = request.get_json(force=True)
    A.ex("INSERT INTO examenes(usuario_id, fecha, titulo) VALUES(?,?,?)", (request.uid, d["fecha"], d.get("titulo", "Examen")[:60]))
    L.invalidar(request.uid)
    return ok()


@app.delete("/api/examen/<int:i>")
@privado
def api_examen_borrar(i):
    A.ex("DELETE FROM examenes WHERE id=? AND usuario_id=?", (i, request.uid))
    L.invalidar(request.uid)
    return ok()


# coach
@app.post("/api/aviso/<int:i>")
@privado
def api_aviso(i):
    r = AV.responder(i, request.get_json(force=True).get("resultado", "cumplido"))
    return ok(aprendio=r, dia=L.resumen_dia(request.uid))


@app.get("/r/<int:i>/<secreto>/<resultado>")
def api_aviso_externo(i, secreto, resultado):
    """Botones de la notificacion de Windows. Protegido con un secreto de un solo aviso."""
    av = A.q("SELECT secreto FROM avisos WHERE id=?", (i,), uno=True)
    if not av or av["secreto"] != secreto or resultado not in ("cumplido", "mas_tarde"):
        abort(404)
    AV.responder(i, resultado)
    txt = "Registrado. Bien hecho." if resultado == "cumplido" else "Te lo recuerdo en 20 minutos."
    return (f"<html><body style='font-family:Georgia;background:#FBF7F2;color:#7A1F3D;display:grid;place-items:center;height:90vh'>"
            f"<h2>{txt}</h2><script>setTimeout(()=>window.close(),1600)</script></body></html>")


@app.get("/api/coach")
@privado
def api_coach():
    ahora = dt.datetime.now()
    est = L.estado_coach(request.uid, ahora)
    co = L.coach(request.uid)
    from bloom.rl import coach as C
    caps = co.caps[ahora.weekday()]
    hora = max(6, min(22, ahora.hour + (1 if ahora.minute > 5 else 0)))
    while hora < 22 and caps[min(C.NH - 1, hora - C.H0)] == 0 and hora < 21:
        hora += 1
    est_h = dict(est, ocupado_ahora=False) if hora != ahora.hour else est
    dec = co.decidir(ahora.weekday(), hora, est_h, explorar=0)
    dec["hora"] = f"{hora:02d}:05"
    av = A.q("SELECT id, fechahora, accion, tono, texto, resultado FROM avisos WHERE usuario_id=? ORDER BY id DESC LIMIT 40", (request.uid,))
    # lo que elegiria hora por hora hoy si el estado se mantuviera
    dia = []
    for h in range(6, 23):
        x = co.decidir(ahora.weekday(), h, dict(est, ocupado_ahora=False), explorar=0)
        dia.append(dict(hora=h, accion=x["accion"], libre=caps[min(C.NH - 1, h - C.H0)] > 0, q=max((v for k, v in x["q"].items()), default=0)))
    todos = A.q("SELECT fechahora, accion, tono, resultado FROM avisos WHERE usuario_id=? AND resultado IS NOT NULL", (request.uid,))
    por_hora = {}
    for a in todos:
        hh = int(a["fechahora"][11:13])
        c = por_hora.setdefault(hh, dict(cumplido=0, mas_tarde=0, ignorado=0))
        c[a["resultado"]] = c.get(a["resultado"], 0) + 1
    modo = L.modo_aviso(request.uid, ahora)
    act = L.actividad_ahora(request.uid, ahora)
    return ok(decision=dec, estado=est, avisos=av, tonos=co.tonos, dia=dia, por_hora=por_hora, aprendidas=len(todos), modo=modo,
              actividad=act["titulo"] if act else None, ajustes=dict(explorar=A.usuario(request.uid)["ajustes"].get("explorar", 0.05)))


@app.post("/api/coach/simular")
@privado
def api_coach_simular():
    """Que haria el agente en un estado inventado: sirve para entender la tabla Q sin esperar a que pase."""
    d = request.get_json(force=True)
    ahora = dt.datetime.now()
    est = dict(L.estado_coach(request.uid, ahora), ocupado_ahora=bool(d.get("ocupado")))
    for k in ("agua", "estudio_bloques", "tareas_pend", "avisos", "examen"):
        if k in d:
            est[k] = int(d[k])
    if "animo" in d:
        est["animo"] = float(d["animo"])
    dia = int(d.get("dia", ahora.weekday()))
    dec = L.coach(request.uid).decidir(dia, int(d.get("hora", ahora.hour)), est, explorar=0)
    return ok(decision=dec)


@app.post("/api/coach/probar")
@privado
def api_coach_probar():
    """Envia un aviso de prueba ahora mismo con la decision del agente."""
    AV.LATIDO["t"] = time.time()
    dec = AV.Reloj().lanzar(request.uid, dt.datetime.now())
    return ok(decision=dec)


# asistente emocional
@app.route("/api/checkin", methods=["GET", "POST"])
@privado
def api_checkin():
    if request.method == "POST":
        t = (request.get_json(force=True).get("texto") or "").strip()[:600]
        if not t:
            return error("Escribe como te sientes.")
        return ok(**L.responder(request.uid, t))
    return ok(checkins=A.q("SELECT * FROM checkins WHERE usuario_id=? ORDER BY id DESC LIMIT 50", (request.uid,)), resumen=L.resumen_emociones(request.uid))


@app.get("/api/progreso")
@privado
def api_progreso():
    return ok(**L.progreso(request.uid, int(request.args.get("dias", 60))))


# finanzas
@app.get("/api/finanzas")
@privado
def api_finanzas():
    return ok(**L.finanzas(request.uid, request.args.get("mes")))


@app.post("/api/finanzas")
@privado
def api_finanzas_nuevo():
    d = request.get_json(force=True)
    try:
        monto = round(float(d["monto"]), 2)
    except (KeyError, ValueError):
        return error("Monto invalido.")
    if monto <= 0 or d.get("tipo") not in ("ingreso", "gasto"):
        return error("Revisa el tipo y el monto.")
    A.ex("INSERT INTO finanzas(usuario_id, fecha, tipo, categoria, monto, nota) VALUES(?,?,?,?,?,?)",
         (request.uid, d.get("fecha") or str(L.hoy()), d["tipo"], d.get("categoria", "Otros")[:40], monto, (d.get("nota") or "")[:120]))
    return ok(**L.finanzas(request.uid))


@app.delete("/api/finanzas/<int:i>")
@privado
def api_finanzas_borrar(i):
    A.ex("DELETE FROM finanzas WHERE id=? AND usuario_id=?", (i, request.uid))
    return ok()


@app.post("/api/finanzas/config")
@privado
def api_finanzas_config():
    u = A.usuario(request.uid)
    d = request.get_json(force=True)
    fin = u["ajustes"].get("finanzas", {})
    for k in ("umbral_semanal", "umbral_mensual", "fuentes", "categorias"):
        if k in d:
            fin[k] = d[k]
    u["ajustes"]["finanzas"] = fin
    A.guardar_json(request.uid, "ajustes", u["ajustes"])
    return ok(**L.finanzas(request.uid))


# area academica
def _malla_usuario(uid):
    u = A.usuario(uid)
    return ML.cargar(u["mencion"] or "ia_ciencia_datos"), u["academico"]


@app.get("/api/malla")
@privado
def api_malla():
    m, ac = _malla_usuario(request.uid)
    sim = [s for s in request.args.get("simuladas", "").split(",") if s]
    suponer = request.args.get("suponer", "1") == "1"
    est = ML.estado(m, ac.get("aprobadas", []), ac.get("en_curso", []), sim, suponer_en_curso=suponer)
    rec, _ = ML.recomendar(m, ac.get("aprobadas", []), ac.get("en_curso", []), ac.get("prioridades", []), n=8)
    ruta = ML.ruta_minima(m, ac.get("aprobadas", []), ac.get("en_curso", []), ac.get("por_semestre", 6))
    return ok(malla=dict(nombre=m["nombre"], verificada=m.get("verificada"), nota=m.get("nota"), titulo_intermedio=m.get("titulo_intermedio")),
              estado=est, recomendadas=rec, ruta=ruta, academico=ac)


@app.post("/api/academico")
@privado
def api_academico():
    u = A.usuario(request.uid)
    ac = u["academico"]
    d = request.get_json(force=True)
    for k in ("aprobadas", "en_curso", "prioridades", "docentes_favoritos", "por_semestre"):
        if k in d:
            ac[k] = d[k]
    A.guardar_json(request.uid, "academico", ac)
    return ok(academico=ac)


@app.post("/api/record")
@privado
def api_record():
    f = request.files.get("archivo")
    if not f or not f.filename.lower().endswith(".pdf"):
        return error("Sube el record academico en PDF.")
    ruta = A.carpeta(request.uid) / "documentos" / "record.pdf"
    f.save(ruta)
    try:
        r = RC.leer(ruta)
    except Exception as e:  # noqa: BLE001
        return error(f"No pude leer el PDF: {e}")
    u = A.usuario(request.uid)
    ac = u["academico"]
    ac["aprobadas"] = r["aprobadas"]
    ac["promedio"] = r.get("promedio")
    A.guardar_json(request.uid, "academico", ac)
    return ok(record=dict(aprobadas=r["aprobadas"], promedio=r.get("promedio"), materias=len(r.get("materias", []))))


def _ofertas(uid):
    lst = []
    for p in sorted((rutas.DATOS_FUENTE / "ofertas").glob("oferta_*.json")):
        lst.append(dict(id=p.stem, origen="proyecto", ruta=p))
    for p in sorted((A.carpeta(uid) / "documentos").glob("oferta_*.json")):
        lst.append(dict(id=p.stem, origen="subida", ruta=p))
    return lst


@app.get("/api/ofertas")
@privado
def api_ofertas():
    return ok(ofertas=[dict(id=o["id"], origen=o["origen"]) for o in _ofertas(request.uid)])


@app.get("/api/oferta/<oid>")
@privado
def api_oferta(oid):
    o = next((x for x in _ofertas(request.uid) if x["id"] == oid), None)
    if not o:
        return error("No existe esa oferta.", 404)
    data = json.loads(o["ruta"].read_text(encoding="utf-8"))
    ac = A.usuario(request.uid)["academico"]
    favs = [f.upper() for f in ac.get("docentes_favoritos", [])]
    varios = CB.materias_con_varios_docentes(data["materias"])
    for m in varios:
        for op in m["opciones"]:
            op["favorito"] = any(f in (op["docente"] or "").upper() for f in favs)
    return ok(oferta=data, varios=varios)


@app.post("/api/oferta")
@privado
def api_oferta_subir():
    f = request.files.get("archivo")
    if not f or not f.filename.lower().endswith(".pdf"):
        return error("Sube el horario en PDF.")
    nombre = "".join(c for c in Path(f.filename).stem if c.isalnum() or c in "-_")[:40] or "horario"
    ruta = A.carpeta(request.uid) / "documentos" / f"{nombre}.pdf"
    f.save(ruta)
    try:
        tr = HR.traza(ruta, paginas=2)
    except Exception as e:  # noqa: BLE001
        return error(f"No pude leer el PDF: {e}")
    data = tr["datos"]
    if not data["materias"]:
        return error("Lei el PDF pero no encontre materias con el formato de horarios de inscripcion. Revisa que sea el PDF del sistema de la carrera.")
    data["fuente_pdf"] = ruta.name
    destino = A.carpeta(request.uid) / "documentos" / f"oferta_{nombre}.json"
    destino.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return ok(id=destino.stem, materias=len(data["materias"]), traza=tr, validacion=data["validacion"])


def _pdf_de_oferta(uid, data):
    nombre = data.get("fuente_pdf")
    if not nombre:
        return None
    for base in (A.carpeta(uid) / "documentos", rutas.RAIZ / "_privado" / "documentos_entregados", rutas.DATOS_FUENTE / "ofertas"):
        if (base / nombre).exists():
            return base / nombre
    return None


@app.get("/api/oferta/<oid>/evidencia")
@privado
def api_evidencia(oid):
    """Recorte del PDF original donde esta un paralelo, para verificar con los propios ojos."""
    o = next((x for x in _ofertas(request.uid) if x["id"] == oid), None)
    if not o:
        return error("No existe esa oferta.", 404)
    data = json.loads(o["ruta"].read_text(encoding="utf-8"))
    pdf = _pdf_de_oferta(request.uid, data)
    if not pdf:
        return error("No tengo el PDF original de esta oferta en esta computadora.", 404)
    m = next((x for x in data["materias"] if x["sigla"] == request.args.get("sigla")), None)
    if not m:
        return error("Materia no encontrada.", 404)
    pars = [p for p in m["paralelos"] if p.get("pdf") and (not request.args.get("paralelo") or p["paralelo"] == request.args.get("paralelo"))]
    if not pars:
        return error("No hay posicion guardada para ese paralelo.", 404)
    pg = pars[0]["pdf"]["pagina"]
    top = min(p["pdf"]["top"] for p in pars if p["pdf"]["pagina"] == pg) - 16
    bot = max(p["pdf"]["bottom"] for p in pars if p["pdf"]["pagina"] == pg)
    import base64
    png, w, h = HR.pagina_png(pdf, pg, 1100, (top, bot))
    return ok(png="data:image/png;base64," + base64.b64encode(png).decode(), pagina=pg + 1, archivo=pdf.name)


@app.post("/api/combinar")
@privado
def api_combinar():
    d = request.get_json(force=True)
    o = next((x for x in _ofertas(request.uid) if x["id"] == d.get("oferta")), None)
    if not o:
        return error("Elige una oferta.")
    data = json.loads(o["ruta"].read_text(encoding="utf-8"))
    mats = data["materias"]
    perfil = L.perfil_usuario(request.uid)
    fijos = CB.compromisos(perfil)
    pas = A.usuario(request.uid)["ajustes"].get("pasantia", True)
    elegidas = d.get("elegidas", [])
    auto = None
    if not elegidas:
        siglas = [m["sigla"] for m in mats if m["paralelos"]]
        try:
            m_, ac_ = _malla_usuario(request.uid)
            rec = [x["sigla"] for x in ML.recomendar(m_, ac_.get("aprobadas", []), ac_.get("en_curso", []), ac_.get("prioridades", []), n=8)[0]]
        except Exception:  # noqa: BLE001
            rec = []
        elegidas = [s for s in rec if s in siglas] or (siglas if len(siglas) <= 6 else [])
        auto = elegidas
        if not elegidas:
            return error("Marca las materias que quieres tomar. La oferta tiene muchas y no puedo adivinar cuales.")
    if len(elegidas) > 8:
        return error("Elige como maximo 8 materias.")
    r = CB.combinaciones(mats, elegidas, pas, d.get("preferidos"), d.get("excluir"), top=int(d.get("top", 8)),
                         prioritarias=d.get("prioritarias", []), fijos_perfil=fijos)
    pb = CB.plan_b(mats, elegidas, r["opciones"][0], pas, d.get("preferidos"), fijos_perfil=fijos) if r["opciones"] else {}
    val = [v for v in data.get("validacion", []) if v["sigla"] in elegidas]
    return ok(**r, plan_b=pb, auto_elegidas=auto, validacion=val, fijos=fijos, tiene_pdf=bool(_pdf_de_oferta(request.uid, data)))


@app.route("/api/alarmas", methods=["GET", "POST"])
@privado
def api_alarmas():
    if request.method == "POST":
        d = request.get_json(force=True)
        cuando = dt.datetime.fromisoformat(f"{d['fecha']}T{d['hora']}")
        titulo = d.get("titulo") or "Sorteo de inscripcion"
        A.ex("INSERT INTO alarmas(usuario_id, fechahora, tipo, titulo) VALUES(?,?,?,?)",
             (request.uid, (cuando - dt.timedelta(minutes=int(d.get("antes", 15)))).isoformat(timespec="minutes"), d.get("tipo", "sorteo"),
              f"{titulo} en {d.get('antes', 15)} minutos"))
        A.ex("INSERT INTO alarmas(usuario_id, fechahora, tipo, titulo) VALUES(?,?,?,?)",
             (request.uid, cuando.isoformat(timespec="minutes"), d.get("tipo", "sorteo"), f"{titulo}: es tu turno"))
    return ok(alarmas=A.q("SELECT * FROM alarmas WHERE usuario_id=? ORDER BY fechahora", (request.uid,)))


@app.delete("/api/alarmas/<int:i>")
@privado
def api_alarma_borrar(i):
    A.ex("DELETE FROM alarmas WHERE id=? AND usuario_id=?", (i, request.uid))
    return ok()


# vista de proceso para la defensa: solo lectura, sin datos personales
@app.get("/api/proceso")
def api_proceso():
    g = rutas.SALIDAS / "manifest_global.json"
    fases = []
    for d in sorted(rutas.SALIDAS.glob("fase_*")):
        m = d / "manifest.json"
        if m.exists():
            fases.append(json.loads(m.read_text(encoding="utf-8")))
    reg = rutas.MODELOS / "registro_modelos.json"
    return ok(fases=fases, global_=json.loads(g.read_text(encoding="utf-8")) if g.exists() else None,
              registro=json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {})


@app.get("/api/proceso/script/<int:n>")
def api_script(n):
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import PythonLexer
    p = next((rutas.RAIZ / "pipeline").glob(f"fase_{n:02d}_*.py"), None)
    if not p:
        abort(404)
    codigo = p.read_text(encoding="utf-8")
    html = highlight(codigo, PythonLexer(), HtmlFormatter(linenos="table", cssclass="codigo", wrapcode=True))
    return ok(nombre=p.name, html=html, lineas=codigo.count("\n") + 1)


@app.get("/api/proceso/bitacora")
def api_bitacora():
    import csv
    p = rutas.BITACORA / "bitacora_maestra.csv"
    if not p.exists():
        return ok(filas=[])
    with open(p, encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    return ok(filas=filas)


@app.get("/api/proceso/datos/<int:n>/<nombre>")
def api_proceso_datos(n, nombre):
    if not nombre.endswith(".json"):
        abort(404)
    return send_from_directory(rutas.SALIDAS / f"fase_{n:02d}" / "datos", nombre)


@app.get("/api/proceso/csv/<int:n>/<nombre>")
def api_proceso_csv(n, nombre):
    import csv
    p = rutas.SALIDAS / f"fase_{n:02d}" / "datos" / nombre
    if not nombre.endswith(".csv") or not p.exists():
        abort(404)
    with open(p, encoding="utf-8-sig") as f:
        return ok(filas=list(csv.DictReader(f)))


@app.get("/bitacora/<path:p>")
def bitacora_archivo(p):
    return send_from_directory(rutas.BITACORA, p, as_attachment=True)


@app.get("/api/proceso/entrenar")
def api_entrenar_vivo():
    """Entrenamiento corto en vivo: Q-learning y SARSA aprenden a la vez y se transmite el progreso."""
    import numpy as np
    from bloom.mineria.clustering import TiposDia
    from bloom.rl import agentes as AG
    from bloom.rl import coach as C

    n_ep = min(20000, int(request.args.get("episodios", 12000)))
    paso = max(50, n_ep // 120)

    def flujo():
        td = TiposDia.cargar(rutas.MODELOS / "tipos_dia.json")
        envs = {a: C.SemanaEnv(C.cargar_perfil(), td, random.Random(1)) for a in ("qlearning", "sarsa")}
        Qs = {a: None for a in envs}
        Ns = {a: None for a in envs}
        prueba = [C.muestrear_usuario(random.Random(77 + i)) for i in range(12)]
        hechos = 0
        while hechos < n_ep:
            out = {}
            for a, env in envs.items():
                Q, h, N = AG.entrenar(a, env, paso, 1000 + hechos, Q=Qs[a], N=Ns[a], muestreador=C.muestrear_usuario,
                                      eps_fijo=max(0.05, 1 - hechos / (0.6 * n_ep)), alpha=1.0, gamma=0.8, alpha_min=0.02)
                Qs[a], Ns[a] = Q, N
                out[a] = dict(retorno=float(np.mean(h["retorno"])), mas_tarde=float(np.mean(h["mas_tarde"])),
                              estudio=float(np.mean(h["estudio"])), sueno=float(np.mean(h["sueno_ok"])), avisos=float(np.mean(h["avisos"])),
                              td=float(np.mean(h["td_abs"])), visitados=int((N.sum(axis=1) > 0).sum()) if N is not None else 0,
                              q_media=float(np.abs(Q).max(axis=1)[N.sum(axis=1) > 0].mean()) if N is not None and (N.sum(axis=1) > 0).any() else 0.0)
            hechos += paso
            if hechos % (paso * 8) == 0 or hechos >= n_ep:
                for a in envs:
                    out[a]["prueba"] = AG.resumir(AG.evaluar(AG.politica_q(Qs[a]), envs[a], prueba, semanas=1, seed=5))["retorno"]
                traza, m = AG.episodio_trazado(AG.politica_q(Qs["qlearning"]), envs["qlearning"], prueba[0], seed=hechos)
                out["traza"] = [p for p in traza if p["a"] > 0]
                acc = [0] * 5
                for p in traza:
                    acc[p["a"]] += 1
                out["acciones"] = acc
                out["premios"] = round(sum(p["r"] for p in traza if p["r"] > 0), 2)
                out["castigos"] = round(sum(p["r"] for p in traza if p["r"] < 0), 2)
            yield f"data: {json.dumps(dict(episodio=hechos, total=n_ep, eps=max(0.05, 1 - hechos / (0.6 * n_ep)), **out))}\n\n"
        yield "data: {\"fin\": true}\n\n"

    return Response(flujo(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/proceso/demo/<int:n>")
def api_demo(n):
    """Datos para la demostracion en vivo de cada fase. Todo se calcula aqui mismo, sin internet."""
    import numpy as np
    if n == 2:
        cache = rutas.SALIDAS / "fase_02" / "datos" / "demo_lectura.json"
        if cache.exists():
            return Response(cache.read_text(encoding="utf-8"), mimetype="application/json")
        for base in (rutas.RAIZ / "_privado" / "documentos_entregados", rutas.DATOS_FUENTE / "ofertas"):
            for nom in ("horario_mio2_2026.pdf", "horarios_2-2023.pdf"):
                if (base / nom).exists():
                    tr = HR.traza(base / nom, paginas=1)
                    tr.pop("datos", None)
                    cache.write_text(json.dumps(dict(ok=True, archivo=nom, **tr), ensure_ascii=False), encoding="utf-8")
                    return Response(cache.read_text(encoding="utf-8"), mimetype="application/json")
        return error("No hay un PDF de ejemplo en esta computadora.", 404)
    if n == 3:
        from bloom.rl import coach as C
        data = json.loads((rutas.DATOS_FUENTE / "ofertas" / "oferta_2-2026.json").read_text(encoding="utf-8"))
        perfil = C.cargar_perfil(rutas.RAIZ / "config" / "perfil_base.json")
        fijos = CB.compromisos(perfil)
        tr = CB.trazar(data["materias"], [m["sigla"] for m in data["materias"]], {"INF-244": "C"}, fijos)
        return ok(**tr)
    if n == 5:
        import pandas as pd
        df = pd.read_csv(rutas.SALIDAS / "fase_05" / "datos" / "dias_simulados.csv").sample(500, random_state=7)
        cols = ["horas_libres", "micro_ventanas", "horas_ocupadas", "examen", "tareas", "fin_de_semana"]
        X = df[cols].to_numpy(float)
        Z = (X - X.mean(0)) / (X.std(0) + 1e-9)
        U, S, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False)
        pc = Z @ Vt[:2].T
        var = (S ** 2 / (S ** 2).sum())[:2]
        return ok(cols=cols, X=X.round(2).tolist(), Z=Z.round(4).tolist(), pc=pc.round(4).tolist(), var=var.round(4).tolist())
    return error("Sin demo para esa fase.", 404)


@app.get("/api/proceso/planificar")
def api_plan_demo():
    """Plan en vivo con la tabla del planificador y eventos de ejemplo elegidos en la vista de proceso."""
    import numpy as np
    from bloom.rl import coach as C
    from bloom.rl import planificador as P
    Q = np.load(rutas.MODELOS / "planificador" / "q_plan_final.npz")["Q"]
    eventos = json.loads(request.args.get("eventos", "[]"))
    examenes = [tuple(x) for x in json.loads(request.args.get("examenes", "[]"))]
    pas = request.args.get("pasantia", "1") == "1"
    perfil = C.cargar_perfil(rutas.RAIZ / "config" / "perfil_base.json", con_pasantia=pas)
    return ok(plan=P.planificar(Q, perfil, eventos, examenes))


def arrancar():
    A.iniciar()
    sembrar()
    try:
        L.historial_previo()
    except Exception:  # noqa: BLE001
        logging.getLogger("bloom").exception("No se pudo crear el historial previo")
    AV.Reloj().start()
    app.run(host="127.0.0.1", port=AV.PUERTO, debug=False, threaded=True, use_reloader=False)


def sembrar():
    """Primera vez: si existe config/usuario_local.json se crea esa usuaria con la contrasena inicial de bloom.local.json."""
    if A.q("SELECT id FROM usuarios LIMIT 1", uno=True):
        return
    loc = rutas.RAIZ / "config" / "usuario_local.json"
    ini = rutas.RAIZ / "config" / "clave_inicial.local.txt"
    if not loc.exists() or not ini.exists():
        return
    u = json.loads(loc.read_text(encoding="utf-8"))
    clave = ini.read_text(encoding="utf-8").strip()
    uid = A.crear_usuario(u.get("usuario", u["nombre"].lower()), u["nombre"], clave, u.get("mencion", "ia_ciencia_datos"),
                          dict(paleta="rosa", modo="claro", bloqueo_min=10, pasantia=True,
                               mascota_personal=u.get("mascota_personal"), mascota_academica=u.get("mascota_academica")),
                          dict(aprobadas=u.get("aprobadas", []), en_curso=u.get("en_curso", []), prioridades=u.get("prioridades", []),
                               docentes_favoritos=u.get("docentes_favoritos", []), por_semestre=6))
    A.activo(uid)
    ini.unlink()


if __name__ == "__main__":
    (AQUI / "datos").mkdir(exist_ok=True)
    arrancar()
