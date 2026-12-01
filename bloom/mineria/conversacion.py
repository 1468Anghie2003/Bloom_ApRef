"""Asistente emocional sin internet: procesamiento de lenguaje natural por reglas y lexicos.

Pasos por mensaje:
  1. normalizar   minusculas, sin tildes, risas y emojis a palabras
  2. tokenizar    palabras y bigramas
  3. emociones    lexico de 14 emociones con negacion (no, nada, ni) e intensificadores (muy, super)
  4. temas        de que habla: examenes, trabajo, pasantia, familia, dinero, salud, iglesia, cachorros...
  5. intencion    saludo, desahogo, pedir consejo, contar un logro, agradecer, preguntar por su dia, despedida
  6. contexto     recuerda la conversacion del dia: emocion y tema anteriores y la ultima pregunta hecha
  7. respuesta    reflejo de lo dicho, una pregunta o sugerencia segun la emocion y datos reales del dia

Si el texto sugiere riesgo para su vida, la respuesta prioriza buscar ayuda inmediata.
"""
import random
import re
import unicodedata

from bloom.mineria import analitica as M


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    t = re.sub(r"\b(ja|je|ji|ha){2,}\w*", " risa ", t)
    t = re.sub(r"(.)\1{2,}", r"\1\1", t)  # siiii -> sii
    for e, w in {"😭": " llorar ", "😢": " triste ", "😊": " feliz ", "😁": " feliz ", "😡": " enojada ", "😴": " sueno ", "🥰": " amor ",
                 "❤": " amor ", "💪": " fuerte ", "😰": " ansiosa ", "😩": " agotada ", "✨": " bien ", ":(": " triste ", ":)": " feliz "}.items():
        t = t.replace(e, w)
    return re.sub(r"\s+", " ", t).strip()


# Cada emocion: palabras o frases cortas sin tildes. El peso es la intensidad base.
EMOCIONES = {
    "alegria": {"feliz": 1, "contenta": 1, "contento": 1, "alegre": 1, "bien": .6, "genial": 1.2, "excelente": 1.2, "super bien": 1.4, "increible": 1.2,
                "emocionada": 1.1, "risa": .8, "buen dia": 1, "me fue bien": 1.2, "lindo dia": 1.1, "divertido": .9, "bonito": .7},
    "tristeza": {"triste": 1.2, "llorar": 1.3, "llore": 1.3, "llorando": 1.4, "deprimida": 1.6, "desanimada": 1.1, "decaida": 1.1, "vacia": 1.3,
                 "mal": .8, "fatal": 1.3, "horrible": 1.2, "pena": 1, "extrano": .9, "extranar": .9, "nostalgia": .9},
    "ansiedad": {"ansiosa": 1.3, "ansiedad": 1.3, "nerviosa": 1.1, "nervios": 1.1, "estres": 1.3, "estresada": 1.3, "presion": 1, "agobiada": 1.4,
                 "abrumada": 1.4, "no me alcanza el tiempo": 1.3, "no llego": 1, "colapsada": 1.5, "tension": 1, "panico": 1.6, "atrasada": 1},
    "enojo": {"enojada": 1.3, "molesta": 1.1, "rabia": 1.4, "furiosa": 1.6, "harta": 1.3, "irritada": 1.1, "odio": 1.3, "injusto": 1, "fastidio": .9},
    "cansancio": {"cansada": 1.2, "cansancio": 1.2, "agotada": 1.5, "sueno": 1, "dormi poco": 1.3, "no dormi": 1.4, "sin energia": 1.3,
                  "rendida": 1.2, "muerta de sueno": 1.5, "exhausta": 1.5, "pesada": .6},
    "miedo": {"miedo": 1.3, "preocupada": 1.1, "preocupa": 1, "asustada": 1.3, "temor": 1.1, "no voy a poder": 1.3, "reprobar": 1.1, "insegura": 1},
    "gratitud": {"gracias": 1, "agradecida": 1.3, "bendecida": 1.3, "bendicion": 1.1, "agradezco": 1.2},
    "orgullo": {"logre": 1.3, "aprobe": 1.5, "cumpli": 1.2, "termine": 1.1, "lo hice": 1.2, "orgullosa": 1.4, "pase": .8, "saque buena nota": 1.5, "avance": .8},
    "soledad": {"sola": 1.2, "solita": 1.2, "nadie": 1, "aislada": 1.3, "me siento sola": 1.6, "sin amigos": 1.3},
    "calma": {"tranquila": 1.1, "en paz": 1.3, "relajada": 1.1, "serena": 1.1, "calmada": 1.1, "descansada": 1},
    "frustracion": {"frustrada": 1.4, "no me sale": 1.2, "no entiendo": 1, "no sirvo": 1.5, "fracaso": 1.4, "otra vez mal": 1.2, "inutil": 1.4},
    "culpa": {"culpa": 1.3, "culpable": 1.3, "debi": .8, "procrastine": 1.1, "perdi el tiempo": 1.1, "no hice nada": 1.2},
    "aburrimiento": {"aburrida": 1.1, "aburrido": 1, "sin ganas": 1, "monotono": .9},
    "amor": {"amor": 1, "enamorada": 1.3, "te quiero": 1.2, "cariño": 1, "abrazo": .8},
}
VALENCIA = {"alegria": 1, "gratitud": 1, "orgullo": 1, "calma": .8, "amor": .9, "tristeza": -1, "ansiedad": -.9, "enojo": -.9,
            "cansancio": -.6, "miedo": -.8, "soledad": -1, "frustracion": -.9, "culpa": -.7, "aburrimiento": -.3}
