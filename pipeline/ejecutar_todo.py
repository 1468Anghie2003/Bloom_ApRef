"""Ejecuta las 12 fases con un mismo identificador de corrida y arma la bitacora maestra.

Uso desde VS Code o una terminal en la carpeta pipeline:
    python ejecutar_todo.py            corrida completa, unos 15 minutos en una laptop de 2 nucleos
    python ejecutar_todo.py --rapido   version corta para probar, unos 5 minutos
    python ejecutar_todo.py --desde 8  retoma desde la fase 8 usando los modelos ya guardados
    python ejecutar_todo.py --solo-bitacora   solo vuelve a armar la bitacora maestra

Salidas:
    bitacora/bitacora_maestra.csv    todas las filas de todas las fases de la corrida
    bitacora/bitacora_maestra.xlsx   la misma informacion con formato y hojas por tema
    salidas/manifest_global.json     resumen de fases, imagenes y metricas que lee la app
"""
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from bloom import rutas  # noqa: E402
from bloom.bitacora import corrida_actual  # noqa: E402

FASES = sorted(AQUI.glob("fase_[0-9][0-9]_*.py"))


def correr(args):
    desde = int(args[args.index("--desde") + 1]) if "--desde" in args else 1
    extra = ["--rapido"] if "--rapido" in args else []
    cid = corrida_actual()
    entorno = dict(os.environ, BLOOM_CORRIDA=cid, PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    print(f"Corrida {cid}")
    tiempos = []
    for script in FASES:
        n = int(script.name[5:7])
        if n < desde:
            continue
        t0 = time.time()
        print(f"\n=== {script.name} ===")
        r = subprocess.run([sys.executable, script.name, *extra], cwd=AQUI, env=entorno)
        tiempos.append((script.name, round(time.time() - t0, 1), r.returncode))
        if r.returncode != 0:
            print(f"La fase {n} fallo. Corrige el error y retoma con: python ejecutar_todo.py --desde {n}")
            break
    return cid, tiempos


def bitacora_maestra():
    import pandas as pd

    filas = []
    for p in sorted(rutas.BITACORA.glob("fase_*.csv")):
        filas.append(pd.read_csv(p, encoding="utf-8-sig"))
    bit = pd.concat(filas, ignore_index=True)
    bit.to_csv(rutas.BITACORA / "bitacora_maestra.csv", index=False, encoding="utf-8-sig")
    mans = []
    for d in sorted(rutas.SALIDAS.glob("fase_*")):
        m = d / "manifest.json"
        if m.exists():
            mans.append(json.loads(m.read_text(encoding="utf-8")))
    glob = dict(generado=dt.datetime.now().isoformat(timespec="seconds"),
                corridas=sorted(set(m["corrida"] for m in mans)),
                fases=[dict(numero=m["numero"], codigo=m["codigo"], nombre=m["nombre"], objetivo=m["objetivo"], resumen=m["resumen"],
                            hallazgos=m["hallazgos"], n_imagenes=len(m["imagenes"]), duracion_s=m["duracion_s"], script=m["script"],
                            corrida=m["corrida"]) for m in mans])
    with open(rutas.SALIDAS / "manifest_global.json", "w", encoding="utf-8") as f:
        json.dump(glob, f, ensure_ascii=False, indent=1)

    hist = rutas.BITACORA / "historico_corridas.csv"
    h = pd.read_csv(hist, encoding="utf-8-sig") if hist.exists() else bit
    corr = h.groupby("corrida_id").agg(inicio=("fecha_hora", "min"), fin=("fecha_hora", "max"), fases=("fase", "nunique"),
                                       filas=("fase", "size")).reset_index().sort_values("inicio")
    metricas = bit[bit.tipo == "metrica"][["fase", "nombre_fase", "metrica", "valor", "interpretacion"]]
    imagenes = pd.DataFrame([dict(fase=m["codigo"], codigo=i["codigo"], titulo=i["titulo"], explicacion=i["explicacion"],
                                  principal="si" if i.get("principal") else "", archivo=i["archivo"]) for m in mans for i in m["imagenes"]])
    fases = pd.DataFrame([dict(fase=m["codigo"], nombre=m["nombre"], objetivo=m["objetivo"], resumen=m["resumen"],
                               hallazgos=" | ".join(m["hallazgos"]), imagenes=len(m["imagenes"]), segundos=m["duracion_s"],
                               script=m["script"]) for m in mans])

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    BORG, MAR, ROSA, LILA, PERLA = "7A1F3D", "1F2A44", "F4C7D3", "DCCFF2", "FBF7F2"
    COLOR_TIPO = {"control": "EDE6F7", "metrica": "FCE4EC", "salida": "F3EDE4", "imagen": "E8EEF6", "aviso": "FFF3CD"}
    borde = Border(bottom=Side(style="thin", color="E5DCD3"))
    wb = Workbook()
    wb.remove(wb.active)

    def hoja(nombre, df, color, anchos=None, por_tipo=False):
        ws = wb.create_sheet(nombre)
        ws.sheet_properties.tabColor = color
        ws.append(list(df.columns))
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF", name="Georgia")
            c.fill = PatternFill("solid", fgColor=color)
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for fila in df.itertuples(index=False):
            ws.append([None if (isinstance(v, float) and v != v) else v for v in fila])
        tcol = list(df.columns).index("tipo") + 1 if por_tipo and "tipo" in df.columns else None
        for i, row in enumerate(ws.iter_rows(min_row=2), start=2):
            fondo = COLOR_TIPO.get(str(row[tcol - 1].value), PERLA if i % 2 else "FFFFFF") if tcol else (PERLA if i % 2 else "FFFFFF")
            for c in row:
                c.fill = PatternFill("solid", fgColor=fondo)
                c.border = borde
                c.alignment = Alignment(vertical="top", wrap_text=True)
                c.font = Font(name="Calibri", size=10)
        for j, col in enumerate(df.columns, start=1):
            w = (anchos or {}).get(col) or min(60, max(10, int(df[col].astype(str).str.len().quantile(0.9)) + 2 if len(df) else 12))
            ws.column_dimensions[get_column_letter(j)].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        ws.row_dimensions[1].height = 28
        return ws

    portada = wb.create_sheet("Portada")
    portada.sheet_properties.tabColor = BORG
    portada["B2"] = "Bloom. Bitacora maestra del proyecto de aprendizaje por refuerzo"
    portada["B2"].font = Font(name="Georgia", size=18, bold=True, color=BORG)
    portada["B4"] = f"Corrida actual: {bit.corrida_id.iloc[-1]}"
    portada["B5"] = f"Generada: {dt.datetime.now():%Y-%m-%d %H:%M}"
    portada["B6"] = f"Fases: {bit.fase.nunique()}   Filas: {len(bit)}   Imagenes: {len(imagenes)}   Metricas: {len(metricas)}"
    portada["B8"] = "Hojas"
    portada["B8"].font = Font(bold=True, color=MAR)
    for k, (n, d) in enumerate([("Fases", "Objetivo, resumen y hallazgos de cada fase"), ("Bitacora", "Cada paso de cada fase, coloreado por tipo"),
                                ("Metricas", "Todas las metricas con su interpretacion"), ("Imagenes", "Figuras numeradas con su explicacion"),
                                ("Corridas", "Historial de ejecuciones del pipeline")]):
        portada[f"B{9 + k}"] = n
        portada[f"C{9 + k}"] = d
        portada[f"B{9 + k}"].font = Font(bold=True, color=BORG)
    portada["B15"] = "Los datos de historial de la fase 12 y las personas de las fases 05 a 11 son simulados y asi se indica en cada figura."
    portada["B15"].font = Font(italic=True, color="8B6B4E")
    portada.column_dimensions["B"].width = 22
    portada.column_dimensions["C"].width = 70
    for r in range(1, 20):
        for c in "ABCDEFGH":
            portada[f"{c}{r}"].fill = PatternFill("solid", fgColor=PERLA)

    hoja("Fases", fases, BORG, dict(objetivo=50, resumen=60, hallazgos=70))
    hoja("Bitacora", bit, MAR, dict(detalle=55, interpretacion=50, accion=40, archivo=40), por_tipo=True)
    hoja("Metricas", metricas, "D98BA3", dict(interpretacion=70))
    hoja("Imagenes", imagenes, "9B86C9", dict(titulo=40, explicacion=80, archivo=40))
    hoja("Corridas", corr, "8B6B4E")
    wb.save(rutas.BITACORA / "bitacora_maestra.xlsx")
    print(f"Bitacora maestra: {len(bit)} filas, {len(imagenes)} imagenes, {len(metricas)} metricas")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--solo-bitacora" not in a:
        cid, tiempos = correr(a)
        print("\nTiempos")
        for n, t, rc in tiempos:
            print(f"  {n:45s} {t:7.1f} s  {'ok' if rc == 0 else 'ERROR'}")
    bitacora_maestra()
