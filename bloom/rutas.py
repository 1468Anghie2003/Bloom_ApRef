"""Rutas del proyecto. Todo es relativo a la carpeta raiz, asi funciona en cualquier computadora."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CONFIG = RAIZ / "config"
MENCIONES = CONFIG / "menciones"
SALIDAS = RAIZ / "salidas"
BITACORA = RAIZ / "bitacora"
MODELOS = RAIZ / "modelos"
PRIVADO = RAIZ / "_privado"
DATOS_FUENTE = RAIZ / "datos_fuente"
APP = RAIZ / "app"
AUDIOS = RAIZ / "audios"
SEMILLA = 42


def asegurar():
    for p in (SALIDAS, BITACORA, MODELOS, DATOS_FUENTE):
        p.mkdir(parents=True, exist_ok=True)


def perfil_ruta():
    """Perfil local de la usuaria si existe, si no el perfil de ejemplo del repositorio."""
    local = CONFIG / "perfil_local.json"
    return local if local.exists() else CONFIG / "perfil_base.json"


def usuario_ruta():
    local = CONFIG / "usuario_local.json"
    return local if local.exists() else CONFIG / "usuario_ejemplo.json"
