"""Utilidades compartidas por las fases del pipeline."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from bloom import rutas  # noqa: E402
from bloom.bitacora import Fase  # noqa: E402
from bloom import estilo  # noqa: E402
from bloom.estilo import *  # noqa: E402,F401,F403
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DIAS_ES = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]
CAT_COLOR = {"universidad": estilo.BORGONA, "pasantia": estilo.MARINO, "trabajo": estilo.CAFE, "ingles": estilo.LILA,
             "cachorros": estilo.ROSA, "cuidado": estilo.ORO, "transporte": estilo.AZUL_POLVO, "comida": estilo.SALVIA,
             "iglesia": estilo.MALVA, "evento": "#E07A5F", "estudio": estilo.BORGONA, "gym": estilo.MARINO,
             "hogar": estilo.CAFE, "preparacion": estilo.ORO, "ocio": estilo.LILA, "repaso": "#E07A5F", "salud": estilo.MARINO}
RAPIDO = "--rapido" in sys.argv


def cargar_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def leer_datos(fase, nombre):
    return pd.read_csv(rutas.SALIDAS / f"fase_{fase:02d}" / "datos" / nombre)


def minutos(h):
    a, b = h.split(":")
    return int(a) * 60 + int(b)


def gantt_semana(ax, bloques, titulo, h0=5, h1=23, alto=0.8, etiquetas=True):
    """bloques: lista de dict(dia, ini, fin, titulo, categoria)."""
    for b in bloques:
        y = b["dia"]
        x0, x1 = minutos(b["ini"]) / 60, minutos(b["fin"]) / 60
        c = CAT_COLOR.get(b.get("categoria", ""), estilo.LILA)
        paralelo = b.get("tipo") == "paralelo"
        ax.barh(y + (0.22 if paralelo else 0), x1 - x0, left=x0, height=alto * (0.35 if paralelo else 1),
                color=c, alpha=0.55 if paralelo else 0.9, edgecolor="white", linewidth=1)
        if etiquetas and x1 - x0 >= 0.9 and not paralelo:
            ax.text((x0 + x1) / 2, y, b["titulo"][:16], ha="center", va="center", fontsize=6.5, color="white")
    ax.set_yticks(range(7), DIAS_ES)
    ax.invert_yaxis()
    ax.set_xlim(h0, h1)
    ax.set_xticks(range(h0, h1 + 1), [f"{h}h" for h in range(h0, h1 + 1)], fontsize=8)
    ax.set_title(titulo)
    ax.grid(axis="y", visible=False)
