from base import *
import glob

C = lambda n: os.path.join(CAP, n + ".png")
R = {r["politica"]: r for r in leer_csv(os.path.join(SAL, "fase_08", "datos", "resumen_politicas.csv"))}
NOM = {"qlearning": "Q-learning", "sarsa": "SARSA", "esarsa": "Expected SARSA", "dynaq": "Dyna-Q", "reglas": "Reglas fijas", "reglas_ts": "Reglas con bandido",
       "aleatorio": "Azar", "silencio": "Silencio", "codiciosa": "Heurística codiciosa", "primero_libre": "Primer hueco libre", "aleatoria": "Azar"}
f = lambda x, d=2: f"{float(x):,.{d}f}".replace(",", " ").replace(".", ",")

h1("8. Resultados y discusión")
h2("8.1 Comparación de políticas del coach")
p("La Tabla siguiente resume las ocho políticas evaluadas sobre las mismas 300 personas de prueba. El retorno es la suma semanal de premios y castigos. "
  "Las demás columnas ayudan a entender de dónde sale esa suma.")
tabla("Resultados del coach en personas de prueba", ["Política", "Retorno", "IC 95 %", "Estudio min", "Días durmiendo a tiempo", "Avisos por día", "Más tarde por semana", "Cumplimiento"],
      [[NOM[k], f(r["retorno"]), f"{f(r['ic_bajo'], 1)} a {f(r['ic_alto'], 1)}", f(r["minutos_estudio"], 0), f(r["sueno_ok"]), f(r["avisos_dia"]), f(r["mas_tarde"]),
        f"{float(r['cumplimiento']) * 100:.0f} %".replace(".", ",")] for k, r in R.items()],
      anchos=[1.6, 0.9, 1.3, 0.9, 1.1, 0.9, 1, 1], peq=True,
      nota="Promedios por persona en dos semanas de evaluación. Los algoritmos de refuerzo promedian sus tres semillas. El intervalo se obtuvo con 2 000 remuestreos bootstrap.")
ps(f"Los cuatro algoritmos de refuerzo superan a todas las referencias. Q-learning obtiene {f(R['qlearning']['retorno'])} puntos frente a {f(R['reglas']['retorno'])} de las "
   f"reglas fijas. La diferencia no viene de avisar más: Q-learning envía {f(R['qlearning']['avisos_dia'])} avisos por día contra {f(R['reglas']['avisos_dia'])} de las reglas, "
   f"y recibe {f(R['qlearning']['mas_tarde'])} Más tarde por semana contra {f(R['reglas']['mas_tarde'])}. Su ventaja está en elegir mejor el momento, lo que se ve en el "
   f"cumplimiento: {float(R['qlearning']['cumplimiento']) * 100:.0f} % de sus avisos terminan en Listo, contra {float(R['reglas']['cumplimiento']) * 100:.0f} % de las reglas.",
   f"Las reglas con bandido logran más minutos de estudio, {f(R['reglas_ts']['minutos_estudio'], 0)}, porque insisten siempre a la misma hora. El costo es alto: "
   f"provocan {f(R['reglas_ts']['mas_tarde'])} Más tarde por semana, más que cualquier agente, y su retorno queda por debajo. Dyna-Q es el algoritmo que menos molesta, "
   f"pero también el que menos logra, porque su modelo memoriza respuestas que en personas tan variables no se repiten.")
h2("8.2 Pruebas estadísticas")
pr = leer_csv(os.path.join(SAL, "fase_08", "datos", "pruebas.csv"))
def num(x):
    try:
        v = float(x)
    except ValueError:
        return ""
    if v != v:
        return "no aplica"
    return f"{v:.2e}".replace(".", ",") if abs(v) < 1e-3 else f(v, 3)
tabla("Pruebas estadísticas de la fase 8", ["Comparación", "Prueba", "p", "Mejora media", "% personas mejor", "d de Cohen"],
      [[" vs ".join(NOM.get(x, x) for x in r["comparacion"].split(" vs ")), r["prueba"], num(r["p_valor"]), num(r["mejora_media"]),
        num(r["pct_personas_mejor"]), num(r["d_cohen"])] for r in pr], anchos=[2.4, 1.5, 1, 1, 1, 0.9], peq=True,
      nota="Contra las referencias se usó Wilcoxon pareado persona por persona con la mejor semilla de Q-learning. Entre algoritmos se usó Welch sobre las medias de las tres semillas.")
