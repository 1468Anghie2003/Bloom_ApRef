from base import *

B.append(dict(t="portada", logo=os.path.join(INF, "recursos", "logo_umsa.png"),
              tema="Aprendizaje por refuerzo",
              titulo="Bloom: un coach personal y un planificador semanal que aprenden con aprendizaje por refuerzo",
              subtitulo="Q-learning, SARSA, Expected SARSA y Dyna-Q aplicados a hábitos, estudio y horarios de una estudiante universitaria",
              datos=[("Estudiante", "Angela Luz Mamani Castro"), ("Materia", "Machine Learning"), ("Sigla", "DAT-255"),
                     ("Docente", "MSc. Menfy Morales Ríos"), ("Mención", "Inteligencia Artificial y Ciencias de Datos")],
              pie="La Paz, Bolivia"))
B.append(dict(t="indices"))

R = {r["politica"]: r for r in leer_csv(os.path.join(SAL, "fase_08", "datos", "resumen_politicas.csv"))}
f = lambda x, d=1: f"{float(x):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", " ")

# ---------------------------------------------------------------- resumen
h1("Resumen")
ps(
    "Este informe presenta Bloom, una aplicación de escritorio que funciona sin internet y que combina dos agentes de aprendizaje por refuerzo. "
    "El primero es un coach que decide, hora por hora, si conviene callar o enviar un aviso de agua, estudio, tarea o sueño. El segundo es un planificador "
    "que coloca las actividades flexibles de la semana, como los bloques de estudio, el gym y las tareas de la casa, en los huecos que dejan las clases, "
    "la pasantía y el trabajo. Los dos agentes aprenden por prueba y error sobre personas simuladas cuyos parámetros no conocen, y después siguen "
    "aprendiendo con las respuestas reales de la usuaria.",
    f"El trabajo se organizó en doce fases reproducibles que se ejecutan desde Visual Studio Code. Cada fase deja imágenes numeradas, métricas y una "
    f"bitácora en CSV, y todas se unen en una bitácora maestra en Excel. Se formalizó el problema como un proceso de decisión de Markov, se resolvió "
    f"un modelo pequeño con las ecuaciones de Bellman para tener un valor exacto de referencia y se entrenaron Q-learning, SARSA, Expected SARSA y Dyna-Q "
    f"durante 40 000 semanas simuladas con tres semillas cada uno. Con una regla de selección escrita antes de ver los resultados, el coach elegido fue "
    f"Q-learning: obtuvo un retorno medio de {f(R['qlearning']['retorno'],2)} puntos por semana frente a {f(R['reglas']['retorno'],2)} de una aplicación "
    f"de recordatorios fijos, con una diferencia significativa en la prueba de Wilcoxon (p = 1,9 × 10⁻¹⁷), y mejoró al 70 % de 300 personas que nunca vio. "
    f"También redujo los avisos postergados de {f(R['reglas']['mas_tarde'],2)} a {f(R['qlearning']['mas_tarde'],2)} por semana.",
    "Además del refuerzo, el proyecto usa minería de datos en varios puntos. K-means agrupa los días en seis tipos que forman parte del estado del agente, "
    "un léxico con negaciones mide el sentimiento de lo que escribe la usuaria, Isolation Forest marca días atípicos y el método de Holt pronostica los "
    "puntos de la semana siguiente. La aplicación también lee los PDF de horarios de la carrera, arma combinaciones de inscripción sin choques y muestra "
    "cada paso del entrenamiento en una vista de defensa con demostraciones en vivo.",
)
p("**Palabras clave:** aprendizaje por refuerzo, Q-learning, SARSA, proceso de decisión de Markov, ecuación de Bellman, bandido de Thompson, "
  "planificación de horarios, minería de datos, coach de hábitos.", sangria=False)

