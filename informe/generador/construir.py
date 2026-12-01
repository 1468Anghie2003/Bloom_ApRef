"""Arma el informe completo: python construir.py y despues node render.js."""
import os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import base
for parte in ("parte1.py", "parte2.py", "parte3.py", "parte4.py"):
    exec(open(parte, encoding="utf-8").read(), {"__name__": "parte", **{k: getattr(base, k) for k in dir(base) if not k.startswith("__")}})
salida_json = os.path.join(AQUI, "bloques.json")
base.guardar(salida_json)
docx = os.path.join(base.INF, "Informe_Bloom_MamaniCastroAngelaLuz.docx")
subprocess.run(["node", os.path.join(AQUI, "render.js"), salida_json, docx], check=True)
