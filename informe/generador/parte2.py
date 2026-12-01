from base import *

TXT = {
1: ["La primera fase convierte la rutina de la estudiante en datos. El perfil base describe cada día con bloques que tienen hora de inicio, hora de fin, "
    "nombre, tipo y categoría. A partir de esos bloques se calcula una grilla de capacidad con una celda por hora entre las 05:00 y las 22:00. "
    "Cada celda vale 2 si la hora está libre por completo, 1 si solo queda una micro ventana de menos de una hora y 0 si está ocupada.",
    "La capacidad es el dato más importante para los dos agentes. El coach solo puede avisar en horas con capacidad mayor que cero y el planificador "
    "solo puede colocar actividades donde entran completas. Con la pasantía activa quedan 4 horas libres completas de lunes a jueves y 27 en toda la "
    "semana, mientras que las actividades flexibles piden unas 23 horas. El margen es estrecho, y por eso tiene sentido que un agente decida dónde va cada cosa."],
2: ["La segunda fase lee los documentos académicos. Los PDF de horarios de la carrera tienen una particularidad: el texto visible de cada fila "
    "está dibujado junto con una copia interna en el mismo color del fondo. Si se extrae el texto con una herramienta común, las dos capas se mezclan "
    "y aparecen frases repetidas o cortadas. Por eso el lector trabaja carácter por carácter con pdfplumber, arma segmentos cuando cambia la línea "
    "o el texto retrocede, y luego agrupa los segmentos por altura para reconstruir cada renglón.",
    "Cada renglón se clasifica con expresiones regulares: título, encabezado, semestre, materia, paralelo con docente, sesión adicional o continuación "
    "del nombre del aula. La capa interna resultó útil: dice a qué paralelo pertenece una sesión aunque en la página se vea desbordada sobre la fila "
    "siguiente. Así se confirmó, por ejemplo, que la sesión del viernes de 12:00 a 14:00 de Cálculo III pertenece al paralelo A. La validación final "
    "revisa que cada paralelo tenga horario y avisa cuando no son las dos sesiones de dos horas que se esperan."],
3: ["Con la oferta leída, la tercera fase busca todas las formas posibles de inscribirse. Si se eligen cuatro materias con 2, 3, 1 y 1 paralelos, "
    "hay 2 × 3 × 1 × 1 = 6 combinaciones. Para cada una se colocan las sesiones en una semana vacía y, si dos clases se pisan, se descarta. Las que "
    "sobreviven reciben un puntaje que suma penalidades por horas que chocan con la pasantía o el trabajo, días que hay que ir a la universidad, "
    "clases el viernes, horas muertas entre clases y empezar muy temprano, y suma premios por docentes preferidos.",
    "El inglés virtual no cuenta como choque porque la estudiante lo escucha desde el trabajo o el camino. Para que la recomendación no sea una sola, "
    "se eligen varias perspectivas: la mejor en general, la mejor que deja libre el viernes, la que menos choca con la pasantía y el trabajo, la que tiene "
    "más docentes preferidos, la de menos días en la universidad y la que no deja horas muertas."],
4: ["La cuarta fase recorre la malla de la mención como un grafo dirigido: cada materia apunta a las materias que abre. Con el récord se marcan las "
    "aprobadas y las que se cursan. Una materia queda disponible cuando todos sus prerrequisitos están aprobados, y se puede suponer aprobadas las "
    "que están en curso para planificar el semestre siguiente.",
    "Para ordenar las recomendaciones se calcula la profundidad de cada materia, que es la cadena más larga de materias que dependen de ella. Atrasar "
    "una materia profunda atrasa el egreso, así que va primero. Con seis materias por semestre la ruta mínima que resta es de cinco semestres, con un "
    "avance actual del 51,1 % de la malla."],
5: ["La quinta fase usa aprendizaje no supervisado para resumir cómo es cada día. Se simularon días con seis rasgos: horas libres, micro ventanas, "
    "horas ocupadas, si hay examen, cantidad de tareas y si es fin de semana. Los rasgos se estandarizan y se agrupan con K-means. El valor de k se eligió "
    "con el método del codo, la silueta y el índice de Davies Bouldin. Con k = 6 la silueta llegó a 0,794.",
    "Los seis grupos recibieron nombres a partir de sus centroides: domingo, laboral cargado, sábado de tareas, laboral con hueco, cargado con examen "
    "y domingo con examen. HDBSCAN y OPTICS se usaron como contraste: encuentran más grupos pequeños y marcan una parte como ruido, lo que confirma "
    "que K-means con seis grupos da una partición estable y fácil de explicar. El número de grupo es la primera variable del estado del coach."],
6: ["Antes de entrenar con el problema completo se construyó un modelo pequeño que se puede resolver de forma exacta. Representa un solo día "
    "con 16 horas, de 6 a 21, cuatro niveles de avisos previos y cuatro niveles de bloques logrados. Son 256 estados y dos acciones: callar o avisar. "
    "Las probabilidades de cumplir o de responder Más tarde en cada hora salen del usuario simulado.",
    "Con ese modelo la iteración de valor converge en 17 barridos y la iteración de política en 3 mejoras, y las dos políticas coinciden en el 100 % de los estados. "
    "Después se dejó que TD(0), Q-learning y SARSA aprendieran jugando, sin conocer las probabilidades, y se midió su distancia al valor exacto. "
    "Esta comparación es la prueba de que los métodos de diferencias temporales funcionan en este problema antes de pasar al espacio grande. "
    "SARSA queda más lejos de V* porque aprende el valor de la política que todavía explora, que es justo la diferencia teórica entre on-policy y off-policy."],
7: ["La séptima fase entrena los cuatro algoritmos de control sobre semanas completas. Cada episodio es una semana de una persona simulada nueva. "
    "El agente decide en cada hora con capacidad libre, recibe la respuesta y actualiza su tabla Q. La exploración empieza en ε = 1 y baja hasta 0,05. "
    "Cada algoritmo se entrenó 40 000 semanas con tres semillas distintas.",
    "Durante el entrenamiento se guardaron fotos: la semana completa que vivió el agente en ciertos episodios, con cada aviso marcado según su resultado. "
    "Al inicio la grilla está llena de avisos ignorados y de Más tarde. Al final los avisos se concentran en las horas en que la persona suele cumplir. "
    "Q-learning, SARSA y Expected SARSA llegan a niveles parecidos y Dyna-Q aprende más lento porque su modelo memoriza respuestas que en este entorno son muy aleatorias."],
8: ["La octava fase evalúa a los agentes con 300 personas que no participaron del entrenamiento y los compara con cuatro políticas de referencia: "
    "una aplicación de reglas fijas, la misma con un bandido para el tono, avisos al azar y silencio total. Cada política se aplica a las mismas personas, "
    "lo que permite comparar persona por persona.",
    "El ganador se decide con la regla escrita en la sección 4.4. Q-learning tuvo el mayor retorno medio. La diferencia con Expected SARSA no fue significativa, "
    "p = 0,497 en la prueba de Welch entre semillas, así que se aplicó el desempate: Q-learning también provoca menos Más tarde, 3,66 frente a 3,68 por semana. "
    "Frente a las reglas fijas la ventaja es grande: 11,78 puntos por semana, p = 1,9 × 10⁻¹⁷, d de Cohen 0,58, y el 70 % de las personas mejora."],
9: ["La novena fase abre la tabla Q para entender qué aprendió el agente. Para cada estado visitado se calcula el valor V(s) = maxₐ Q(s, a) y la "
    "acción preferida. Agrupando por tipo de día y franja se ve la política como un mapa: de noche gana dormir, en las horas de clase la máscara solo "
    "deja silencio y en las tardes libres aparecen el estudio y las tareas.",
    "También se compararon las políticas de los cuatro algoritmos estado por estado. Coinciden en el 69,6 % de los estados visitados. Donde no coinciden "
    "suele haber empates casi exactos entre dos acciones, lo que explica que el retorno final sea tan parecido aunque las tablas no sean iguales."],
10: ["La décima fase pone a prueba la robustez. Se varió α y γ para ver la sensibilidad del entrenamiento, se probaron distintos calendarios de exploración "
     "y se midió qué pasa con personas desplazadas, que rinden de noche y se cansan más rápido. Con esas personas el agente preentrenado empieza "
     "con ventaja y la actualización en línea lo acerca a su nuevo óptimo en pocas semanas.",
     "El bandido de Thompson aprende el tono de cada persona. Sus distribuciones Beta empiezan planas y se van afilando alrededor del tono que más funciona. "
     "En la aplicación el bandido arranca con lo aprendido en simulación y se actualiza con cada Listo o Más tarde de la usuaria."],
11: ["La undécima fase entrena al planificador. En cada episodio se toma una semana con sus bloques fijos y se van colocando las actividades flexibles. "
     "La recompensa es la probabilidad de que la persona cumpla esa actividad en ese hueco, que depende de su energía a esa hora, de la carga del día, "
     "de si hizo lo mismo el día anterior y de si termina tarde.",
     "Se compararon Q-learning, SARSA y Expected SARSA con tres heurísticas: colocar al azar, colocar en el primer hueco libre y una heurística codiciosa "
     "que elige siempre el hueco con mayor energía. Q-learning ganó con 16,86 puntos frente a 16,49 de la heurística codiciosa, p = 0,017. La ventaja en una semana "
     "promedio es pequeña. Donde más rinde es al adaptarse a una persona concreta y al reorganizar la semana cuando aparece un examen o un evento."],
12: ["La última fase aplica minería sobre el historial y prepara el despliegue. Con 112 días simulados de puntos, agua, estudio y ánimo se entrenó "
     "Isolation Forest para marcar días atípicos y el método de Holt para pronosticar los puntos de la semana siguiente. El análisis de sentimiento "
     "se probó con frases escritas a mano y etiquetadas, con una exactitud de 0,944.",
     "Al final se empaquetan los modelos: tabla Q del coach, tabla Q del planificador, parámetros del bandido, centroides de los tipos de día y el léxico. "
     "El registro de modelos guarda la versión, las métricas y la huella SHA-1 de cada archivo, y la aplicación lo carga al iniciar."],
}