# ---------------------------------------------------------------- 1 introduccion
h1("1. Introducción")
h2("1.1 Contexto")
ps(
    "Una estudiante de Informática de la Universidad Mayor de San Andrés reparte su semana entre clases, una pasantía, un trabajo de medio tiempo, "
    "inglés virtual, el gimnasio, la iglesia y el cuidado de sus cachorros. En una semana así el tiempo libre llega en pedazos de una o dos horas y "
    "casi nunca coincide con el momento en que una aplicación de recordatorios decide sonar. Las aplicaciones comunes trabajan con reglas fijas: "
    "recuerdan tomar agua cada dos horas o estudiar a las ocho de la noche, sin saber si la persona está en clase, si ya cumplió o si está agotada.",
    "El aprendizaje por refuerzo ofrece otra forma de resolverlo. En lugar de escribir las reglas a mano, se define qué cosas son buenas, como estudiar, "
    "dormir a tiempo o tomar agua, y qué cosas cuestan, como molestar con un aviso que termina en *Más tarde*. Un agente aprende de la experiencia "
    "cuándo vale la pena hablar y cuándo es mejor callar (Sutton & Barto, 2018). La misma idea sirve para ordenar la semana: colocar un bloque de "
    "estudio en un hueco u otro es una decisión cuyo efecto solo se conoce al final, cuando se sabe si la persona lo cumplió.",
)
h2("1.2 Planteamiento del problema")
ps(
    "Los recordatorios con horario fijo fallan por dos motivos. Avisan en momentos en que no se puede actuar, lo que lleva a ignorarlos, y no "
    "aprenden de las respuestas, así que repiten el mismo error cada semana. A eso se suma que la planificación del estudio se hace a mano y se "
    "rompe con cualquier imprevisto, como un examen nuevo, un evento o una semana sin pasantía.",
)
destacado("¿Puede un agente de aprendizaje por refuerzo entrenado con personas simuladas decidir mejor que una aplicación de recordatorios fijos cuándo "
          "avisar y dónde colocar las actividades de la semana, molestando menos y logrando que se cumplan más hábitos?")
h2("1.3 Objetivos")
h3("Objetivo general")
p("Desarrollar una aplicación que use aprendizaje por refuerzo para acompañar los hábitos diarios y organizar la semana de una estudiante, "
  "comparando Q-learning, SARSA, Expected SARSA y Dyna-Q con métricas y pruebas estadísticas para elegir y justificar el mejor agente.")
h3("Objetivos específicos")
lista([
    "Formalizar el coach y el planificador como procesos de decisión de Markov, con estados, acciones, recompensas y reglas duras explícitas.",
    "Resolver un modelo reducido con las ecuaciones de Bellman para contar con un valor exacto contra el cual medir el aprendizaje por diferencias temporales.",
    "Entrenar cuatro algoritmos de control con varias semillas y guardar fotos del entrenamiento para mostrar cómo cambian las recompensas y los castigos.",
    "Evaluar los agentes con personas simuladas que no participaron del entrenamiento y decidir el ganador con una regla fijada de antemano.",
    "Aplicar minería de datos para construir parte del estado, analizar el ánimo y estudiar el historial de la usuaria.",
    "Integrar todo en una aplicación que funcione sin internet, arranque con Windows, envíe avisos y tenga una vista de defensa con demostraciones en vivo.",
], num=True)
h2("1.4 Justificación")
ps(
    "El proyecto aplica en un problema cotidiano los temas centrales de la materia: el ciclo agente y entorno, el proceso de decisión de Markov, las "
    "ecuaciones de Bellman, el control por diferencias temporales y la diferencia práctica entre aprender con o sin la política que se está siguiendo. "
    "La docente pidió elegir entre SARSA y Q-learning con métricas, y el diseño de la evaluación responde a ese pedido con pruebas pareadas, intervalos "
    "de confianza y tamaño del efecto en lugar de una sola cifra.",
    "También tiene valor de uso. La aplicación queda instalada en la laptop de la estudiante, se abre al encender la computadora y sigue aprendiendo con sus "
    "respuestas. Cualquier otra persona puede crear su propio perfil, subir sus horarios y empezar con un agente ya entrenado.",
)
h2("1.5 Alcance y delimitación")
lista([
    "Los agentes son tabulares. Se eligió así porque el espacio de estados cabe en memoria, se puede inspeccionar estado por estado y se entrena en minutos en una laptop.",
    "Las personas usadas para entrenar y evaluar son simuladas. Sus parámetros ocultos se describen en la sección 3.6 y nunca se muestran al agente.",
    "El historial de 112 días de la fase 12 también es simulado. Los dos días previos registrados en la aplicación están marcados como tales.",
    "La lectura de horarios está pensada para los PDF que genera el sistema de la Carrera de Informática. Otros formatos pueden necesitar ajustes.",
    "El calendario académico oficial no estaba publicado al momento del trabajo, por lo que las fechas de exámenes y del sorteo se cargan a mano.",
])

