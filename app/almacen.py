"""Base de datos local de la app (SQLite) y seguridad de acceso.

Las contrasenas se guardan con PBKDF2 SHA256 y sal propia. Nunca se guardan numeros de cuenta.
Cada usuaria tiene su carpeta app/datos/u<id>/ con sus tablas Q personales y documentos.
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DB = AQUI / "datos" / "bloom.db"
DATOS = AQUI / "datos"
_lock = threading.RLock()

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY, usuario TEXT UNIQUE, nombre TEXT, mencion TEXT,
  hash TEXT, sal TEXT, creado TEXT, ajustes TEXT DEFAULT '{}', academico TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS dias(usuario_id INTEGER, fecha TEXT, datos TEXT, PRIMARY KEY(usuario_id, fecha));
CREATE TABLE IF NOT EXISTS eventos(id INTEGER PRIMARY KEY, usuario_id INTEGER, fecha TEXT, ini TEXT, fin TEXT, titulo TEXT,
  categoria TEXT DEFAULT 'evento');
CREATE TABLE IF NOT EXISTS examenes(id INTEGER PRIMARY KEY, usuario_id INTEGER, fecha TEXT, titulo TEXT);
CREATE TABLE IF NOT EXISTS quitados(id INTEGER PRIMARY KEY, usuario_id INTEGER, bloque TEXT, fecha TEXT);
CREATE TABLE IF NOT EXISTS habitos(id INTEGER PRIMARY KEY, usuario_id INTEGER, titulo TEXT, puntos INTEGER, dias TEXT,
  categoria TEXT DEFAULT 'personal', activo INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS finanzas(id INTEGER PRIMARY KEY, usuario_id INTEGER, fecha TEXT, tipo TEXT, categoria TEXT,
  monto REAL, nota TEXT);
CREATE TABLE IF NOT EXISTS checkins(id INTEGER PRIMARY KEY, usuario_id INTEGER, fechahora TEXT, texto TEXT, sentimiento REAL,
  emoji TEXT, respuesta TEXT);
CREATE TABLE IF NOT EXISTS avisos(id INTEGER PRIMARY KEY, usuario_id INTEGER, fechahora TEXT, accion TEXT, tono TEXT,
  tono_idx INTEGER, s INTEGER, a INTEGER, texto TEXT, resultado TEXT, respondido TEXT, secreto TEXT, entregado TEXT,
  reintento TEXT, q TEXT);
CREATE TABLE IF NOT EXISTS alarmas(id INTEGER PRIMARY KEY, usuario_id INTEGER, fechahora TEXT, tipo TEXT, titulo TEXT,
  sonada INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS actividades(id INTEGER PRIMARY KEY, usuario_id INTEGER, titulo TEXT, categoria TEXT, tipo TEXT,
  dias TEXT, ini TEXT, fin TEXT, desde TEXT, hasta TEXT, activo INTEGER DEFAULT 1, origen TEXT, aula TEXT, silencio INTEGER DEFAULT 0,
  negociable INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS excepciones(id INTEGER PRIMARY KEY, usuario_id INTEGER, causa TEXT, desde TEXT, hasta TEXT, dias TEXT,
  efecto TEXT DEFAULT 'pausa', nota TEXT);
"""
MIGRACIONES = ["ALTER TABLE checkins ADD COLUMN emociones TEXT", "ALTER TABLE checkins ADD COLUMN tema TEXT"]


def con():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def iniciar():
    with _lock, con() as c:
        c.executescript(ESQUEMA)
        for m in MIGRACIONES:
            try:
                c.execute(m)
            except sqlite3.OperationalError:
                pass


def q(sql, args=(), uno=False):
    with _lock, con() as c:
        cur = c.execute(sql, args)
        filas = [dict(r) for r in cur.fetchall()]
        c.commit()
        return (filas[0] if filas else None) if uno else filas


def ex(sql, args=()):
    with _lock, con() as c:
        cur = c.execute(sql, args)
        c.commit()
        return cur.lastrowid