ps("Contra las cuatro referencias las diferencias son significativas con valores p muy pequeños. Entre algoritmos la situación es otra. Q-learning supera a SARSA y a Dyna-Q "
   "con diferencias significativas, pero frente a Expected SARSA la diferencia de 0,37 puntos no lo es. Por eso el ganador no se decidió solo con el retorno: "
   "se aplicó la regla fijada de antemano, y Q-learning gana el desempate por provocar menos Más tarde.",
   "En la vista Proceso la matriz de valores p repite estas pruebas con Wilcoxon persona por persona, promediando las tres semillas de cada algoritmo. Las "
   "conclusiones coinciden: SARSA y Dyna-Q quedan por debajo con diferencia significativa y Expected SARSA empata.")
h2("8.3 Por qué ganó Q-learning")
for k, t in enumerate(["Retorno de los cuatro algoritmos.", "Valores p de Q-learning frente a cada rival.", "Retorno contra Más tarde. Abajo a la izquierda es mejor."]):
    fig(C(f"P11_porque_{k}"), f"Paso {k + 1} de la justificación del ganador", t, alto_max=9)
ps("La explicación teórica acompaña a los números. Q-learning aprende el valor de actuar bien desde el estado siguiente, sin cargar con el costo de su propia "
   "exploración. SARSA, al ser on-policy, aprende que avisar en ciertas horas es arriesgado porque a veces su propia exploración lo lleva a molestar, y se "
   "vuelve más conservador de lo necesario. En la fase 6 se vio lo mismo en el modelo exacto: SARSA quedó más lejos de V* que Q-learning. En la aplicación, "
   "donde la exploración baja a 0,05, el riesgo que preocupa a SARSA casi no existe, y por eso la política de Q-learning rinde mejor.")
h2("8.4 Resultados del planificador")
ev = leer_csv(os.path.join(SAL, "fase_11", "datos", "evaluacion_por_semana.csv"))
from collections import defaultdict
dd = defaultdict(list)
for r in ev:
    dd[r["politica"]].append(r)
media = lambda l, k: sum(float(x[k]) for x in l) / len(l)
tabla("Planificador frente a otras formas de organizar la semana", ["Política", "Retorno", "Colocadas", "Cumplidas", "Sin lugar", "Estudio min", "Prob. media de cumplir"],
      [[NOM.get(k, k), f(media(l, "retorno")), f(media(l, "colocadas"), 1), f(media(l, "cumplidas"), 1), f(media(l, "sin_lugar"), 1), f(media(l, "estudio_min"), 0),
        f"{media(l, 'prob_media') * 100:.1f} %".replace(".", ",")] for k, l in sorted(dd.items(), key=lambda kv: -media(kv[1], "retorno"))],
      anchos=[1.8, 1, 1, 1, 1, 1, 1.2], peq=True)
p("Q-learning organiza mejor la semana que las heurísticas, con una ventaja pequeña pero significativa sobre la heurística codiciosa. La diferencia aumenta "
  "cuando la semana cambia: al agregar un examen, el agente adelanta repasos en los días previos y al agregar un evento mueve lo que choca sin dejar huecos inútiles.")