# ---------------------------------------------------------------- 2 marco teorico
h1("2. Marco teórico")
h2("2.1 Aprendizaje por refuerzo y sus componentes")
ps(
    "El aprendizaje por refuerzo estudia cómo un agente aprende a decidir a partir de la interacción con un entorno. En cada paso el agente observa "
    "un estado, elige una acción y recibe una recompensa junto con el nuevo estado. No hay un profesor que diga cuál era la acción correcta: solo hay "
    "una señal numérica que puede llegar tarde, por ejemplo cuando el día termina y se sabe si hubo estudio (Sutton & Barto, 2018; Kaelbling et al., 1996).",
)
tabla("Componentes del aprendizaje por refuerzo y su equivalente en Bloom", ["Componente", "Definición", "En el coach", "En el planificador"], [
    ["Agente", "Quien decide y aprende.", "El coach de avisos.", "El organizador de la semana."],
    ["Entorno", "Todo lo que responde a las decisiones.", "Una semana de una persona simulada o real.", "Una semana con bloques fijos y una persona que cumple o no."],
    ["Estado s", "Resumen de la situación que ve el agente.", "Tipo de día, franja, agua, estudio, tareas, ánimo, avisos y dos rasgos de la persona.", "Tarea que toca, cuántas lleva y escasez de huecos."],
    ["Acción a", "Lo que el agente puede hacer.", "Silencio, agua, estudio, tarea o dormir.", "Uno de 42 huecos: 7 días por 6 franjas."],
    ["Recompensa r", "Señal numérica de qué tan buena fue la acción.", "Premios por hábitos, castigos por molestar.", "Valor de la tarea si se cumple, castigos por terminar tarde."],
    ["Política π", "Regla que elige la acción en cada estado.", "La acción de mayor Q entre las permitidas.", "El hueco de mayor Q entre los posibles."],
    ["Función de valor", "Retorno esperado desde un estado o par estado acción.", "Tabla Q de 61 236 × 5.", "Tabla Q de 2 352 × 42."],
], anchos=[1.2, 2, 2.4, 2.4])
h2("2.2 Proceso de decisión de Markov")
ps(
    "Un proceso de decisión de Markov describe el problema con cinco elementos: un conjunto de estados S, un conjunto de acciones A, una función de "
    "transición P(s′ | s, a), una función de recompensa R(s, a) y un factor de descuento γ entre 0 y 1 (Puterman, 1994). La propiedad de Markov dice que "
    "el estado actual resume todo lo necesario del pasado. En Bloom esto obliga a meter en el estado datos como la cantidad de avisos del día, porque "
    "el agente debe saber si ya llegó al límite de seis.",
    "El objetivo del agente es maximizar el retorno, que es la suma descontada de recompensas futuras:",
)
formula("Gₜ = Rₜ₊₁ + γ Rₜ₊₂ + γ² Rₜ₊₃ + … = Σₖ γᵏ Rₜ₊ₖ₊₁")
h2("2.3 Ecuaciones de Bellman")
p("La función de valor de una política, Vπ(s), es el retorno esperado si se empieza en s y se sigue π. Bellman (1957) mostró que esta función "
  "cumple una relación recursiva: el valor de un estado es la recompensa inmediata más el valor descontado de lo que viene. Para la política óptima "
  "se obtiene la ecuación de optimalidad, que es la base de todos los algoritmos del proyecto:")
formula("V*(s) = maxₐ Σₛ′ P(s′ | s, a) [ R(s, a, s′) + γ V*(s′) ]")
formula("Q*(s, a) = Σₛ′ P(s′ | s, a) [ R(s, a, s′) + γ maxₐ′ Q*(s′, a′) ]", "Ecuaciones de optimalidad de Bellman para el valor del estado y para el valor de la acción.")
h2("2.4 Programación dinámica")
ps(
    "Cuando se conocen P y R, las ecuaciones se resuelven por programación dinámica. La **iteración de valor** aplica la ecuación de optimalidad a "
    "todos los estados una y otra vez hasta que el cambio máximo, llamado residuo, es casi cero. La **iteración de política** alterna dos pasos: "
    "evalúa la política actual y luego la mejora eligiendo en cada estado la acción codiciosa. Las dos llegan a la misma política óptima, y en la "
    "fase 6 se comprobó que coinciden en el 100 % de los estados.",
)
h2("2.5 Aprendizaje por diferencias temporales")
p("En la práctica nadie conoce las probabilidades de que una persona cumpla un aviso. El aprendizaje por diferencias temporales estima el valor a "
  "partir de la experiencia, corrigiendo cada estimación con la siguiente. La forma más simple, TD(0), actualiza así:")
formula("V(Sₜ) ← V(Sₜ) + α [ Rₜ₊₁ + γ V(Sₜ₊₁) − V(Sₜ) ]")
p("El término entre corchetes es el error TD, δ. Si es positivo, el estado era mejor de lo que se creía y su valor sube. La tasa α controla cuánto "
  "se mueve la estimación en cada paso.")
h2("2.6 SARSA")
p("SARSA aprende el valor de la acción usando la acción que de verdad tomará en el estado siguiente. Por eso se llama *on-policy*: el valor que "
  "aprende incluye los errores de su propia exploración (Rummery & Niranjan, 1994). Su nombre viene de la tupla que usa: S, A, R, S′, A′.")