EMOJI = {"alegria": "feliz", "gratitud": "brillos", "orgullo": "fiesta", "calma": "aliviada", "amor": "enamorada", "tristeza": "llorando",
         "ansiedad": "ansiosa", "enojo": "enojada", "cansancio": "agotada", "miedo": "preocupada", "soledad": "abrazo", "frustracion": "pensativa",
         "culpa": "pensativa", "aburrimiento": "neutral"}
TEMAS = {
    "examenes": ["examen", "parcial", "final", "prueba", "nota", "reprob", "aprob", "exposicion", "defensa", "presentacion"],
    "universidad": ["u ", "universidad", "clase", "materia", "docente", "licenciada", "lic ", "tarea", "proyecto", "informe", "practica"],
    "trabajo": ["trabajo", "jefe", "turno", "oficina", "cliente"],
    "pasantia": ["pasantia", "instituto", "curso de excel"],
    "familia": ["mama", "papa", "hermana", "hermano", "familia", "abuela", "tia", "primo", "boda"],
    "amistades": ["amiga", "amigo", "amigas", "companera", "grupo"],
    "pareja": ["novio", "pareja", "enamorad"],
    "dinero": ["dinero", "plata", "pagar", "deuda", "gaste", "sueldo", "bs ", "bolivianos"],
    "salud": ["enferma", "dolor", "duele", "gripe", "fiebre", "medico", "cabeza", "estomago"],
    "sueno": ["dormi", "dormir", "sueno", "desvele", "insomnio", "madrugue"],
    "fe": ["iglesia", "dios", "orar", "ore", "culto", "fe ", "biblia"],
    "cachorros": ["canela", "nacho", "annia", "cachorr", "perrit", "perro"],
    "gym": ["gym", "gimnasio", "entrenar", "ejercicio"],
    "ingles": ["ingles", "english"],
}
TEMA_TXT = {"examenes": "los exámenes", "universidad": "la U", "trabajo": "el trabajo", "pasantia": "la pasantía", "familia": "tu familia",
            "amistades": "tus amistades", "pareja": "tu pareja", "dinero": "el dinero", "salud": "tu salud", "sueno": "el sueño", "fe": "la iglesia",
            "cachorros": "tus cachorros", "gym": "el gym", "ingles": "el inglés"}
RIESGO = ["suicid", "matarme", "quitarme la vida", "no quiero vivir", "no quiero seguir viviendo", "hacerme dano", "lastimarme", "desaparecer para siempre",
          "mejor muerta", "ya no quiero estar"]