COD = {
1: [("bloom/rl/coach.py", "capacidades", "La función recorre cada día y marca cada hora como libre, micro ventana u ocupada según los bloques del perfil. Los bloques de tipo paralelo, como el inglés escuchado en el camino, no restan capacidad.")],
2: [("bloom/academico/horarios.py", "segmentos", "Agrupa los caracteres del PDF en segmentos. Un salto de línea o un retroceso del cursor abre un segmento nuevo. Aquí también se detecta la capa interna: el texto escrito en el color del fondo."),
    ("bloom/academico/horarios.py", "separar", "Separa la parte izquierda del renglón, con la letra del paralelo y el docente, de las sesiones. Cada sesión se reconoce por los días, la palabra de, dos horas y el aula.")],
3: [("bloom/academico/combinador.py", "evaluar", "Coloca cada sesión, descarta la combinación ante el primer choque y acumula el desglose del puntaje. Devuelve también las sesiones con aula y docente para dibujar el horario.")],
4: [("bloom/academico/malla.py", "estado", "Clasifica cada materia de la malla según el récord: aprobada, en curso, disponible o bloqueada, y anota qué prerrequisitos faltan."),
    ("bloom/academico/malla.py", "recomendar", "Ordena las disponibles por profundidad y prioridad y devuelve las mejores para el próximo semestre.")],
5: [("bloom/mineria/clustering.py", "TiposDia", "Guarda centroides, media y desviación de los rasgos. El método tipo estandariza un día nuevo y devuelve el grupo más cercano, que entra al estado del coach.")],
6: [("pipeline/fase_06_mdp_y_bellman.py", "transiciones", "Modelo exacto de un día. Callar no cambia nada. Avisar puede terminar en cumplido, Más tarde o ignorado con las probabilidades de esa hora."),
    ("pipeline/fase_06_mdp_y_bellman.py", "correr", "Aprendizaje por muestreo con TD(0), Q-learning o SARSA sobre el mismo modelo, para medir la distancia a V*.")],
7: [("bloom/rl/agentes.py", "egreedy", "Elige una acción al azar entre las permitidas con probabilidad ε, y si no, la de mayor Q."),
    ("bloom/rl/agentes.py", "entrenar", "Bucle principal de entrenamiento. La única diferencia entre los algoritmos está en el objetivo de la actualización."),
    ("bloom/rl/coach.py", "acciones_permitidas", "Máscara de reglas duras. Con seis avisos solo queda el silencio, dormir solo desde las 21:00 y ningún aviso del mismo tipo dos horas seguidas.")],
8: [("bloom/rl/agentes.py", "evaluar", "Evalúa una política sobre una lista de personas, sin exploración, y devuelve una fila de métricas por persona.")],
9: [("bloom/rl/agentes.py", "politica_q", "La política aprendida es la acción de mayor Q entre las permitidas.")],
10: [("bloom/rl/coach.py", "SelectorTono", "Bandido de Thompson para el tono. Guarda a y b de cada tono y elige por muestreo."),
     ("bloom/rl/vivo.py", "aprender", "Aprendizaje en línea con la respuesta real de la usuaria. Actualiza Q con Q-learning y el bandido con el resultado.")],
11: [("bloom/rl/planificador.py", "permitidas", "Máscara del planificador: solo los huecos donde la actividad entra completa sin chocar."),
     ("bloom/rl/planificador.py", "planificar", "Usa la tabla Q entrenada para organizar una semana real con sus eventos, exámenes y actividades quitadas.")],
12: [("bloom/mineria/analitica.py", "sentimiento", "Sentimiento por léxico con negaciones e intensificadores."),
     ("bloom/mineria/analitica.py", "pronostico", "Suavizamiento de Holt para proyectar los puntos de los próximos días.")],
}