formula("Q(S, A) ← Q(S, A) + α [ R + γ Q(S′, A′) − Q(S, A) ]")
h2("2.7 Q-learning")
p("Q-learning reemplaza Q(S′, A′) por el máximo sobre las acciones del estado siguiente. Aprende el valor de la política codiciosa aunque se "
  "comporte con exploración, por eso es *off-policy* (Watkins & Dayan, 1992). Con suficientes visitas a cada par estado acción converge a Q*.")
formula("Q(S, A) ← Q(S, A) + α [ R + γ maxₐ Q(S′, a) − Q(S, A) ]")
h2("2.8 Expected SARSA")
p("Expected SARSA usa el promedio de los valores del estado siguiente, ponderado por la probabilidad con que la política ε-codiciosa elegiría "
  "cada acción. Reduce la varianza de SARSA sin perder su carácter conservador (van Seijen et al., 2009).")
formula("Q(S, A) ← Q(S, A) + α [ R + γ Σₐ π(a | S′) Q(S′, a) − Q(S, A) ]")
h2("2.9 Dyna-Q")
p("Dyna-Q combina aprendizaje y planificación. Además de la actualización de Q-learning con la experiencia real, guarda un modelo de lo que pasó "
  "y en cada paso repasa varias transiciones imaginadas a partir de ese modelo (Sutton, 1990). Funciona muy bien cuando el entorno es casi "
  "determinista. En Bloom, donde las personas responden con mucho azar, el modelo memoriza resultados que no se repiten.")
h2("2.10 Exploración ε-codiciosa y máscara de acciones")
ps(
    "Para aprender hay que probar. La política ε-codiciosa elige una acción al azar con probabilidad ε y la mejor conocida con probabilidad 1 − ε. "
    "En Bloom ε empieza en 1, baja de forma lineal hasta 0,05 durante el 60 % del entrenamiento y se mantiene ahí.",
    "Las reglas que nunca se pueden romper no se aprenden: se imponen con una **máscara de acciones**. Si la persona está en clase, si ya recibió seis "
    "avisos o si el mismo tipo de aviso salió hace menos de dos horas, esas acciones no aparecen en la lista de permitidas. Así el agente no pierde "
    "tiempo explorando lo prohibido y nunca lo hace en uso real.",
)
h2("2.11 Bandido multibrazo y muestreo de Thompson")
p("El tono del aviso, suave, animado o firme, no depende del estado sino de la persona. Se trata como un bandido de tres brazos. Cada brazo "
  "guarda una distribución Beta(a, b) de su probabilidad de éxito. En cada aviso se toma una muestra de cada Beta y se usa el tono con la muestra "
  "más alta. Si la persona cumple, a aumenta en uno, y si no, b aumenta en uno (Thompson, 1933; Russo et al., 2018).")
h2("2.12 Minería de datos usada en el proyecto")
tabla("Técnicas de minería de datos y su papel dentro de Bloom", ["Técnica", "Idea", "Uso en Bloom", "Referencia"], [
    ["K-means con k-means++", "Agrupa puntos minimizando la distancia a su centroide. k-means++ elige centroides iniciales separados.", "Define 6 tipos de día que entran al estado del coach.", "Lloyd (1982), Arthur & Vassilvitskii (2007)"],
    ["Silueta y Davies Bouldin", "Miden qué tan compactos y separados quedan los grupos.", "Eligen k.", "Rousseeuw (1987)"],
    ["HDBSCAN y OPTICS", "Agrupan por densidad y marcan ruido.", "Contraste con K-means.", "Campello et al. (2013), Ankerst et al. (1999)"],
    ["PCA", "Proyecta datos en las direcciones de mayor varianza.", "Mapas de los tipos de día.", "Jolliffe & Cadima (2016)"],
    ["Isolation Forest", "Aísla puntos raros con cortes aleatorios. Lo raro se aísla rápido.", "Días atípicos en Progreso.", "Liu et al. (2008)"],
    ["Suavizamiento de Holt", "Promedios exponenciales del nivel y de la tendencia.", "Pronóstico de puntos a 7 días.", "Holt (2004)"],
    ["Sentimiento por léxico", "Suma pesos de palabras con negaciones e intensificadores.", "Ánimo del asistente emocional.", "Hutto & Gilbert (2014)"],
], anchos=[1.6, 2.6, 2, 1.8])
h2("2.13 Pruebas estadísticas para comparar agentes")
ps(
    "Comparar dos agentes con un solo promedio puede engañar. Por eso cada agente se evaluó con las mismas 300 personas y se usaron pruebas pareadas. "
    "La prueba de **Wilcoxon** de rangos con signo compara diferencias persona por persona sin suponer normalidad (Wilcoxon, 1945). La prueba de "
    "**Welch** compara medias entre semillas cuando las varianzas difieren (Welch, 1947). El **bootstrap** remuestrea las diferencias para obtener un "
    "intervalo de confianza del 95 % (Efron & Tibshirani, 1993) y la **d de Cohen** expresa el tamaño del efecto en desviaciones estándar (Cohen, 1988).",
)