h2("8.5 Resultados de minería de datos")
tabla("Resultados de las técnicas de minería", ["Técnica", "Resultado", "Lectura"], [
    ["K-means, k = 6", "Silueta 0,794", "Grupos compactos y bien separados. Seis tipos de día con nombre claro."],
    ["HDBSCAN", "14 grupos y 5,6 % de ruido", "Divide más fino. Se usó como contraste."],
    ["Isolation Forest", "Exhaustividad 1,0 y precisión 0,889", "Encuentra todos los días atípicos con pocas falsas alarmas."],
    ["Holt", "Error absoluto medio 34,69", "Más error que repetir la semana anterior, 21,61. Se muestra como tendencia, no como predicción exacta."],
    ["Sentimiento por léxico", "Exactitud 0,944 y F1 0,942", "Suficiente para ajustar el ánimo del estado."],
], anchos=[1.8, 2.2, 3.8])
p("El pronóstico de Holt no superó a la regla simple de repetir la semana anterior. Se dejó en la aplicación porque muestra la tendencia, pero el informe lo reporta tal como salió.")
h2("8.6 Respuesta a la pregunta de investigación")
destacado("Sí. Un agente Q-learning entrenado con personas simuladas logra 11,78 puntos más por semana que una aplicación de recordatorios fijos, con menos de la "
          "mitad de respuestas Más tarde, y mejora al 70 % de personas que nunca vio. El planificador también supera a las heurísticas, con una ventaja menor.")

# ---------------------------------------------------------------- 9 github
h1("9. Repositorio y enlaces")
h2("9.1 Enlaces del proyecto")
tabla("Enlaces del proyecto", ["Recurso", "Enlace"], [
    ["Repositorio en GitHub", "https://github.com/1468Anghie2003/Bloom_ApRef"],
    ["Dashboard de la vista Proceso publicado", "https://1468anghie2003.github.io/Bloom_ApRef/"],
], anchos=[3, 4.8], nota="El repositorio contiene el código, los modelos y las salidas. El dashboard es la vista Proceso funcionando en el navegador, sin instalar nada.")
p("El primer enlace lleva al código completo. El segundo abre la vista Proceso con sus doce fases, demostraciones, gráficos interactivos, resultados, conclusiones y bitácora. "
  "Funciona en cualquier navegador y se puede abrir desde el teléfono.")
h2("9.2 El dashboard publicado")
p("Bloom es una aplicación local: su servidor de Flask corre en la computadora de la usuaria y por eso no se puede dejar encendido dentro de GitHub. Para que la docente pueda "
  "ver el trabajo sin instalar Python se publicó una versión estática de la vista Proceso en GitHub Pages. Se genera con el script `publicar/crear_pagina_publica.py`, que deja el resultado en la carpeta `docs/` del repositorio.")
tabla("Cómo se reemplaza cada parte del servidor en la versión publicada", ["Parte de la vista Proceso", "En la aplicación local", "En el dashboard publicado"], [
    ["Datos de las fases, bitácora y código resaltado", "El servidor lee las salidas y responde en la API.", "Los mismos datos se guardaron como archivos JSON dentro de `docs/datos_estaticos/`."],
    ["Imágenes y GIF de cada fase", "El servidor las entrega desde `salidas/`.", "Se copiaron a `docs/salidas/` con la misma estructura."],
    ["Demostraciones de las doce fases", "Se calculan en el navegador con los datos de cada fase.", "Funcionan igual, porque solo necesitan los datos ya guardados."],
    ["Entrenamiento en vivo de Q-learning y SARSA", "El servidor entrena de verdad y transmite el avance.", "Repite una corrida real grabada. Hay una grabación por cada opción de 6 000, 12 000 y 20 000 semanas."],
    ["Planificación en vivo", "El servidor calcula el plan con la tabla Q final.", "Usa los 16 planes posibles, ya calculados con esa misma tabla, uno por cada combinación de los cuatro interruptores."],
    ["Coach, Mi semana, finanzas y ánimo", "Funcionan con la cuenta de cada persona.", "No se publican, porque guardan datos personales."],
], anchos=[2.4, 2.7, 2.9], peq=True, nota="La versión publicada es de solo lectura. Las diferencias están indicadas en un aviso dentro de la propia página.")
n = fig(os.path.join(INF, "capturas", "P01_publicada_inicio.png"), "Inicio del dashboard publicado en GitHub Pages",
        "Es la misma vista Proceso de la aplicación, abierta desde la dirección pública. El aviso inferior aclara que es una versión de solo lectura.")
n = fig(os.path.join(INF, "capturas", "P02_publicada_entrenamiento.png"), "Entrenamiento en vivo en el dashboard publicado",
        "Repite una corrida real de Q-learning y SARSA grabada con la misma función que usa el servidor local. Las curvas, la prueba en 12 personas nuevas y las acciones aparecen como en la aplicación.")