# seguridad
ITER = 240_000


def hash_clave(clave, sal=None):
    sal = sal or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), ITER).hex()
    return h, sal


def verificar(usuario_id, clave):
    u = q("SELECT hash, sal FROM usuarios WHERE id=?", (usuario_id,), uno=True)
    if not u:
        return False
    h, _ = hash_clave(clave, u["sal"])
    return hmac.compare_digest(h, u["hash"])


def crear_usuario(usuario, nombre, clave, mencion, ajustes=None, academico=None):
    h, s = hash_clave(clave)
    uid = ex("INSERT INTO usuarios(usuario, nombre, mencion, hash, sal, creado, ajustes, academico) VALUES(?,?,?,?,?,?,?,?)",
             (usuario.strip().lower(), nombre.strip(), mencion, h, s, dt.datetime.now().isoformat(timespec="seconds"),
              json.dumps(ajustes or {}), json.dumps(academico or {})))
    carpeta(uid)
    return uid


def cambiar_clave(uid, nueva):
    h, s = hash_clave(nueva)
    ex("UPDATE usuarios SET hash=?, sal=? WHERE id=?", (h, s, uid))


def carpeta(uid):
    p = DATOS / f"u{uid}"
    (p / "documentos").mkdir(parents=True, exist_ok=True)
    return p


def usuario(uid):
    u = q("SELECT id, usuario, nombre, mencion, creado, ajustes, academico FROM usuarios WHERE id=?", (uid,), uno=True)
    if u:
        u["ajustes"] = json.loads(u["ajustes"] or "{}")
        u["academico"] = json.loads(u["academico"] or "{}")
    return u


def guardar_json(uid, campo, valor):
    assert campo in ("ajustes", "academico")
    ex(f"UPDATE usuarios SET {campo}=? WHERE id=?", (json.dumps(valor, ensure_ascii=False), uid))


def dia(uid, fecha):
    r = q("SELECT datos FROM dias WHERE usuario_id=? AND fecha=?", (uid, fecha), uno=True)
    return json.loads(r["datos"]) if r else {}


def guardar_dia(uid, fecha, datos):
    ex("INSERT INTO dias(usuario_id, fecha, datos) VALUES(?,?,?) ON CONFLICT(usuario_id, fecha) DO UPDATE SET datos=excluded.datos",
       (uid, fecha, json.dumps(datos, ensure_ascii=False)))


def dias_rango(uid, desde, hasta):
    return [dict(fecha=r["fecha"], **json.loads(r["datos"]))
            for r in q("SELECT fecha, datos FROM dias WHERE usuario_id=? AND fecha BETWEEN ? AND ? ORDER BY fecha", (uid, desde, hasta))]


# sesiones en memoria: token -> dict(uid, ultimo)
SESIONES = {}
FALLOS = {}


def nueva_sesion(uid):
    tok = secrets.token_urlsafe(32)
    SESIONES[tok] = dict(uid=uid, ultimo=dt.datetime.now())
    return tok


def sesion(tok, horas=12):
    s = SESIONES.get(tok or "")
    if not s:
        return None
    if dt.datetime.now() - s["ultimo"] > dt.timedelta(hours=horas):
        SESIONES.pop(tok, None)
        return None
    s["ultimo"] = dt.datetime.now()
    return s["uid"]


def activo(uid=None):
    """Usuaria cuyos avisos suenan aunque la pagina este cerrada: la ultima que inicio sesion."""
    p = DATOS / "activo.json"
    if uid is not None:
        p.write_text(json.dumps(dict(uid=uid)))
        return uid
    if p.exists():
        return json.loads(p.read_text()).get("uid")
    r = q("SELECT id FROM usuarios ORDER BY id LIMIT 1", uno=True)
    return r["id"] if r else None


def secreto_app():
    p = DATOS / ".secreto"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(secrets.token_hex(16))
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
    return p.read_text().strip()