# ---------------------------------------------------------------- 3 datos
h1("3. Descripción de los datos")
h2("3.1 Fuentes")
tabla("Fuentes de datos del proyecto", ["Fuente", "Formato", "Qué contiene", "Dónde se usa"], [
    ["Perfil de rutina", "JSON en config/perfil_base.json", "Bloques fijos por día, horarios de sueño, metas y actividades flexibles.", "Fases 1, 5, 7 y 11. Aplicación."],
    ["Horarios de inscripción", "PDF del sistema de la carrera", "Materias, paralelos, docentes, días, horas y aulas.", "Fases 2 y 3. Área académica."],
    ["Récord académico", "PDF", "Materias aprobadas y notas.", "Fase 2 y mapa de prerrequisitos."],
    ["Malla de la mención", "JSON en config/menciones", "61 materias, semestres y prerrequisitos.", "Fase 4. Área académica."],
    ["Personas simuladas", "Generadas en código", "Parámetros ocultos de cumplimiento, fatiga y preferencias.", "Fases 7, 8, 10 y 11."],
    ["Uso real", "SQLite en app/datos", "Casillas, agua, avisos, respuestas, ánimo y finanzas.", "Aplicación y aprendizaje en línea."],
], anchos=[1.5, 1.7, 2.6, 1.8])
p("Los documentos personales entregados para el proyecto se guardan en la carpeta `_privado`, que no se sube al repositorio. En el repositorio "
  "solo quedan las ofertas ya convertidas a JSON y una plantilla de perfil para que otra persona pueda empezar con la suya.")