n = fig(os.path.join(INF, "capturas", "P03_publicada_plan.png"), "Planificación en vivo en el dashboard publicado",
        "Con el interruptor Evento y el interruptor Examen activados, la página muestra el plan precalculado para esa combinación. Los bloques con borde punteado son los que colocó el agente.")
h2("9.3 Cómo se publicó")
lista([
    "Se creó el repositorio `Bloom_ApRef` como público en la cuenta de GitHub de la autora.",
    "Se subió el proyecto con Git Bash, con el `.gitignore` que deja fuera todo lo personal.",
    "En Settings, Pages, se eligió Deploy from a branch, rama main y carpeta /docs.",
    "GitHub entregó la dirección del dashboard. Se probó en el navegador y se copió a la tabla de enlaces.",
], num=True)
p("Si se cambia algo de la aplicación o se vuelve a entrenar, se ejecuta de nuevo `python publicar/crear_pagina_publica.py`, se hace commit de `docs/` y el dashboard se actualiza solo.")
h2("9.4 Qué se sube y qué no")
ps("El archivo `.gitignore` deja fuera todo lo personal: la carpeta `_privado` con los documentos entregados, la base de datos de `app/datos`, la configuración "
   "local del usuario, las claves iniciales y el entorno virtual. Quien descargue el repositorio no ve contraseñas, récord, notas, finanzas ni mensajes.",
   "Sí quedan en el repositorio el perfil base de rutina y las ofertas de horarios convertidas a JSON, que solo tienen materias, paralelos, docentes y aulas, "
   "que son datos públicos de la carrera. Otra persona puede crear su perfil, cambiar la rutina en Mi semana, subir su propio PDF de horarios y su récord, "
   "y el agente empieza a aprender de ella.")
tabla("Archivos que no se suben al repositorio", ["Ruta", "Motivo"], [
    ["_privado/", "Documentos personales: horarios, récord e imágenes."],
    ["app/datos/", "Base de datos con casillas, ánimo, finanzas y avisos."],
    ["config/usuario_local.json y config/*.local.txt", "Usuario de la laptop y clave inicial."],
    [".venv/, __pycache__/", "Entorno y archivos temporales de Python."],
    ["resultados.zip", "Copia comprimida de modelos y salidas para instalar sin entrenar."],
], anchos=[3.2, 4.6])
h2("9.5 Comandos para subirlo con Git Bash")
codigo(["cd ~/Desktop/ApRefuerzo/Bloom", "git init", "git add .", "git status            # revisar que no aparezcan _privado ni app/datos",
        'git commit -m "Bloom: coach y planificador con aprendizaje por refuerzo"', "git branch -M main",
        "git remote add origin https://github.com/1468Anghie2003/Bloom_ApRef.git", "git push -u origin main"], "Comandos en Git Bash")
p("El repositorio es público, de modo que cualquier persona con el enlace puede verlo, descargarlo y usarlo con sus propios datos. GitHub Pages gratuito exige repositorio público.")

# ---------------------------------------------------------------- 10 conclusiones
h1("10. Conclusiones")
lista([
    "El aprendizaje por refuerzo mejora a un sistema de recordatorios fijos en el problema planteado. Q-learning logró 47,11 puntos por semana contra 35,46, con una diferencia significativa y un tamaño de efecto medio, y redujo los Más tarde de 8,91 a 3,66 por semana.",
    "La elección entre SARSA y Q-learning se resolvió con métricas. Q-learning superó a SARSA con diferencia significativa. Frente a Expected SARSA empató y ganó por la regla fijada de antemano, al molestar menos.",
    "Resolver primero un modelo pequeño con Bellman dio una referencia exacta. Mostró que Q-learning se acerca más al valor óptimo y que SARSA valora la política que explora, tal como dice la teoría.",
    "Las reglas que no se pueden romper funcionan mejor en la máscara de acciones que como castigos. En miles de semanas evaluadas el agente nunca pasó de seis avisos por día ni avisó en clase.",
    "La minería de datos y el refuerzo se complementan. K-means define el tipo de día que entra al estado, el sentimiento ajusta el ánimo e Isolation Forest y Holt describen el historial.",
    "El planificador supera a las heurísticas con una ventaja pequeña, y su valor práctico está en reorganizar la semana ante exámenes y eventos sin intervención manual.",
    "La aplicación funciona sin internet, arranca con Windows, respeta el sueño y las clases, y sigue aprendiendo con las respuestas reales. Cada fase quedó documentada con imágenes, métricas y bitácora.",
], num=True)

