"""Piezas para escribir el informe como una lista de bloques que despues render.js convierte en Word."""
import json, os, re, csv
from tildes import tildes

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INF = os.path.join(RAIZ, "informe")
CAP = os.path.join(INF, "capturas")
ANO = os.path.join(INF, "capturas_anotadas")
SAL = os.path.join(RAIZ, "salidas")
B = []
CONT = {"fig": 0, "tab": 0}


def limpiar(t):
    """Texto de los manifiestos: tildes y sin punto y coma ni parentesis ni guiones largos."""
    t = tildes(t)
    t = t.replace(" ; ", ". ").replace("; ", ". ").replace(";", ".")
    t = re.sub(r"\.\s+([a-záéíóúñ])", lambda m: ". " + m.group(1).upper(), t)
    t = re.sub(r"\s*\(([^()]*)\)", r", \1", t)
    t = t.replace(" — ", ", ").replace("—", ", ").replace("...", ".").replace("…", ".")
    return t.strip()


def h1(t, salto=True): B.append(dict(t="h1", x=t, salto=salto))
def h2(t): B.append(dict(t="h2", x=t))
def h3(t): B.append(dict(t="h3", x=t))
def p(t, sangria=True): B.append(dict(t="p", x=t, sangria=sangria))
def ps(*ts):
    for t in ts:
        p(t)
def lista(items, num=False): B.append(dict(t="lista", items=list(items), num=num))
def salto(): B.append(dict(t="salto"))
def formula(t, nota=None): B.append(dict(t="formula", x=t, nota=nota))
def destacado(t): B.append(dict(t="destacado", x=t))
def prox_fig(): return CONT["fig"] + 1
def prox_tab(): return CONT["tab"] + 1


def fig(ruta, titulo, nota="", ancho=15.5, alto_max=20):
    if not os.path.exists(ruta):
        print("FALTA", ruta)
        return None
    from PIL import Image
    im = Image.open(ruta)
    if os.path.getsize(ruta) > 350_000:
        # copia liviana para el Word: JPEG de buena calidad, maximo 1900 px de ancho
        cache = os.path.join(INF, ".cache_img")
        os.makedirs(cache, exist_ok=True)
        dest = os.path.join(cache, os.path.basename(os.path.dirname(ruta)) + "_" + os.path.splitext(os.path.basename(ruta))[0] + ".jpg")
        if not os.path.exists(dest) or os.path.getmtime(dest) < os.path.getmtime(ruta):
            c = im.convert("RGB")
            if c.width > 1900:
                c = c.resize((1900, round(c.height * 1900 / c.width)), Image.LANCZOS)
            c.save(dest, "JPEG", quality=86, optimize=True)
        ruta = dest
        im = Image.open(ruta)
    w, h = im.size
    CONT["fig"] += 1
    B.append(dict(t="fig", ruta=ruta, titulo=titulo, nota=nota, ancho=ancho, alto_max=alto_max, n=CONT["fig"], w=w, h=h))
    return CONT["fig"]


def tabla(titulo, cols, filas, nota="", anchos=None, peq=False):
    CONT["tab"] += 1
    B.append(dict(t="tabla", titulo=titulo, cols=cols, filas=[[str(c) for c in f] for f in filas], nota=nota, anchos=anchos, peq=peq, n=CONT["tab"]))
    return CONT["tab"]


def codigo(lineas, archivo=None, desde=1, titulo=None):
    if isinstance(lineas, str):
        lineas = lineas.rstrip("\n").split("\n")
    B.append(dict(t="codigo", lineas=lineas, archivo=archivo, desde=desde, titulo=titulo))


def leer_csv(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def manifiesto(n):
    return json.load(open(os.path.join(SAL, f"fase_{n:02d}", "manifest.json"), encoding="utf-8"))


def fuente_funcion(ruta_rel, nombre):
    """Codigo fuente exacto de una funcion o clase, con su numero de linea, para citarlo en el informe."""
    import ast
    ruta = os.path.join(RAIZ, ruta_rel)
    src = open(ruta, encoding="utf-8").read()
    arbol = ast.parse(src)
    lineas = src.split("\n")
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and nodo.name == nombre:
            ini = nodo.lineno - 1 - len(nodo.decorator_list)
            return lineas[ini:nodo.end_lineno], ini + 1
    raise KeyError(nombre)


def cod_fun(ruta_rel, nombre, max_lineas=70):
    l, d = fuente_funcion(ruta_rel, nombre)
    if len(l) > max_lineas:
        l = l[:max_lineas] + [f"    # ... continua, el codigo completo esta en el Anexo A ({ruta_rel})"]
    codigo(l, ruta_rel, d)


def cod_lineas(ruta_rel, a, b):
    l = open(os.path.join(RAIZ, ruta_rel), encoding="utf-8").read().split("\n")
    codigo(l[a - 1:b], ruta_rel, a)


def guardar(ruta):
    json.dump(B, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("bloques", len(B), "figuras", CONT["fig"], "tablas", CONT["tab"])