h2("3.2 Diccionario del perfil semanal")
tabla("Diccionario de variables del perfil de rutina", ["Variable", "Tipo", "Descripción", "Ejemplo"], [
    ["despertar, despertar_finde", "texto HH:MM", "Hora de levantarse entre semana y en fin de semana.", "05:30 y 06:00"],
    ["dormir", "texto HH:MM", "Hora de dormir. Marca el inicio del modo sin avisos.", "22:30"],
    ["agua_meta_vasos", "entero", "Vasos de 250 ml por día.", "8, es decir 2 litros"],
    ["estudio_meta_min", "entero", "Minutos de estudio diarios esperados.", "90"],
    ["max_avisos_dia", "entero", "Tope de avisos del coach por día.", "6"],
    ["semana.<día>", "lista de bloques", "Bloques con ini, fin, act, tipo y categoria.", "Clases 08:00 a 12:00"],
    ["tipo", "categoría", "ocupado, rutina, micro o paralelo. Paralelo no bloquea, como el inglés escuchado en el camino.", "paralelo"],
    ["categoria", "categoría", "universidad, pasantia, trabajo, ingles, iglesia, cachorros, cuidado, transporte y otras.", "pasantia"],
    ["negociable", "booleano", "Si es falso, una clase no puede chocar con ese bloque.", "false"],
    ["flexibles", "lista", "Actividades que organiza el planificador: estudio, gym, hogar, repaso, con duración y días posibles.", "gym martes, jueves y sábado"],
], anchos=[1.8, 1.2, 3.2, 1.6])
h2("3.3 Diccionario de la oferta académica leída del PDF")
tabla("Estructura de cada materia leída de un PDF de horarios", ["Campo", "Tipo", "Descripción"], [
    ["sigla", "texto", "Código de la materia, por ejemplo DAT-255."],
    ["nombre", "texto", "Nombre como aparece en el PDF."],
    ["semestre", "entero", "Semestre de la malla según el encabezado del bloque."],
    ["paralelos[].paralelo", "texto", "Letra del paralelo: A, B, C."],
    ["paralelos[].docente", "texto", "Docente asignado o vacío si no figura."],
    ["paralelos[].horarios[]", "lista", "Cada sesión con dias, ini, fin y aula."],
    ["paralelos[].pdf", "objeto", "Página y altura dentro del PDF. Permite mostrar el recorte original como evidencia."],
    ["paralelos[].sesiones, horas_semana", "números", "Calculados al validar. Lo común son 2 sesiones de 2 horas."],
    ["validacion[]", "lista", "Avisos de lo que conviene revisar, con su nivel y si la capa interna del PDF lo confirma."],
], anchos=[2.2, 1, 4.6])
h2("3.4 Estado, acciones y recompensas del coach")
tabla("Variables del estado del coach", ["Variable", "Valores", "Cómo se calcula"], [
    ["tipo de día", "6", "Centroide de K-means más cercano a los rasgos del día. Fase 5."],
    ["franja", "7", "05 a 08, 08 a 12, 12 a 15, 15 a 19, 19 a 21, 21 y 22 horas."],
    ["agua", "3", "Menos de 3 vasos, de 3 a 5, 6 o más."],
    ["estudio", "3", "Sin estudio, por debajo de la meta, meta cumplida."],
    ["tareas pendientes", "3", "0, 1, 2 o más."],
    ["ánimo", "3", "Bajo, normal o alto según el sentimiento del día."],
    ["avisos de hoy", "3", "Ninguno, de 1 a 3, 4 o más."],
    ["propensión a estudiar", "3", "Estimada del historial de la persona: baja, media o alta."],
    ["sensibilidad a la fatiga", "2", "Estimada del historial: normal o alta."],
], anchos=[2, 1, 4.8], nota="El producto 6 × 7 × 3⁶ × 3 × 2 da 61 236 estados posibles. En el entrenamiento se visitaron alrededor de 18 mil.")
tabla("Recompensas y castigos del coach", ["Evento", "Valor", "Motivo"], [
    ["Bloque de estudio cumplido", "+1,0", "Es el hábito principal del semestre."],
    ["Tarea cumplida", "+1,0", "Las entregas pesan igual que el estudio."],
    ["Vaso de agua", "+0,3", "Importa, pero menos que estudiar."],
    ["Dormir a tiempo", "+3,0", "Dormir bien sostiene todo lo demás."],
    ["Dormir tarde", "−1,0", "Castiga terminar el día después de la hora."],
    ["Día con estudio", "+2,0", "Premio al cierre del día si hubo al menos un bloque."],
    ["Día con meta de agua", "+1,0", "Premio al cierre del día."],
    ["Semana con estudio constante", "+4,0", "Premio al cierre de la semana."],
    ["Cada aviso enviado", "−0,05", "Molestar siempre tiene un costo."],
    ["Aviso ignorado", "−0,3", "Sin respuesta en 45 minutos."],
    ["Más tarde", "−1,0", "El castigo más fuerte: la persona pidió que no se le moleste ahora."],
], anchos=[2.6, 1, 4.2])
h2("3.5 Estado y acciones del planificador")
tabla("Formalización del planificador semanal", ["Elemento", "Definición"], [
    ["Episodio", "Una semana. Se colocan una por una todas las actividades flexibles."],
    ["Estado", "Tipo de tarea que toca, cuántas de ese tipo ya se colocaron, escasez de huecos y franja preferida. 2 352 estados."],
    ["Acciones", "42 huecos: 7 días por 6 franjas. La máscara deja solo los huecos donde la tarea entra completa sin chocar."],
    ["Recompensa", "Valor de la tarea por la probabilidad de cumplirla en ese hueco, menos castigos por terminar tarde, gym en días seguidos o estudiar cansada."],
    ["Entrenamiento", "25 000 semanas con recompensa esperada para reducir el ruido. Tres semillas por algoritmo."],
], anchos=[1.6, 6.2])
h2("3.6 Personas simuladas")
p("Para entrenar y evaluar sin depender de meses de uso real se construyó una población de personas simuladas. Cada una tiene parámetros que el agente "
  "nunca ve. El agente solo observa dos rasgos estimados con ruido, igual que pasaría con una persona real después de unas semanas de historial.")
tabla("Parámetros ocultos de cada persona simulada", ["Parámetro", "Distribución", "Significado"], [
    ["μ, hora de mayor disposición", "Uniforme de 6,5 a 19", "Hora del día en que la persona responde mejor."],
    ["σ, ancho de esa curva", "Uniforme de 2,5 a 5", "Qué tan rápido cae la disposición lejos de μ."],
    ["preferencia de tono", "Normal de media 0 y desvío 0,7 por tono", "Cuánto le funciona cada tono. El bandido debe descubrirlo."],
    ["fatiga", "Uniforme de 0,2 a 0,9", "Cuánto baja el cumplimiento con cada aviso extra del día."],
    ["base por tipo de aviso", "Normales por tipo", "Facilidad para cumplir agua, estudio, tarea y dormir."],
    ["sueño", "Uniforme de 0,35 a 0,7", "Probabilidad de dormir a tiempo sin ayuda."],
    ["ánimo inicial", "Uniforme de 0,8 a 1,4", "Punto de partida del ánimo semanal."],
], anchos=[2.4, 2.4, 3])
p("Para probar la adaptación se usa una segunda población desplazada: personas que rinden de noche, más sensibles a la fatiga y con otra preferencia de tono. "
  "El perfil aproximado de la estudiante se construyó con sus respuestas al cuestionario inicial y se usa como caso particular.")