h1("11. Limitaciones")
lista([
    "Las personas de entrenamiento y de prueba son simuladas. El modelo de respuesta se construyó con supuestos razonables pero no con datos de muchas personas reales.",
    "El historial de 112 días y uno de los dos días previos de la aplicación son simulados.",
    "Los agentes son tabulares. Con más variables en el estado la tabla crecería demasiado y habría que pasar a aproximación de funciones.",
    "El lector de PDF está ajustado al formato del sistema de la Carrera de Informática. Un formato distinto puede necesitar nuevas reglas.",
    "No se encontró publicado el calendario académico ni las mallas oficiales de otras menciones. Las fechas se cargan a mano y las otras menciones usan una plantilla.",
    "El pronóstico de Holt tuvo más error que repetir la semana anterior.",
    "Las notificaciones de Windows y los sonidos dependen de la configuración del sistema operativo de cada computadora.",
])

h1("12. Recomendaciones y trabajo futuro")
lista([
    "Usar la aplicación varias semanas y reentrenar con las respuestas reales guardadas en la base de datos, comparando la política aprendida con la de simulación.",
    "Probar aproximación de funciones, por ejemplo una red pequeña como en DQN (Mnih et al., 2015), para agregar más variables al estado sin que la tabla explote.",
    "Hacer un estudio con varias personas reales bajo un diseño de microaleatorización, como en los trabajos de salud móvil (Klasnja et al., 2015; Liao et al., 2020).",
    "Agregar al lector de PDF otros formatos de horarios y validar con ofertas de más gestiones.",
    "Conectar el calendario académico oficial cuando la universidad lo publique para programar exámenes y sorteos sin carga manual.",
    "Reemplazar el pronóstico de Holt por un modelo que considere la semana, ya que el historial tiene un patrón semanal fuerte.",
])