NEGACION = {"no", "nunca", "nada", "ni", "tampoco", "sin"}
INTENSIF = {"muy": 1.5, "super": 1.5, "demasiado": 1.7, "bastante": 1.3, "re": 1.4, "tan": 1.3, "poco": .5, "un poco": .6, "algo": .7}


def emociones(t):
    """Devuelve {emocion: intensidad}. La negacion en las tres palabras previas apaga la emocion positiva y
    convierte a la contraria; los intensificadores multiplican."""
    pal = t.split()
    res = {}
    for emo, lex in EMOCIONES.items():
        for frase, peso in lex.items():
            for m in re.finditer(rf"(?<!\w){re.escape(frase)}(?!\w)", t):
                previas = re.split(r"[,.;:!?]", t[:m.start()])[-1].split()[-3:]
                f = 1.0
                for w in previas:
                    f *= INTENSIF.get(w, 1)
                if any(w in NEGACION for w in previas) and frase not in ("no me alcanza el tiempo", "no llego", "no dormi", "no entiendo", "no me sale",
                                                                          "no voy a poder", "no sirvo", "no hice nada"):
                    if VALENCIA[emo] > 0:
                        res["tristeza"] = res.get("tristeza", 0) + .6 * peso
                    else:
                        res["calma"] = res.get("calma", 0) + .3 * peso
                    continue
                res[emo] = res.get(emo, 0) + peso * f
    _ = pal
    return {k: round(min(3.0, v), 2) for k, v in sorted(res.items(), key=lambda x: -x[1])}


def temas(t):
    tt = f" {t} "
    return [k for k, ws in TEMAS.items() if any(w in tt for w in ws)]


def intencion(t):
    if any(r in t for r in RIESGO):
        return "riesgo"
    if re.search(r"\b(hola|buenas|buen dia|buenos dias|buenas noches|hey)\b", t) and len(t.split()) <= 4:
        return "saludo"
    if re.search(r"\b(chau|adios|hasta manana|me voy a dormir|nos vemos|bye)\b", t):
        return "despedida"
    if re.search(r"\b(gracias|te agradezco)\b", t):
        return "agradecer"
    if re.search(r"(que hago|que me recomiendas|ayudame|ayuda|como hago|consejo|no se que hacer|que deberia)", t):
        return "consejo"
    if re.search(r"(cuanta agua|cuanto estudie|como voy|mis puntos|que me falta|que tengo hoy|mi dia)", t):
        return "consulta"
    if re.search(r"\b(logre|aprobe|cumpli|termine|lo hice|saque)\b", t):
        return "logro"
    return "desahogo" if len(t.split()) > 6 else "estado"