h2("3.7 Base de datos de la aplicación")
tabla("Tablas de la base de datos SQLite de Bloom", ["Tabla", "Para qué sirve"], [
    ["usuarios", "Nombre, usuario, clave cifrada con PBKDF2 y 240 000 iteraciones, mención y ajustes."],
    ["quitados", "Actividades que la usuaria quitó solo por hoy o para siempre."],
    ["habitos", "Casillas propias que la usuaria agrega a su lista diaria."],
    ["dias", "Por cada fecha: casillas marcadas, vasos, ánimo, puntos, excepción y notas."],
    ["avisos", "Cada aviso del coach: estado, acción, tono, resultado y valores Q del momento."],
    ["checkins", "Mensajes del área de ánimo con sentimiento, emociones detectadas y temas."],
    ["eventos y examenes", "Cambios de la semana que el planificador debe respetar."],
    ["actividades", "Bloques fijos con días, horario y fechas de inicio y fin."],
    ["excepciones", "Días especiales con causa, rango de fechas, días que se repiten y efecto."],
    ["finanzas", "Ingresos y gastos en bolivianos con categoría. Nunca guarda números de cuenta."],
    ["alarmas", "Alarmas propias, como el sorteo de inscripción."],
], anchos=[1.8, 6], nota="Las sesiones abiertas viven en la memoria del servidor con vencimiento. Después de cinco claves equivocadas el inicio de sesión se bloquea unos minutos.")

# ---------------------------------------------------------------- 4 metodologia
h1("4. Metodología")
h2("4.1 Enfoque del trabajo")
ps(
    "El trabajo siguió un ciclo parecido a CRISP-DM adaptado al refuerzo: entender el problema y la rutina, preparar los datos y los documentos, "
    "construir el entorno, entrenar, evaluar con datos nuevos y desplegar en una aplicación que sigue aprendiendo. Cada paso quedó como una fase "
    "con su script propio dentro de la carpeta `pipeline`, de modo que se pueda ejecutar una sola fase o todas juntas.",
)
tabla("Fases del pipeline", ["Fase", "Nombre", "Qué produce"], [
    [f"F{n:02d}", limpiar(manifiesto(n)["nombre"]), limpiar(manifiesto(n)["resumen"])] for n in range(1, 13)
], anchos=[0.7, 2.6, 4.5])
h2("4.2 Herramientas")
tabla("Herramientas y bibliotecas", ["Herramienta", "Versión o detalle", "Uso"], [
    ["Python", "3.13 en el entrenamiento, 3.14 en la laptop", "Pipeline, agentes y servidor."],
    ["NumPy y pandas", "Arreglos y tablas", "Tablas Q, simulación y bitácoras (Harris et al., 2020; McKinney, 2010)."],
    ["scikit-learn", "K-means, PCA, Isolation Forest, HDBSCAN, OPTICS", "Minería de datos (Pedregosa et al., 2011)."],
    ["SciPy", "Pruebas de Wilcoxon y Welch", "Evaluación."],
    ["Matplotlib", "Gráficos de las fases", "Imágenes numeradas (Hunter, 2007)."],
    ["pdfplumber", "Lectura de PDF por caracteres", "Horarios y récord."],
    ["openpyxl", "Excel con estilos", "Bitácora maestra."],
    ["Flask", "Servidor local en 127.0.0.1:5173", "API de la aplicación (Grinberg, 2018)."],
    ["SQLite", "Base local", "Datos de uso."],
    ["ECharts y GSAP", "Gráficos interactivos y animación", "Interfaz y demostraciones en vivo (Li et al., 2018)."],
    ["winotify", "Notificaciones de Windows", "Avisos con la página cerrada."],
    ["Visual Studio Code", "Editor", "Ejecución de las fases."],
], anchos=[1.8, 2.6, 3.4])
h2("4.3 Reproducibilidad")
ps(
    "Cada ejecución completa recibe un identificador de corrida, por ejemplo `C20261130_105901_dbe5`, formado por la fecha, la hora y un sufijo. "
    "Todas las filas de bitácora, métricas e imágenes llevan ese identificador. Las semillas de los generadores aleatorios son fijas por algoritmo, "
    "y el registro de modelos guarda una huella SHA-1 de cada tabla Q, así la aplicación sabe exactamente qué versión está usando.",
    "La ejecución completa tarda unos 13 minutos en una laptop. La fase más pesada es el entrenamiento del coach, con 40 000 semanas por algoritmo y semilla.",
)
h2("4.4 Regla de selección fijada de antemano")
destacado("Gana el agente con mayor retorno medio sobre las 300 personas de prueba. Si la diferencia con el segundo no es significativa, p > 0,05, "
          "gana el que provoca menos respuestas Más tarde por semana.")