DEMO = {
1: ["Inicio de la demostración. La grilla horizontal de la semana se llena bloque por bloque con los datos del perfil. A la derecha, el panel Ahora explica el bloque que acaba de entrar y el código resalta la línea que lo procesa.",
    "A mitad del recorrido. Los indicadores cuentan los bloques leídos y las horas ocupadas y de rutina que se acumulan.",
    "Último paso. Sobre la semana se pinta la capacidad: verde para horas libres completas y dorado para micro ventanas. El panel resume qué día queda más libre y cuál más cargado."],
2: ["Bloom recorre la página del PDF renglón por renglón. El rayo indica la línea actual y el recuadro su clase. A la derecha se ve el texto crudo tal como sale del PDF.",
    "A mitad de la lectura ya hay materias armadas con sus paralelos. La lista Lo que entiende Bloom crece con cada renglón.",
    "Lectura terminada. Los renglones quedan coloreados según su tipo y el registro estructurado muestra todas las materias con sus paralelos, docentes, horas y aulas."],
3: ["Se prueba la primera combinación. Cada sesión se coloca en la grilla con las horas a la izquierda, como un horario de inscripción. Las franjas grises son la pasantía y el trabajo.",
    "A mitad de la búsqueda. El ranking de la derecha va mostrando cada combinación con su puntaje de 0 a 100.",
    "Fin de la búsqueda. El panel indica la combinación ganadora y el desglose de su puntaje."],
4: ["La malla aparece completa como un grafo por semestres.",
    "Se marcan las aprobadas en verde y las que se cursan en dorado. Las flechas punteadas indican qué materias quedaron habilitadas.",
    "Al final se resaltan las recomendadas y la ruta mínima semestre por semestre."],
5: ["K-means empieza con centroides elegidos por k-means++. Los puntos son días proyectados en las dos primeras componentes principales.",
    "Cada iteración asigna los días al centroide más cercano y luego mueve los centroides al promedio de su grupo. La inercia baja.",
    "Convergencia. A la derecha, el codo y la silueta para distintos k respaldan la elección de seis grupos."],
6: ["Iteración de valor en el navegador. El mapa muestra V*(hora, bloques logrados) y el valor se propaga desde la noche hacia la mañana.",
    "El residuo de Bellman cae hasta cero y aparece la fórmula con los números de un estado concreto.",
    "Después Q-learning y SARSA aprenden jugando. La curva muestra su error frente a V*: Q-learning se acerca más y SARSA queda por encima porque valora la política que explora."],
7: ["Inicio del entrenamiento: ε = 1 y el agente explora al azar. La semana del agente está llena de avisos ignorados y Más tarde.",
    "A mitad del entrenamiento las cuatro curvas suben, ε baja y la semana del agente se ordena.",
    "Final: los cuatro algoritmos convergen cerca y los Más tarde bajaron. La comparación justa se hace en la fase 8."],
8: ["Primeras personas de prueba. Cada punto es una persona: arriba de la diagonal gana Q-learning.",
    "Con más personas el intervalo de confianza del bootstrap se estrecha y el valor p baja.",
    "Con las 300 personas: diferencia media de 11,78 puntos frente a reglas fijas, p muy por debajo de 0,05 y 70 % de personas que mejoran."],
9: ["La política se pinta franja por franja: cada celda es la acción preferida en ese tipo de día y esa franja.",
    "A la derecha, la proporción de cada acción en los estados visitados de cada franja.",
    "Al final se abre un estado concreto con sus cinco valores Q y se marca la acción ganadora."],
10: ["Curvas de adaptación a una persona nueva: preentrenado contra desde cero.",
     "El bandido empieza con distribuciones Beta planas.",
     "Al final del recorrido el bandido está seguro de qué tono funciona mejor."],
11: ["Episodio 0: las tareas caen casi al azar y muchas no se cumplen, en rosa.",
     "A mitad del entrenamiento más tareas quedan en verde, cumplidas.",
     "Al final la curva de retorno se estabiliza y las tareas sin lugar bajan."],
12: ["El historial se dibuja día por día. Los círculos rojos son días atípicos detectados y los anillos los días atípicos reales.",
     "Holt proyecta la semana siguiente con una línea punteada.",
     "Frases de prueba del análisis de sentimiento con su puntaje y si el modelo acertó."],
}