SUGERENCIAS = {
    "ansiedad": ["Prueba esto: escribe las tres cosas que te preocupan y marca solo una para hoy. Lo demás espera.",
                 "Respira cuatro segundos, sostén cuatro y suelta en seis. Tres veces. Después elegimos un bloque corto de 30 minutos.",
                 "Cuando todo se junta, dividir ayuda. ¿Cuál es la entrega más cercana? Empecemos por ahí."],
    "tristeza": ["Está bien sentirse así. Hoy basta con lo esencial: agua, algo rico y dormir a tu hora.",
                 "Si te sirve, cuéntame qué pasó. Aquí no hay prisa.",
                 "Un mensaje a alguien de confianza puede aliviar mucho. ¿Hay alguien a quien quieras escribirle hoy?"],
    "cansancio": ["Tu cuerpo te está hablando. Bajo los avisos de hoy y te recuerdo dormir a las {dormir}.",
                  "Un bloque de estudio corto vale más que uno largo con sueño. Si hoy toca descansar, descansa.",
                  "Agua y una pausa de diez minutos sin pantalla, y vemos cómo sigues."],
    "enojo": ["Tiene sentido que te moleste. ¿Quieres contarme qué pasó o prefieres despejarte primero?",
              "A veces ayuda escribir todo sin filtro y después decidir qué hacer. Te leo."],
    "miedo": ["El miedo dice que te importa. Veamos qué depende de ti y armemos un paso pequeño.",
              "Si es por un examen, programo repasos cortos en los días previos. Solo dime la fecha."],
    "frustracion": ["No salir a la primera no dice nada de tu capacidad. ¿Qué parte exacta se trabó?",
                    "Cambiemos de estrategia: 25 minutos con un ejemplo resuelto y después lo intentas sola."],
    "culpa": ["Lo que no se hizo hoy se reorganiza. Tu agente ya mueve las tareas a otro hueco.",
              "Mejor un paso pequeño ahora que una culpa grande. ¿Diez minutos de algo sencillo?"],
    "soledad": ["Gracias por contármelo. Sentirse sola pesa. ¿Hay alguien con quien puedas hablar hoy, aunque sea un mensaje?",
                "Canela, Nacho y Annia te harían compañía ahora mismo. Y yo te escucho el tiempo que necesites."],
    "alegria": ["Qué lindo leer eso. Guardemos este día como prueba de lo que eres capaz.", "Ese ánimo se contagia. ¿Qué fue lo mejor del día?"],
    "orgullo": ["Lo lograste. Te lo ganaste con constancia.", "Celebrémoslo. ¿Qué hiciste distinto esta vez? Así lo repetimos."],
    "gratitud": ["Qué bonito que lo notes. Agradecer también descansa la mente.", "Gracias a ti por cuidarte."],
    "calma": ["Esa calma es valiosa. Aprovechémosla para un bloque de estudio tranquilo.", "Qué bien. Un día en paz también suma."],
    "amor": ["Qué lindo. Que ese cariño te acompañe hoy.", "El cariño también es descanso."],
    "aburrimiento": ["¿Probamos algo distinto? Un repaso con preguntas o un paseo corto con tus cachorros.", "A veces el aburrimiento pide una pausa con sentido. ¿Qué te gustaría hacer?"],
}
REFLEJO = {"examenes": "Con {t} encima, es normal sentirlo así.", "trabajo": "Entre {t} y lo demás, el día pesa.", "familia": "Lo que pasa con {t} toca de cerca.",
           "dinero": "Las preocupaciones por {t} cansan mucho.", "salud": "Cuando {t} no acompaña, todo cuesta más.", "sueno": "Dormir poco cambia todo el día.",
           "fe": "Qué bueno que tengas ese espacio en {t}.", "cachorros": "Tus cachorros son parte importante de tu día.", "pasantia": "La pasantía también exige.",
           "universidad": "La U pide mucho a la vez.", "amistades": "Lo que pasa con {t} importa.", "pareja": "Lo que sientes con tu pareja es importante.",
           "gym": "El gym también cuenta como cuidarte.", "ingles": "El inglés suma, aunque sea escuchando en el camino."}