p("La regla se escribió en el código de la fase 8 antes de ejecutar la evaluación. Así se evita elegir la métrica que favorece al resultado que uno quería.")

# ---------------------------------------------------------------- 5 organizacion
h1("5. Organización del proyecto")
h2("5.1 Estructura de carpetas")
p("La carpeta del proyecto se llama `Bloom`. Separa el código reutilizable, los scripts de cada fase, la aplicación y los resultados.")
codigo("""Bloom/
├── bloom/                  paquete de Python con la lógica reutilizable
│   ├── rl/                 entorno del coach, algoritmos, planificador y agentes en vivo
│   ├── academico/          malla, combinador de horarios, lector de PDF y récord
│   ├── mineria/            tipos de día, sentimiento, anomalías, pronóstico y conversación
│   ├── rutas.py            rutas del proyecto
│   ├── estilo.py           tema de los gráficos
│   └── bitacora.py         clase Fase: imágenes numeradas, métricas y bitácora
├── pipeline/               fase_01 a fase_12 y ejecutar_todo.py
├── app/                    servidor Flask, base de datos, reloj de avisos y lógica
│   └── web/                páginas, estilos, scripts, fuentes y emojis sin internet
├── config/                 perfil base, mallas por mención y plantilla de usuario
├── datos_fuente/           ofertas de horarios ya convertidas a JSON
├── modelos/                tablas Q entrenadas y registro de modelos con su huella
├── salidas/                una carpeta por fase con img, datos y manifest.json
├── bitacora/               bitácoras por fase y bitácora maestra en CSV y Excel
├── audios/                 sonidos de alarma y avisos, con LEEME.txt
├── publicar/               script que crea el dashboard público y su adaptador
├── docs/                   dashboard estático para GitHub Pages
├── informe/                este informe, sus capturas y su generador
├── _privado/               documentos personales. No se sube al repositorio
├── instalar.bat            instala todo y crea los accesos directos
└── README.md               guía rápida""".split("\n"), "Estructura de carpetas del proyecto Bloom")
tabla("Archivos de entrada y salida principales", ["Archivo", "Contenido"], [
    ["salidas/fase_NN/manifest.json", "Resumen de la fase: objetivo, teoría, entradas, salidas, métricas, hallazgos e imágenes con su explicación."],
    ["salidas/fase_NN/img/FNN_MM_*.png", "Imágenes numeradas de la fase, unas diez por fase."],
    ["salidas/fase_NN/datos/*.csv", "Datos que respaldan cada imagen y alimentan las demostraciones en vivo."],
    ["bitacora/fase_NN.csv", "Bitácora de la fase: paso, acción, detalle, métrica, valor e imagen."],
    ["bitacora/bitacora_maestra.xlsx", "Hojas Portada, Fases, Bitácora, Métricas, Imágenes y Corridas con colores."],
    ["modelos/coach/q_coach_final.npz", "Tabla Q del coach ganador y su tabla de visitas."],
    ["modelos/planificador/q_plan_final.npz", "Tabla Q del planificador."],
    ["modelos/registro_modelos.json", "Versión, algoritmo, métricas y huella SHA-1 de cada modelo."],
    ["app/modelos_app.json", "Paquete que la aplicación carga al iniciar."],
], anchos=[2.8, 5])
h2("5.2 Cómo se ejecuta")
lista([
    "**Instalar una sola vez.** Doble clic en `instalar.bat`. Crea el entorno `.venv`, instala las bibliotecas, descomprime los modelos, crea el acceso Bloom en el escritorio y lo agrega al inicio de Windows.",
    "**Usar la aplicación.** Doble clic en el icono Bloom. Se abre en una ventana propia de Edge sin barra de direcciones. Cerrar la ventana no detiene el servidor, por eso los avisos siguen llegando.",
    "**Volver a entrenar.** En Visual Studio Code se abre la carpeta, se elige el intérprete de `.venv` y se ejecuta `pipeline/ejecutar_todo.py`. Acepta `--rapido` para una prueba corta, `--desde N` para empezar en una fase y `--solo-bitacora` para rehacer la bitácora maestra.",
    "**Defensa sin internet.** En la pantalla de inicio el botón Proceso abre la vista de la defensa sin contraseña.",
], num=True)
codigo(["cd Bloom", ".venv\\Scripts\\activate", "python pipeline\\ejecutar_todo.py            # las 12 fases, unos 13 minutos",
        "python pipeline\\ejecutar_todo.py --desde 7  # desde el entrenamiento", "python pipeline\\fase_08_evaluacion_coach.py  # una sola fase",
        "python pipeline\\ejecutar_todo.py --solo-bitacora"], "Consola de Visual Studio Code")