# ---------------------------------------------------------------- referencias
h1("Referencias")
refs = [
    "American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000",
    "Ankerst, M., Breunig, M. M., Kriegel, H.-P., & Sander, J. (1999). OPTICS: Ordering points to identify the clustering structure. *ACM SIGMOD Record, 28*(2), 49–60. https://doi.org/10.1145/304181.304187",
    "Arthur, D., & Vassilvitskii, S. (2007). k-means++: The advantages of careful seeding. En *Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms* (pp. 1027–1035). SIAM.",
    "Bellman, R. (1957). *Dynamic programming*. Princeton University Press.",
    "Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. En *Advances in Knowledge Discovery and Data Mining* (pp. 160–172). Springer. https://doi.org/10.1007/978-3-642-37456-2_14",
    "Cohen, J. (1988). *Statistical power analysis for the behavioral sciences* (2nd ed.). Lawrence Erlbaum Associates.",
    "Efron, B., & Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Chapman & Hall.",
    "Grinberg, M. (2018). *Flask web development* (2nd ed.). O'Reilly Media.",
    "Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del Río, J. F., Wiebe, M., Peterson, P., … Oliphant, T. E. (2020). Array programming with NumPy. *Nature, 585*(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2",
    "Holt, C. C. (2004). Forecasting seasonals and trends by exponentially weighted moving averages. *International Journal of Forecasting, 20*(1), 5–10. https://doi.org/10.1016/j.ijforecast.2003.09.015",
    "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90–95. https://doi.org/10.1109/MCSE.2007.55",
    "Hutto, C. J., & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. En *Proceedings of the International AAAI Conference on Web and Social Media, 8*(1), 216–225.",
    "Jolliffe, I. T., & Cadima, J. (2016). Principal component analysis: A review and recent developments. *Philosophical Transactions of the Royal Society A, 374*(2065), 20150202. https://doi.org/10.1098/rsta.2015.0202",
    "Kaelbling, L. P., Littman, M. L., & Moore, A. W. (1996). Reinforcement learning: A survey. *Journal of Artificial Intelligence Research, 4*, 237–285. https://doi.org/10.1613/jair.301",
    "Klasnja, P., Hekler, E. B., Shiffman, S., Boruvka, A., Almirall, D., Tewari, A., & Murphy, S. A. (2015). Microrandomized trials: An experimental design for developing just-in-time adaptive interventions. *Health Psychology, 34*(Suppl.), 1220–1228. https://doi.org/10.1037/hea0000305",
    "Li, D., Mei, H., Shen, Y., Su, S., Zhang, W., Wang, J., Zu, M., & Chen, W. (2018). ECharts: A declarative framework for rapid construction of web-based visualization. *Visual Informatics, 2*(2), 136–146. https://doi.org/10.1016/j.visinf.2018.04.011",
    "Liao, P., Greenewald, K., Klasnja, P., & Murphy, S. (2020). Personalized HeartSteps: A reinforcement learning algorithm for optimizing physical activity. *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 4*(1), Artículo 18. https://doi.org/10.1145/3381007",
    "Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation forest. En *2008 Eighth IEEE International Conference on Data Mining* (pp. 413–422). IEEE. https://doi.org/10.1109/ICDM.2008.17",
    "Lloyd, S. (1982). Least squares quantization in PCM. *IEEE Transactions on Information Theory, 28*(2), 129–137. https://doi.org/10.1109/TIT.1982.1056489",
    "McKinney, W. (2010). Data structures for statistical computing in Python. En *Proceedings of the 9th Python in Science Conference* (pp. 56–61). https://doi.org/10.25080/Majora-92bf1922-00a",
    "Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A. A., Veness, J., Bellemare, M. G., Graves, A., Riedmiller, M., Fidjeland, A. K., Ostrovski, G., Petersen, S., Beattie, C., Sadik, A., Antonoglou, I., King, H., Kumaran, D., Wierstra, D., Legg, S., & Hassabis, D. (2015). Human-level control through deep reinforcement learning. *Nature, 518*(7540), 529–533. https://doi.org/10.1038/nature14236",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830.",
    "Puterman, M. L. (1994). *Markov decision processes: Discrete stochastic dynamic programming*. John Wiley & Sons.",
    "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics, 20*, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7",
    "Rummery, G. A., & Niranjan, M. (1994). *On-line Q-learning using connectionist systems* (Technical Report CUED/F-INFENG/TR 166). Cambridge University Engineering Department.",
    "Russo, D. J., Van Roy, B., Kazerouni, A., Osband, I., & Wen, Z. (2018). A tutorial on Thompson sampling. *Foundations and Trends in Machine Learning, 11*(1), 1–96. https://doi.org/10.1561/2200000070",
    "Sutton, R. S. (1990). Integrated architectures for learning, planning, and reacting based on approximating dynamic programming. En *Machine Learning Proceedings 1990* (pp. 216–224). Morgan Kaufmann. https://doi.org/10.1016/B978-1-55860-141-3.50030-4",
    "Sutton, R. S., & Barto, A. G. (2018). *Reinforcement learning: An introduction* (2nd ed.). MIT Press.",
    "Thompson, W. R. (1933). On the likelihood that one unknown probability exceeds another in view of the evidence of two samples. *Biometrika, 25*(3–4), 285–294. https://doi.org/10.2307/2332286",
    "van Seijen, H., van Hasselt, H., Whiteson, S., & Wiering, M. (2009). A theoretical and empirical analysis of Expected Sarsa. En *2009 IEEE Symposium on Adaptive Dynamic Programming and Reinforcement Learning* (pp. 177–184). IEEE. https://doi.org/10.1109/ADPRL.2009.4927542",
    "Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning, 8*(3–4), 279–292. https://doi.org/10.1007/BF00992698",
    "Welch, B. L. (1947). The generalization of Student's problem when several different population variances are involved. *Biometrika, 34*(1–2), 28–35. https://doi.org/10.1093/biomet/34.1-2.28",
    "Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin, 1*(6), 80–83. https://doi.org/10.2307/3001968",
]
B.append(dict(t="refs", items=refs))

