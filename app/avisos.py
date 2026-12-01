"""Reloj de la app: alarma de la manana, avisos del coach, aviso de dormir y alarmas de sorteo.

Funciona con la pagina abierta o cerrada:
  pagina abierta  la pagina recibe el aviso, lo muestra con burbuja y sonido propio
  pagina cerrada  notificacion de Windows con botones Listo y Mas tarde, y el mp3 suena con el reproductor de Windows
Si no hay respuesta en 45 minutos el aviso cuenta como ignorado y el coach aprende de eso.
"""
import datetime as dt
import logging
import os
import random
import subprocess
import sys
import threading
import time

import almacen as A
import logica as L
from bloom import rutas

log = logging.getLogger("bloom")
PUERTO = 5173
LATIDO = {"t": 0.0}
COLA = []  # avisos para la pagina abierta
_cola_lock = threading.Lock()

SONIDOS = dict(alarma_manana="alarma_manana.mp3", alarma_sorteo="alarma_sorteo.mp3", suave="aviso_suave.mp3",
               animado="aviso_animado.mp3", firme="aviso_firme.mp3", dormir="aviso_dormir.mp3", logro="logro.mp3")


def pagina_abierta():
    return time.time() - LATIDO["t"] < 45


def sonar(clave, segundos=None):
    ruta = rutas.AUDIOS / SONIDOS.get(clave, "")
    if not ruta.exists() or os.name != "nt":
        return
    dur = segundos or (60 if clave == "alarma_manana" else 16 if clave == "alarma_sorteo" else 8)
    cmd = ("Add-Type -AssemblyName presentationCore; $p = New-Object System.Windows.Media.MediaPlayer; "
           f"$p.Open([uri]'{ruta}'); $p.Volume = 1; $p.Play(); Start-Sleep -Seconds {dur}; $p.Stop()")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", cmd],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo reproducir %s: %s", clave, e)


def notificar(titulo, texto, acciones=(), abrir="/coach"):
    """Notificacion nativa de Windows. En otros sistemas solo queda en el registro."""
    try:
        from winotify import Notification, audio
        n = Notification(app_id="Bloom", title=titulo, msg=texto, icon=str(rutas.APP / "web" / "img" / "icono.png"),
                         launch=f"http://127.0.0.1:{PUERTO}{abrir}")
        n.set_audio(audio.Silent, loop=False)
        for etiqueta, url in acciones:
            n.add_actions(label=etiqueta, launch=url)
        n.show()
    except Exception as e:  # noqa: BLE001
        log.info("Notificacion %s: %s (%s)", titulo, texto, e)


def entregar(uid, tipo, titulo, texto, sonido, aviso_id=None, secreto=None, silencio=False):
    """Una sola salida: si la pagina esta abierta va a la pagina, si no, a Windows. Asi nunca suena doble.
    Con silencio=True llega igual pero sin sonido, por ejemplo en horas de clase."""
    if silencio:
        sonido = None
    if pagina_abierta():
        with _cola_lock:
            COLA.append(dict(uid=uid, tipo=tipo, titulo=titulo, texto=texto, sonido=SONIDOS.get(sonido), aviso_id=aviso_id,
                             t=dt.datetime.now().isoformat(timespec="seconds")))
        return "pagina"
    acciones = []
    if aviso_id:
        base = f"http://127.0.0.1:{PUERTO}/r/{aviso_id}/{secreto}"
        acciones = [("Listo", base + "/cumplido"), ("Mas tarde", base + "/mas_tarde")]
    notificar(titulo, texto, acciones)
    if sonido:
        sonar(sonido)
    return "windows"


def tomar_cola(uid):
    with _cola_lock:
        mios = [x for x in COLA if x["uid"] == uid]
        COLA[:] = [x for x in COLA if x["uid"] != uid]
    return mios


# respuesta a un aviso
def responder(aviso_id, resultado):
    av = A.q("SELECT * FROM avisos WHERE id=?", (aviso_id,), uno=True)
    if not av or av["resultado"]:
        return None
    uid = av["usuario_id"]
    ahora = dt.datetime.now()
    A.ex("UPDATE avisos SET resultado=?, respondido=? WHERE id=?", (resultado, ahora.isoformat(timespec="seconds"), aviso_id))
    datos = A.dia(uid, str(ahora.date()))
    if resultado == "mas_tarde":
        datos["mas_tarde"] = datos.get("mas_tarde", 0) + 1
        A.ex("UPDATE avisos SET reintento=? WHERE id=?", ((ahora + dt.timedelta(minutes=20)).isoformat(timespec="seconds"), aviso_id))
    elif resultado == "ignorado":
        datos["ignorados"] = datos.get("ignorados", 0) + 1
    else:
        if av["accion"] == "agua":
            datos["agua"] = datos.get("agua", 0) + 1
        if av["accion"] == "dormir":
            datos.setdefault("checks", {})["h_dormir"] = True
    A.guardar_dia(uid, str(ahora.date()), datos)
    co = L.coach(uid)
    s2, _ = co.estado(ahora.weekday(), ahora.hour, L.estado_coach(uid, ahora))
    return co.aprender(av["s"], av["a"], resultado, s2, av["tono_idx"])