h1("6. Desarrollo del proyecto por fases")
ps("Este capítulo explica las doce fases en el orden en que se ejecutan. Cada fase tiene la misma estructura: qué busca y qué teoría aplica, qué "
   "archivos lee y produce, el código más importante con su explicación, la demostración en vivo que se muestra en la vista Proceso de la aplicación, "
   "todas sus imágenes numeradas con lo que significan, sus métricas, un extracto de su bitácora y sus hallazgos.",
   "Las imágenes numeradas llevan el código de la fase y su número, por ejemplo F07-03, que es el mismo nombre del archivo en "
   "`salidas/fase_07/img`. Así cada figura del informe se puede ubicar en la carpeta y en la bitácora.")
n0 = prox_fig()
fig(os.path.join(ANO, "A03_demo_partes.png"), "Partes de una demostración en vivo de la vista Proceso",
    "1 título de la fase. 2 escena animada con datos reales de la corrida. 3 panel Ahora, que narra el paso actual. 4 indicadores que se actualizan "
    "en cada paso. 5 código del script con la línea que se está ejecutando resaltada. 6 reproductor con reiniciar, paso anterior, reproducir o pausar, "
    "paso siguiente, barra para saltar y velocidad. 7 opción para recorrer las doce fases seguidas.")
p(f"La Figura {n0} muestra cómo está armada cada demostración. En la defensa basta con pulsar Reproducir: la demo avanza sola, se puede pausar en "
  "cualquier paso para explicar y la tecla espacio también reproduce o pausa.")