# ---------------------------------------------------------------- anexos
h1("Anexo A. Código fuente completo")
ps("Este anexo contiene todo el código del proyecto, archivo por archivo, para que pueda revisarse sin ejecutar nada. Cada archivo empieza con su ruta y "
   "una explicación de lo que hace. Las líneas están numeradas igual que en el editor. No se incluyen las bibliotecas externas de `app/web/vendor`, las "
   "fuentes ni las imágenes.",
   "El orden sigue el recorrido del informe: primero el paquete `bloom` con la lógica, después las doce fases del pipeline, luego el servidor de la "
   "aplicación, la interfaz web, los scripts de instalación y por último el generador de este informe.")
DESC = {
    "bloom/rutas.py": "Rutas absolutas de todas las carpetas del proyecto. Todos los módulos importan las rutas desde aquí.",
    "bloom/estilo.py": "Tema de Matplotlib: paleta, fuentes y estilo común de las imágenes numeradas.",
    "bloom/bitacora.py": "Clase Fase. Registra pasos, métricas, imágenes numeradas y archivos, y al cerrar escribe la bitácora CSV y el manifest.json de la fase.",
    "bloom/rl/coach.py": "Entorno del coach como MDP: personas simuladas, capacidades, estado, máscara de acciones, dinámica de respuestas y recompensas.",
    "bloom/rl/agentes.py": "Q-learning, SARSA, Expected SARSA y Dyna-Q, la exploración ε-codiciosa, las políticas de referencia y la evaluación.",
    "bloom/rl/planificador.py": "Entorno y agente del planificador semanal: construcción de la semana, huecos permitidos, probabilidad de cumplir y entrenamiento.",
    "bloom/rl/vivo.py": "Agentes en uso real: CoachVivo y PlanVivo cargan las tablas entrenadas, deciden y aprenden de cada respuesta.",
    "bloom/academico/horarios.py": "Lector de los PDF de horarios con traza, validación, capa interna y recortes para evidencia.",
    "bloom/academico/combinador.py": "Búsqueda de combinaciones de inscripción, puntaje explicado, perspectivas y plan B.",
    "bloom/academico/malla.py": "Mapa de prerrequisitos: estado de cada materia, profundidad, recomendaciones y ruta mínima.",
    "bloom/academico/record.py": "Lector del récord académico.",
    "bloom/mineria/clustering.py": "Tipos de día con K-means, nombres de los grupos y clasificación de días nuevos.",
    "bloom/mineria/analitica.py": "Sentimiento por léxico, anomalías con Isolation Forest y pronóstico de Holt.",
    "bloom/mineria/conversacion.py": "Asistente emocional sin internet: emociones, temas, intención, contexto y respuesta.",
    "app/servidor.py": "Servidor Flask: rutas de la API, sesiones, vista Proceso, entrenamiento en vivo y archivos estáticos.",
    "app/almacen.py": "Base SQLite, esquema, migraciones y cifrado de claves.",
    "app/logica.py": "Lógica del área personal: perfil semanal con actividades, días especiales, plan, casillas, puntos, ánimo, progreso y finanzas.",
    "app/avisos.py": "Reloj de avisos, reglas de sueño y clases, notificaciones de Windows y respuestas.",
    "app/restablecer_clave.py": "Herramienta para cambiar la contraseña desde la consola.",
}
archivos = [os.path.join(RAIZ, "bloom", x) for x in ("rutas.py", "estilo.py", "bitacora.py")] + \
    [a for sub in ("rl", "academico", "mineria") for a in sorted(glob.glob(os.path.join(RAIZ, "bloom", sub, "*.py"))) if not a.endswith("__init__.py")] + sorted(glob.glob(os.path.join(RAIZ, "pipeline", "*.py"))) + \
    [os.path.join(RAIZ, "app", x) for x in ("servidor.py", "almacen.py", "logica.py", "avisos.py", "restablecer_clave.py")] + \
    [os.path.join(RAIZ, "app", "web", x) for x in ("index.html", "coach.html", "proceso.html")] + \
    sorted(glob.glob(os.path.join(RAIZ, "app", "web", "js", "*.js"))) + sorted(glob.glob(os.path.join(RAIZ, "app", "web", "css", "*.css"))) + \
    [os.path.join(RAIZ, x) for x in ("instalar.bat", "crear_accesos.ps1", "iniciar_bloom.vbs", "abrir_bloom.vbs", "restablecer_clave.bat", "ejecutar_pipeline.bat",
                                     "requirements.txt", ".gitignore")] + \
    [os.path.join(RAIZ, "publicar", x) for x in ("crear_pagina_publica.py", "estatico.js")] + \
    sorted(glob.glob(os.path.join(INF, "generador", "*.py"))) + [os.path.join(INF, "generador", "render.js")]