def responder(texto, contexto, datos_dia, rng=random):
    """contexto: {'emocion': ultima, 'tema': ultimo, 'pregunta': ultima pregunta del asistente, 'nombre': ...}
    datos_dia: resumen real del dia (agua, estudio, dormir, examenes proximos)."""
    t = norm(texto)
    emo = emociones(t)
    tem = temas(t)
    inten = intencion(t)
    s = M.sentimiento(texto)
    if emo:
        s_emo = sum(VALENCIA[e] * v for e, v in emo.items()) / max(1.0, sum(emo.values()))
        s = max(-1, min(1, .5 * s + .5 * s_emo))
    principal = next(iter(emo), None)
    continua = bool(contexto.get("pregunta")) and not emo and not tem and inten in ("estado", "desahogo")
    if continua and contexto.get("emocion"):
        principal = contexto["emocion"]
    tema = tem[0] if tem else (contexto.get("tema") if continua else None)
    nombre = contexto.get("nombre", "")
    partes, pregunta, accion = [], None, None

    if inten == "riesgo":
        txt = ("Lo que me cuentas es muy importante y quiero que estés a salvo. Por favor, habla ahora con alguien de confianza o llama a emergencias. "
               "No tienes que pasar por esto sola. Si quieres, te acompaño mientras escribes ese mensaje.")
        return dict(respuesta=txt, emociones=emo, temas=tem, intencion=inten, sentimiento=round(s, 3), emoji="abrazo", pregunta=None,
                    accion="pausar_avisos", principal="tristeza")
    if inten == "saludo":
        partes.append(rng.choice([f"Hola, {nombre}. ¿Cómo va tu día?", f"Hola, {nombre}. Cuéntame, ¿cómo te sientes ahora?"]))
        pregunta = "estado"
    elif inten == "despedida":
        partes.append(rng.choice(["Descansa. Mañana seguimos.", f"Que descanses, {nombre}. Lo de hoy ya cuenta."]))
    elif inten == "agradecer" and not emo.keys() - {"gratitud"}:
        partes.append(rng.choice(["Para eso estoy.", "Con gusto. Me alegra acompañarte."]))
    elif inten == "consulta":
        d = datos_dia
        partes.append(f"Hoy llevas {d.get('agua', 0)} de {d.get('agua_meta', 8)} vasos de agua, {d.get('estudio_min', 0)} de {d.get('estudio_meta', 90)} minutos de estudio "
                      f"y {d.get('puntos', 0)} puntos.")
        if d.get("examen_proximo"):
            partes.append(f"Tu próximo examen: {d['examen_proximo']}.")
    else:
        if tema and tema in REFLEJO and principal and VALENCIA.get(principal, 0) < 0:
            partes.append(REFLEJO[tema].format(t=TEMA_TXT.get(tema, tema)))
        if principal:
            if continua:
                partes.append(rng.choice(["Gracias por contarme más.", "Te entiendo mejor ahora."]))
            ops = [x for x in SUGERENCIAS.get(principal, SUGERENCIAS["calma"]) if "examen" not in x or tema == "examenes"] or SUGERENCIAS["calma"]
            if tema in ("salud", "familia") and VALENCIA.get(principal, 0) < 0:
                ops = ["Cuando alguien que quieres no está bien, preocuparse es natural. ¿Cómo está hoy?",
                       "Cuidar a los tuyos también cansa. Hoy te pido lo mínimo: agua, comer bien y dormir a tu hora."]
            fr = rng.choice(ops)
            partes.append(fr.format(dormir=datos_dia.get("dormir", "22:30")))
            if "?" not in fr and VALENCIA.get(principal, 0) < 0:
                pregunta = principal
                partes.append(rng.choice(["¿Qué fue lo que más pesó hoy?", "¿Quieres que ajuste algo de tu semana?", "¿Qué necesitarías ahora mismo?"]))
            if len(emo) > 1:
                otras = [e for e in list(emo)[1:3]]
                partes.append(f"También noto {' y '.join(o.replace('alegria', 'alegría').replace('frustracion', 'frustración') for o in otras)} en lo que escribes.")
        elif tema:
            partes.append(f"Te leo sobre {TEMA_TXT.get(tema, tema)}. ¿Cómo te hace sentir eso?")
            pregunta = "estado"
        else:
            partes.append(rng.choice(["Gracias por contarme. ¿Cómo te sientes con eso?", "Anotado. ¿Y tú cómo estás por dentro?"]))
            pregunta = "estado"
        if inten == "consejo" and principal and VALENCIA.get(principal, 0) < 0 and datos_dia.get("examen_proximo"):
            partes.append(f"Tu agente ya tiene repasos antes de {datos_dia['examen_proximo']}.")
    if principal in ("cansancio", "tristeza", "ansiedad", "soledad") and max(emo.values(), default=0) >= 1.2:
        accion = "suavizar_avisos"
        partes.append("Hoy bajo la frecuencia de avisos para darte espacio.")
    if principal and VALENCIA.get(principal, 0) < 0 and datos_dia.get("agua", 0) < datos_dia.get("agua_meta", 8) / 2 and inten != "consulta" and len(partes) < 4:
        partes.append(f"Llevas {datos_dia.get('agua', 0)} vasos de agua; uno ahora puede ayudar.")
    emoji = EMOJI.get(principal) or ("feliz" if s > .3 else "neutral" if s > -.15 else "pensativa")
    if principal in ("alegria", "orgullo") and max(emo.values(), default=0) >= 1.6:
        emoji = "radiante" if principal == "alegria" else "fiesta"
    return dict(respuesta=" ".join(partes), emociones=emo, temas=tem, intencion=inten, sentimiento=round(s, 3), emoji=emoji,
                pregunta=pregunta, accion=accion, principal=principal)
