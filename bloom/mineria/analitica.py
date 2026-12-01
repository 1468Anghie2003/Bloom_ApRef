"""Mineria de datos dentro de la app: sentimiento, anomalias y pronostico."""
import math
import re
import unicodedata

POS = {"bien": 1, "feliz": 2, "contenta": 2, "contento": 2, "genial": 2, "excelente": 2, "logre": 2, "avance": 1.5,
       "avanze": 1.5, "tranquila": 1, "tranquilo": 1, "descanse": 1, "motivada": 2, "motivado": 2, "orgullosa": 2,
       "productiva": 2, "productivo": 2, "bonito": 1, "lindo": 1, "rico": 1, "termine": 1.5, "aprobe": 2, "gracias": 1,
       "energia": 1, "paz": 1.5, "alegre": 2, "mejor": 1, "super": 1, "chevere": 1.5, "lista": 0.5, "cumpli": 2}
NEG = {"cansada": -1.5, "cansado": -1.5, "agotada": -2, "agotado": -2, "mal": -1.5, "triste": -2, "estresada": -2,
       "estresado": -2, "estres": -2, "frustrada": -2, "preocupada": -1.5, "ansiosa": -2, "dormi poco": -2, "sueno": -1,
       "aburrida": -1, "enferma": -2, "dolor": -1.5, "tarde": -0.5, "no pude": -1.5, "fatal": -2.5, "horrible": -2.5,
       "atrasada": -1.5, "pesado": -1, "dificil": -1, "llore": -2, "enojada": -2, "molesta": -1.5, "flojera": -1}
NEGACION = {"no", "nunca", "nada", "ni"}
INTENSIF = {"muy": 1.5, "super": 1.5, "demasiado": 1.7, "bastante": 1.3, "re": 1.4, "poco": 0.5}
EMOJI = {"😊": 1.5, "😁": 2, "🥰": 2, "❤": 1.5, "💪": 1.5, "✨": 1, "😢": -2, "😭": -2, "😴": -1, "😩": -2, "😡": -2}


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def sentimiento(texto):
    """Lexico en espanol con negaciones e intensificadores. Devuelve un valor entre -1 y 1."""
    if not texto:
        return 0.0
    puntaje = sum(v for e, v in EMOJI.items() if e in texto)
    t = _norm(texto)
    for frase in ("dormi poco", "no pude"):
        if frase in t:
            puntaje += NEG[frase]
            t = t.replace(frase, " ")
    palabras = re.findall(r"[a-zñ]+", t)
    for i, p in enumerate(palabras):
        v = POS.get(p, NEG.get(p, 0))
        if not v:
            continue
        ventana = palabras[max(0, i - 3):i]
        if any(w in NEGACION for w in ventana):
            v = -0.7 * v
        for w in ventana[-1:]:
            v *= INTENSIF.get(w, 1)
        puntaje += v
    return max(-1.0, min(1.0, math.tanh(puntaje / 3)))


RASGOS = ["puntos", "agua", "estudio", "tareas", "sueno", "animo", "ignorados"]


def anomalias(dias):
    """Marca dias atipicos. Con 14 dias o mas usa Isolation Forest, si no, puntaje z."""
    if len(dias) < 5:
        return {}
    X = [[float(d.get(k) or 0) for k in RASGOS] for d in dias]
    if len(dias) >= 14:
        try:
            from sklearn.ensemble import IsolationForest
            mod = IsolationForest(contamination=0.1, random_state=0).fit(X)
            pred = mod.predict(X)
            return {d["fecha"]: int(p == -1) for d, p in zip(dias, pred)}
        except ImportError:
            pass
    n = len(X)
    medias = [sum(c) / n for c in zip(*X)]
    desv = [max(1e-9, math.sqrt(sum((x - m) ** 2 for x in c) / n)) for c, m in zip(zip(*X), medias)]
    salida = {}
    for d, fila in zip(dias, X):
        z = max(abs((x - m) / s) for x, m, s in zip(fila, medias, desv))
        salida[d["fecha"]] = int(z > 2.2)
    return salida


def pronostico(serie, pasos=7, alfa=0.4, beta=0.2):
    """Suavizado exponencial de Holt para proyectar los puntos de los proximos dias."""
    if len(serie) < 3:
        return [serie[-1] if serie else 0] * pasos
    nivel, tend = serie[0], serie[1] - serie[0]
    for y in serie[1:]:
        ant = nivel
        nivel = alfa * y + (1 - alfa) * (nivel + tend)
        tend = beta * (nivel - ant) + (1 - beta) * tend
    return [max(0, round(nivel + (i + 1) * tend, 1)) for i in range(pasos)]