for n in range(1, 13):
    m = manifiesto(n)
    h2(f"6.{n} Fase {n:02d}. {limpiar(m['nombre'])}")
    h3("Objetivo y teoría aplicada")
    p(f"**Objetivo.** {limpiar(m['objetivo'])}")
    p(f"**Teoría.** {limpiar(m['teoria'])}")
    for t in TXT[n]:
        p(t)
    h3("Entradas y salidas")
    filas = [["Entrada", e, ""] for e in m["entradas"]] + [["Salida", s_, ""] for s_ in m["salidas"]] + \
            [["Archivo de datos", a["archivo"].replace("salidas/", ""), limpiar(a["descripcion"])] for a in m["archivos"][:10]]
    tabla(f"Entradas, salidas y archivos de la fase {n:02d}", ["Tipo", "Archivo", "Descripción"], filas, anchos=[1.3, 3.2, 3.3], peq=True,
          nota=f"Script: {m['script']}. Duración de la fase en la corrida {m['corrida']}: {str(round(m['duracion_s'], 1)).replace('.', ',')} segundos.")
    h3("Código principal")
    for ruta, fn, expl in COD[n]:
        p(expl)
        cod_fun(ruta, fn, 60)
    h3("Demostración en vivo")
    nd = prox_fig()
    p(f"Las Figuras {nd} a {nd + 2} muestran tres momentos de la demostración en vivo de esta fase: el inicio, la mitad y el final. Las animaciones "
      "usan los archivos de datos de la propia corrida o se calculan en el navegador en ese momento.")
    for k, ab in enumerate("abc"):
        fig(os.path.join(CAP, f"F{n:02d}_demo_{ab}.png"), f"Demostración en vivo de la fase {n:02d}, {['inicio', 'mitad', 'final'][k]}", DEMO[n][k], alto_max=13)
    h3("Imágenes numeradas")
    ni = prox_fig()
    p(f"La fase generó {len(m['imagenes'])} imágenes, desde la Figura {ni} hasta la Figura {ni + len(m['imagenes']) - 1}. Cada una se explica en su nota.")
    for im in m["imagenes"]:
        fig(os.path.join(SAL, f"fase_{n:02d}", "img", im["archivo"]), f"{im['codigo']}. {limpiar(im['titulo'])}", limpiar(im["explicacion"]),
            ancho=15, alto_max=14)
    h3("Métricas")
    tabla(f"Métricas registradas en la fase {n:02d}", ["Métrica", "Valor", "Interpretación"],
          [[x["nombre"], (f"{x['valor']:.3g}" if isinstance(x["valor"], float) and (abs(x["valor"]) < 1e-3 and x["valor"] != 0) else
                          f"{x['valor']:,.3f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")) + (f" {x['unidad']}" if x.get("unidad") else ""),
            limpiar(x["interpretacion"])] for x in m["metricas"]], anchos=[2.2, 1.2, 4.4], peq=True)
    bit = leer_csv(os.path.join(RAIZ, "bitacora", f"fase_{n:02d}.csv"))
    h3("Extracto de la bitácora")
    cols = [c for c in ["paso", "accion", "detalle", "metrica", "valor"] if c in bit[0]]
    tabla(f"Primeros registros de la bitácora de la fase {n:02d}", [c.capitalize().replace("Accion", "Acción") for c in cols],
          [[limpiar(str(r[c]))[:140] for c in cols] for r in bit[:9]], anchos=[1, 2, 3.6, 1.2, 0.9][:len(cols)], peq=True,
          nota=f"La bitácora completa tiene {len(bit)} registros y está en bitacora/fase_{n:02d}.csv y en la hoja Bitácora del Excel maestro.")
    h3("Hallazgos")
    lista([limpiar(x) for x in m["hallazgos"]])
