"""Restaura tildes en textos ASCII de los manifiestos usando la lista de frecuencias del español."""
import re, unicodedata, json, gzip, importlib.resources as R
from spellchecker import SpellChecker
sp = SpellChecker(language="es")
freq = sp.word_frequency.dictionary
def sin(t): return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
mapa = {}
for w, f in freq.items():
    s = sin(w)
    if s != w and (s not in mapa or f > freq.get(mapa[s], 0)):
        mapa[s] = w
EXTRA = {"anomalia": "anomalía", "anomalias": "anomalías", "politica": "política", "politicas": "políticas", "metrica": "métrica", "metricas": "métricas",
         "codiciosa": "codiciosa", "heuristica": "heurística", "semanticamente": "semánticamente", "simulacion": "simulación", "epsilon": "épsilon"}
def tildes(t):
    def f(m):
        w = m.group(0); lw = w.lower()
        if lw in freq and lw not in EXTRA: return w
        r = EXTRA.get(lw) or mapa.get(lw)
        if not r: return w
        return r.capitalize() if w[0].isupper() else r
    return re.sub(r"[A-Za-zñÑ]+", f, t)
if __name__ == "__main__":
    print(tildes("La exploracion inicial produce muchos castigos; el calendario de epsilon los reduce rapido. Prediccion y valor del estado tambien. Despues esta aqui."))