# ciclo del reloj
class Reloj(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.hecho = set()

    def una_vez(self, clave):
        if clave in self.hecho:
            return False
        self.hecho.add(clave)
        return True

    def run(self):
        while True:
            try:
                self.tic()
            except Exception:  # noqa: BLE001
                log.exception("Error en el reloj")
            time.sleep(20)

    def tic(self):
        uid = A.activo()
        if not uid or not A.usuario(uid):
            return
        ahora = dt.datetime.now()
        hoy = str(ahora.date())
        aj = A.usuario(uid)["ajustes"]
        perfil = L.perfil_usuario(uid)
        hm = ahora.strftime("%H:%M")
        datos = A.dia(uid, hoy)
        nombre = A.usuario(uid)["nombre"]

        # alarma de la manana
        desp = perfil["despertar_finde"] if ahora.weekday() >= 5 else perfil["despertar"]
        if aj.get("alarma_manana", True) and hm == desp and self.una_vez(("despertar", hoy)):
            entregar(uid, "alarma", f"Buenos dias, {nombre}", "Hora de despertar. Hoy es un buen dia para avanzar.", "alarma_manana")

        # alarmas puntuales: sorteo y recordatorios
        for al in A.q("SELECT * FROM alarmas WHERE usuario_id=? AND sonada=0 AND fechahora<=?", (uid, ahora.isoformat(timespec="minutes"))):
            A.ex("UPDATE alarmas SET sonada=1 WHERE id=?", (al["id"],))
            entregar(uid, "alarma", al["titulo"], "Tu turno de inscripcion se acerca. Ten lista tu combinacion y tu plan B.",
                     "alarma_sorteo" if al["tipo"] == "sorteo" else "firme")

        # respuestas vencidas: sin respuesta en 45 minutos cuenta como ignorado
        limite = (ahora - dt.timedelta(minutes=45)).isoformat(timespec="seconds")
        for av in A.q("SELECT id FROM avisos WHERE usuario_id=? AND resultado IS NULL AND fechahora<?", (uid, limite)):
            responder(av["id"], "ignorado")

        # reintentos de Mas tarde
        for av in A.q("SELECT * FROM avisos WHERE usuario_id=? AND resultado='mas_tarde' AND reintento IS NOT NULL AND reintento<=?",
                      (uid, ahora.isoformat(timespec="seconds"))):
            A.ex("UPDATE avisos SET reintento=NULL WHERE id=?", (av["id"],))
            if L.modo_aviso(uid, ahora) != "dormida":
                self.lanzar(uid, ahora, forzar=av["accion"])

        # decision del coach a los 5 minutos de cada hora
        if ahora.minute == 5 and C_H0 <= ahora.hour <= C_H1 and self.una_vez(("coach", hoy, ahora.hour)):
            exc = L.excepcion_de(uid, ahora.date())
            pausa = (exc and (exc.get("efecto") in ("pausa", "sin_avisos") or (exc.get("efecto") == "suave" and ahora.hour % 2))) or \
                (datos.get("avisos_suaves") and ahora.hour % 2)
            if not pausa and aj.get("avisos", True) and L.modo_aviso(uid, ahora) != "dormida":
                self.lanzar(uid, ahora)

        # aviso de dormir 30 minutos antes
        h, m = map(int, perfil["dormir"].split(":"))
        previo = (dt.datetime.combine(ahora.date(), dt.time(h, m)) - dt.timedelta(minutes=int(aj.get("aviso_dormir_min", 30)))).strftime("%H:%M")
        if hm == previo and self.una_vez(("dormir", hoy)) and not datos.get("checks", {}).get("h_dormir"):
            entregar(uid, "dormir", "Modo descanso", f"En {int(aj.get('aviso_dormir_min', 30))} minutos es tu hora de dormir, {perfil['dormir']}.", "dormir")

    def lanzar(self, uid, ahora, forzar=None):
        co = L.coach(uid)
        est = L.estado_coach(uid, ahora)
        aj = A.usuario(uid)["ajustes"]
        dec = co.decidir(ahora.weekday(), ahora.hour, est, explorar=float(aj.get("explorar", 0.05)))
        if dec["a"] and aj.get("tono_fijo") in ("suave", "animado", "firme"):
            dec["tono"] = aj["tono_fijo"]
            dec["tono_idx"] = None
        if not dec["a"]:
            log.info("Coach elige silencio a las %s", ahora.strftime("%H:%M"))
            return dec
        texto = L.texto_aviso(dec["accion"], dec["tono"])
        secreto = A.secrets.token_urlsafe(8)
        aid = A.ex("INSERT INTO avisos(usuario_id, fechahora, accion, tono, tono_idx, s, a, texto, secreto, q) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (uid, ahora.isoformat(timespec="seconds"), dec["accion"], dec["tono"], dec["tono_idx"], dec["s"], dec["a"], texto, secreto,
                    A.json.dumps(dec["q"])))
        datos = A.dia(uid, str(ahora.date()))
        datos["avisos"] = datos.get("avisos", 0) + 1
        datos["ult_tipo"], datos["ult_hora"] = dec["a"] - 1, ahora.hour
        A.guardar_dia(uid, str(ahora.date()), datos)
        via = entregar(uid, "coach", TITULOS[dec["accion"]], texto, dec["tono"], aid, secreto, silencio=L.modo_aviso(uid, ahora) == "silencio")
        A.ex("UPDATE avisos SET entregado=? WHERE id=?", (via, aid))
        return dec


C_H0, C_H1 = 6, 22
TITULOS = dict(agua="Agua", estudio="Bloque de estudio", tarea="Tarea pendiente", dormir="Hora de descansar")