grupo = None
GR = {"bloom": "A.1 Paquete bloom", "pipeline": "A.2 Fases del pipeline", "app": "A.3 Servidor de la aplicación", "web": "A.4 Interfaz web",
      "raiz": "A.5 Instalación y configuración", "publicar": "A.6 Publicación del dashboard", "informe": "A.7 Generador del informe"}
total = 0
for a in archivos:
    if not os.path.exists(a):
        continue
    rel = os.path.relpath(a, RAIZ).replace("\\", "/")
    g = "web" if rel.startswith("app/web") else "informe" if rel.startswith("informe") else rel.split("/")[0] if "/" in rel else "raiz"
    if g != grupo:
        grupo = g
        h2(GR[g])
    txt = open(a, encoding="utf-8", errors="replace").read()
    lineas = txt.rstrip("\n").split("\n")
    total += len(lineas)
    d = DESC.get(rel)
    if not d and rel.endswith(".py"):
        import ast
        try:
            d = (ast.get_docstring(ast.parse(txt)) or "").split("\n")[0]
        except SyntaxError:
            d = ""
    if not d and rel.endswith(".js"):
        mm = re.match(r"\s*(?:/\*+|//)\s*(.+)", txt)
        d = mm.group(1).rstrip("*/ ") if mm else ""
    h3(rel)
    if d:
        p(limpiar(d) + f" Tiene {len(lineas)} líneas.", sangria=False)
    codigo(lineas, rel, 1)
print("lineas de codigo en el anexo", total)

h1("Anexo B. Corridas registradas en la bitácora")
cor = leer_csv(os.path.join(RAIZ, "bitacora", "historico_corridas.csv"))
tabla("Historial de corridas del pipeline", list(cor[0].keys())[:6], [[str(r[k])[:40] for k in list(cor[0].keys())[:6]] for r in cor[-25:]], peq=True,
      nota="Últimas corridas registradas. La bitácora maestra en Excel contiene el detalle de todas.")
h1("Anexo C. Glosario")
tabla("Glosario de términos", ["Término", "Significado"], [
    ["Agente", "Programa que decide y aprende a partir de recompensas."],
    ["Episodio", "Una secuencia completa de decisiones. En Bloom, una semana."],
    ["Retorno", "Suma descontada de recompensas de un episodio."],
    ["Tabla Q", "Matriz con el valor estimado de cada acción en cada estado."],
    ["Error TD", "Diferencia entre lo que se esperaba y lo que se obtuvo más lo que se espera después."],
    ["On-policy", "Aprende el valor de la misma política con la que actúa, como SARSA."],
    ["Off-policy", "Aprende el valor de una política distinta a la que usa para explorar, como Q-learning."],
    ["Máscara de acciones", "Lista de acciones permitidas según reglas que no se aprenden."],
    ["Bandido", "Problema de elegir entre opciones con recompensa desconocida, sin estados."],
    ["Más tarde", "Respuesta de la usuaria que pospone un aviso. Es el castigo más fuerte."],
    ["Corrida", "Ejecución completa del pipeline con su identificador."],
    ["Manifiesto", "Archivo manifest.json con el resumen de una fase."],
    ["Capa interna del PDF", "Texto escrito en el color del fondo que indica a qué fila pertenece cada sesión."],
], anchos=[2.2, 5.6])
