"""Bitacora del proyecto.

Cada fase del pipeline abre un objeto Fase. Todo lo que hace queda registrado:
pasos, metricas, imagenes numeradas, archivos de salida y duracion. Al cerrar,
escribe bitacora/fase_XX.csv y salidas/fase_XX/manifest.json. La bitacora
maestra junta todas las fases y todas las corridas.
"""
import csv
import datetime as dt
import json
import os
import platform
import sys
import time
import uuid
from pathlib import Path

from . import rutas

CAMPOS = ["corrida_id", "fecha_hora", "fase", "nombre_fase", "paso", "tipo", "accion", "detalle",
          "metrica", "valor", "interpretacion", "archivo", "segundos"]


def corrida_actual():
    cid = os.environ.get("BLOOM_CORRIDA")
    if not cid:
        cid = dt.datetime.now().strftime("C%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:4]
        os.environ["BLOOM_CORRIDA"] = cid
    return cid


class Fase:
    def __init__(self, numero, nombre, objetivo, entradas=(), salidas=(), modelos=(), teoria=""):
        rutas.asegurar()
        self.n = numero
        self.codigo = f"F{numero:02d}"
        self.nombre = nombre
        self.objetivo = objetivo
        self.entradas = list(entradas)
        self.salidas_desc = list(salidas)
        self.modelos = list(modelos)
        self.teoria = teoria
        self.dir = rutas.SALIDAS / f"fase_{numero:02d}"
        self.dir_img = self.dir / "img"
        self.dir_datos = self.dir / "datos"
        for p in (self.dir_img, self.dir_datos):
            p.mkdir(parents=True, exist_ok=True)
        for viejo in self.dir_img.glob("*.png"):
            viejo.unlink()
        self.corrida = corrida_actual()
        self.t0 = time.time()
        self.t_paso = time.time()
        self.filas = []
        self.imagenes = []
        self.metricas = []
        self.archivos = []
        self.n_img = 0
        self.script = Path(sys.argv[0]).name if sys.argv and sys.argv[0].endswith(".py") else ""
        self.log("inicio", "Inicio de fase", objetivo, tipo="control")

    # registro
    def log(self, paso, accion, detalle="", metrica="", valor="", interpretacion="", archivo="", tipo="proceso"):
        ahora = time.time()
        fila = dict(corrida_id=self.corrida, fecha_hora=dt.datetime.now().isoformat(timespec="seconds"),
                    fase=self.codigo, nombre_fase=self.nombre, paso=paso, tipo=tipo, accion=accion,
                    detalle=detalle, metrica=metrica, valor=_txt(valor), interpretacion=interpretacion,
                    archivo=archivo, segundos=round(ahora - self.t_paso, 3))
        self.t_paso = ahora
        self.filas.append(fila)
        print(f"  [{self.codigo}] {accion}" + (f" | {metrica} = {_txt(valor)}" if metrica else ""))

    def metrica(self, nombre, valor, interpretacion, unidad=""):
        self.metricas.append(dict(nombre=nombre, valor=_num(valor), unidad=unidad, interpretacion=interpretacion))
        self.log("metrica", f"Metrica {nombre}", metrica=nombre, valor=valor, interpretacion=interpretacion, tipo="metrica")

    def img(self, fig, nombre, titulo, explicacion, principal=False, dpi=170):
        import matplotlib.pyplot as plt
        self.n_img += 1
        archivo = f"{self.codigo}_{self.n_img:02d}_{nombre}.png"
        ruta = self.dir_img / archivo
        fig.savefig(ruta, dpi=dpi, bbox_inches="tight")
        plt.close(fig)
        self.imagenes.append(dict(codigo=f"{self.codigo}-{self.n_img:02d}", archivo=archivo, titulo=titulo,
                                  explicacion=explicacion, principal=principal))
        self.log("imagen", f"Figura {self.codigo}-{self.n_img:02d}: {titulo}", explicacion,
                 archivo=f"salidas/fase_{self.n:02d}/img/{archivo}", tipo="imagen")
        return ruta

    def guardar_csv(self, filas, nombre, descripcion):
        ruta = self.dir_datos / nombre
        try:
            import pandas as pd
            if isinstance(filas, pd.DataFrame):
                filas.to_csv(ruta, index=False, encoding="utf-8-sig")
            else:
                pd.DataFrame(filas).to_csv(ruta, index=False, encoding="utf-8-sig")
        except ImportError:
            filas = list(filas)
            with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
        self._archivo(ruta, descripcion)
        return ruta

    def guardar_json(self, obj, nombre, descripcion, carpeta=None):
        ruta = (carpeta or self.dir_datos) / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1, default=_defecto)
        self._archivo(ruta, descripcion)
        return ruta

    def _archivo(self, ruta, descripcion):
        rel = Path(ruta).resolve().relative_to(rutas.RAIZ).as_posix()
        self.archivos.append(dict(archivo=rel, descripcion=descripcion))
        self.log("salida", f"Archivo generado: {Path(ruta).name}", descripcion, archivo=rel, tipo="salida")

    def cerrar(self, resumen, hallazgos=()):
        dur = round(time.time() - self.t0, 2)
        self.log("fin", "Fin de fase", resumen, metrica="duracion_s", valor=dur, tipo="control")
        with open(rutas.BITACORA / f"fase_{self.n:02d}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS)
            w.writeheader()
            w.writerows(self.filas)
        historico = rutas.BITACORA / "historico_corridas.csv"
        nuevo = not historico.exists()
        with open(historico, "a", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS)
            if nuevo:
                w.writeheader()
            w.writerows(self.filas)
        manifest = dict(numero=self.n, codigo=self.codigo, nombre=self.nombre, objetivo=self.objetivo,
                        teoria=self.teoria, entradas=self.entradas, salidas=self.salidas_desc,
                        modelos=self.modelos, script=f"pipeline/{self.script}", resumen=resumen,
                        hallazgos=list(hallazgos), imagenes=self.imagenes, metricas=self.metricas,
                        archivos=self.archivos, duracion_s=dur, corrida=self.corrida,
                        fecha=dt.datetime.now().isoformat(timespec="seconds"),
                        entorno=dict(python=platform.python_version(), sistema=platform.system()))
        with open(self.dir / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1, default=_defecto)
        print(f"[{self.codigo}] {self.nombre}: {len(self.imagenes)} figuras, {dur} s")
        return manifest


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def _txt(v):
    if isinstance(v, float):
        return f"{v:.4g}"
    return "" if v is None else str(v)


def _defecto(o):
    try:
        import numpy as np
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    return str(o)
