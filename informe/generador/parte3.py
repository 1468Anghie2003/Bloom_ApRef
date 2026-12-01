from base import *

C = lambda n: os.path.join(CAP, n + ".png")
A = lambda n: os.path.join(ANO, n + ".png")

h1("7. La aplicación Bloom")
h2("7.1 Arquitectura")
ps("Bloom es una aplicación local. Un servidor Flask corre en la propia laptop, en la dirección 127.0.0.1:5173, y la interfaz se abre en una ventana "
   "de Edge en modo aplicación, sin barra de direcciones. No necesita internet: las fuentes, los gráficos, las animaciones y los emojis 3D están "
   "dentro de la carpeta `app/web`.",
   "Al encender la computadora, un acceso directo en la carpeta de inicio de Windows ejecuta `iniciar_bloom.vbs`, que levanta el servidor sin "
   "ventana negra. El servidor tiene un hilo llamado Reloj que revisa cada minuto si toca la alarma de la mañana, una decisión del coach, el "
   "aviso de dormir o una alarma propia. Si la página está abierta, el aviso aparece dentro de la página con sonido. Si está cerrada, aparece como "
   "notificación de Windows con los botones Listo y Más tarde. Así un mismo aviso nunca suena dos veces.")
tabla("Componentes de la aplicación", ["Archivo", "Responsabilidad"], [
    ["app/servidor.py", "Rutas de la API, inicio de sesión, entrenamiento en vivo por eventos del servidor y archivos de la vista Proceso."],
    ["app/almacen.py", "Base SQLite, cifrado de claves con PBKDF2 SHA-256 y migraciones."],
    ["app/logica.py", "Perfil de la semana, actividades con fechas, días especiales, plan semanal, casillas, puntos, ánimo, progreso y finanzas."],
    ["app/avisos.py", "Reloj de avisos, reglas de sueño y clases, notificaciones de Windows, sonidos y respuestas Listo o Más tarde."],
    ["bloom/rl/vivo.py", "Agentes en uso: CoachVivo decide y aprende de cada respuesta, PlanVivo organiza la semana."],
    ["bloom/mineria/conversacion.py", "Procesamiento de lenguaje natural del asistente emocional, sin internet."],
    ["app/web/js/comun.js", "Funciones comunes de la interfaz: llamadas a la API, gráficos, burbujas, avisos y animaciones."],
    ["app/web/js/coach.js y coach2.js", "Pantallas del área personal."],
    ["app/web/js/proceso.js y demos.js", "Vista de defensa y las doce demostraciones en vivo."],
    ["app/web/js/mascotas.js", "Canela, Nacho y Annia: mascotas que siguen el cursor."],
], anchos=[2.6, 5.2])
codigo("""Laptop de la usuaria
 ├─ Inicio de Windows ─► iniciar_bloom.vbs ─► servidor.py en 127.0.0.1:5173
 │                                              ├─ Flask: API y páginas
 │                                              ├─ SQLite: app/datos
 │                                              ├─ CoachVivo y PlanVivo: tablas Q entrenadas
 │                                              └─ Reloj: cada minuto revisa avisos y alarmas
 │                                                     ├─ página abierta  ─► aviso dentro de la página
 │                                                     └─ página cerrada  ─► notificación de Windows
 └─ Icono Bloom ─► abrir_bloom.vbs ─► Edge en modo aplicación""".split("\n"), "Flujo de arranque y avisos")

h2("7.2 Pantalla de inicio")
n = fig(A("A01_login"), "Pantalla de inicio de sesión",
        "1 perfiles creados en esta computadora. El nombre real se cubrió para el informe. 2 contraseña. 3 crear un perfil nuevo. 4 acceso a la vista Proceso "
        "sin contraseña, pensado para la defensa. 5 modo claro u oscuro. 6 mascotas que siguen el cursor.")
ps(f"La Figura {n} es la primera pantalla. Bloom permite varios perfiles en la misma computadora y cada uno tiene su propia base de datos, sus "
   "horarios y su agente. La contraseña se guarda cifrada con PBKDF2 y 240 000 iteraciones, y después de cinco intentos fallidos el inicio se bloquea "
   "unos minutos. Si la aplicación queda sin uso, la pantalla se bloquea sola y pide la contraseña otra vez.")
n = fig(C("L02_registro"), "Creación de un perfil nuevo",
        "Se elige nombre, usuario, contraseña, mención, paleta de colores y nombres de las mascotas. Al crear el perfil, la persona empieza con el agente "
        "ya entrenado en simulación y con la rutina base, que luego cambia en Mi semana.")
p(f"Cualquier estudiante puede usar Bloom con sus propios datos, como muestra la Figura {n}. Las menciones sin malla oficial cargada usan una "
  "plantilla que se completa en `config/menciones/personalizada.json`.")

h2("7.3 Vista Proceso, la cara de la defensa")
ps("La vista Proceso reúne todo lo que la docente necesita ver del aprendizaje por refuerzo: los componentes, las doce fases con sus demostraciones, "
   "el entrenamiento en vivo, la planificación en vivo, los resultados, las conclusiones y la bitácora. Funciona sin internet y sin iniciar sesión.")
n = fig(A("A02_proceso_inicio"), "Inicio de la vista Proceso",
        "1 menú de secciones. 2 título y resumen del proyecto. 3 botón Salir al login para volver a la pantalla de inicio. 4 modo claro u oscuro. "
        "5 botones para recorrer las fases o ir directo al entrenamiento.")
fig(C("P02_componentes"), "Ciclo del aprendizaje por refuerzo en Bloom",
    "El ciclo es interactivo. Al hacer clic en cada pieza se explica qué es en teoría y qué es en este proyecto. Abajo están las tres ecuaciones de Bellman que usan los algoritmos.")
for k, t in [("estado", "Estado"), ("accion", "Acción"), ("politica", "Política")]:
    fig(C(f"P02_componente_{k}"), f"Componente {t} seleccionado en el ciclo",
        f"Al elegir {t} el panel derecho muestra su definición teórica y su significado en Bloom. Así se recorre cada pieza durante la exposición.", alto_max=11)
fig(C("P03_fases_linea"), "Línea de tiempo de las doce fases",
    "Cada círculo es una fase. Al elegir una se abre su panel con entrada, proceso, salida y las pestañas de demostración, imágenes, métricas, script y hallazgos.")
for t, nom, d in [("img", "Imágenes numeradas", "Galería con las imágenes de la fase y su código. Al hacer clic se abren en grande."),
                  ("met", "Métricas", "Cada métrica con su valor e interpretación, leídas del manifiesto de la fase."),
                  ("cod", "Script principal", "El script de la fase completo, con resaltado, tal como se ejecuta en Visual Studio Code."),
                  ("hal", "Hallazgos", "Lo que se aprendió en la fase, escrito al cerrar la ejecución.")]:
    fig(C(f"P04_fase07_{t}"), f"Pestaña {nom} de la fase 07", d, alto_max=12)
fig(C("P05_lightbox"), "Imagen ampliada con su explicación", "Las flechas recorren todas las imágenes de la fase. La explicación es la misma que aparece en este informe.")
h3("Entrenamiento en vivo")
ps("Esta sección cumple el pedido de ver al modelo entrenándose. Al pulsar Entrenar, el servidor entrena Q-learning y SARSA al mismo tiempo sobre "
   "semanas simuladas y envía cada resultado al navegador por eventos del servidor. Se ven el retorno por semana, el error TD, los estados que el agente ya "
   "conoce, los Más tarde, las acciones que elige y la suma de recompensas contra castigos. Abajo, la última semana simulada muestra cada aviso con su resultado.")
fig(C("P06_vivo_inicio"), "Entrenamiento en vivo a los pocos segundos", "Al inicio el retorno es bajo, el error TD es alto y la tabla Q casi no tiene estados conocidos.", alto_max=21)
fig(C("P06_vivo_fin"), "Entrenamiento en vivo al terminar 6 000 semanas",
    "El retorno sube, el error TD baja, los estados conocidos se estabilizan y los Más tarde bajan. La prueba en doce personas nuevas aparece arriba a la derecha.", alto_max=21)
fig(C("P07_fotos_inicio"), "Foto del entrenamiento en la semana 0",
    "Como los cuadros del péndulo que mostró la docente, cada foto es una semana completa del agente. Al inicio hay muchos avisos ignorados y Más tarde.", alto_max=10)
fig(C("P07_fotos_fin"), "Foto del entrenamiento en la última semana",
    "Al final los avisos se ordenan en las horas en que la persona cumple. La barra permite recorrer las 16 fotos de cada algoritmo.", alto_max=10)
h3("Planificación en vivo")
ps("La planificación en vivo usa el planificador entrenado. Primero se dibujan los bloques fijos. Después, para cada actividad flexible, el agente revisa "
   "los huecos permitidos y elige el de mayor valor Q. Debajo se lista cada decisión con su valor y la segunda mejor opción. Si se marca un cambio, como "
   "un examen el jueves o un evento, y se pulsa Organizar, la semana se rehace y los bloques del agente buscan otro lugar.")
fig(C("P08_plan_inicio"), "Planificación en vivo de la semana base", "Los bloques con borde punteado son los que colocó el agente.", alto_max=21)
fig(C("P08_plan_cambios"), "Planificación en vivo después de agregar un examen y un evento",
    "El agente movió los repasos antes del examen y sacó las actividades que chocaban con el evento. El resumen indica cuántos bloques colocó y cuántos minutos de estudio quedaron.", alto_max=21)
h3("Resultados, conclusiones y bitácora")
fig(C("P09_resultados"), "Sección de resultados y defensa del ganador",
    "Arriba se justifica por qué ganó Q-learning. Las barras comparan el retorno de todas las políticas con su intervalo de confianza, el gráfico de dispersión "
    "cruza retorno y Más tarde, y la tabla lista las pruebas estadísticas.", alto_max=21)
fig(C("P10_conclusiones"), "Conclusiones con su evidencia", "Cada conclusión tiene un gráfico o una imagen de la fase de donde sale. Al hacer clic se abre la figura.", alto_max=16)
for k, t in enumerate(["el retorno de los cuatro algoritmos", "los valores p de Q-learning frente a cada rival", "el retorno contra los Más tarde, que decide el empate"]):
    fig(C(f"P11_porque_{k}"), f"¿Por qué ganó? Paso {k + 1}", f"El paso {k + 1} muestra {t}.", alto_max=9)
fig(C("P12_matriz"), "Matriz de valores p y comparador persona por persona",
    "Cada celda es una prueba de Wilcoxon entre dos políticas sobre las mismas personas. Verde indica que la fila gana con diferencia significativa y rosa que pierde. "
    "Al hacer clic en una celda el comparador de la derecha muestra el histograma de diferencias por persona.", alto_max=13)
fig(C("P12_comparador_reglas"), "Comparador entre Q-learning y reglas fijas",
    "Diferencia media de 11,78 puntos, d de Cohen 0,58 y 70 % de personas que mejoran. Las barras borgoña son personas en las que gana Q-learning.", alto_max=13)
fig(C("P13_hallazgos"), "Hallazgos de todas las fases", "Resumen de lo aprendido en cada fase, leído de los manifiestos.", alto_max=16)
fig(C("P14_bitacora"), "Bitácora del proyecto en la vista Proceso",
    "Tabla con filtros por fase y por tipo, buscador y descarga del Excel maestro. Los indicadores muestran registros, métricas, imágenes y corridas.", alto_max=18)
fig(C("P15_oscuro"), "Vista Proceso en modo oscuro", "Las cinco paletas tienen versión clara y oscura.", alto_max=11)

h2("7.4 Área personal")
ps("Al iniciar sesión se abre el área personal. A la izquierda está el menú con Hoy, Mi semana, Estudio, Finanzas, Ánimo, Progreso, Mi agente y Ajustes. "
   "Las capturas de esta sección se tomaron con datos de demostración: los movimientos de dinero, los mensajes y los registros son de ejemplo.")
h3("Hoy")
n = fig(A("A04_hoy"), "Pantalla Hoy",
        "1 menú del área personal. 2 anillo de puntos del día. 3 vasos de agua, 8 vasos de 250 ml. 4 minutos de estudio contra la meta. 5 horario de despertar y dormir. "
        "6 marcar el día como especial. 7 lista de hoy con casillas. Las de borde punteado las organizó el agente. 8 Canela, la mascota del área personal. "
        "9 próxima actividad y próxima decisión del coach.")
ps(f"La Figura {n} es la pantalla principal. Cada casilla cumplida suma puntos, sin rachas: un día fallado no borra lo anterior. Al pasar el mouse "
   "sobre una casilla se puede quitar solo por hoy o para siempre, y el agente reorganiza lo que falta.")
fig(C("C02_dia_especial"), "Registrar un día especial",
    "Se escribe cualquier causa, como viaje, enfermedad o iglesia todo el día. Puede ser un solo día, un rango o repetirse ciertos días de la semana. "
    "El efecto puede ser sin metas ni avisos, metas a la mitad o solo sin avisos.", alto_max=12)
h3("Mi semana")
n = fig(A("A05_semana"), "Pantalla Mi semana",
        "1 cambiar de semana. 2 registrar un examen. 3 agregar un evento. 4 reorganizar. 5 leyenda de colores por categoría. 6 semana organizada por el agente. "
        "7 activar o desactivar la pasantía.")
p(f"En la Figura {n} todo lo que tiene borde punteado lo colocó el planificador. Cuando se agrega un evento o un examen, la semana se vuelve a organizar.")
fig(C("C05_evento"), "Agregar un evento a la semana", "El evento se vuelve un bloque fijo y las actividades flexibles que chocaban se mueven.", alto_max=11)
fig(C("C06_examen"), "Registrar un examen con la fecha y hora del horario",
    "Al elegir la materia aparecen sus próximas clases según el horario guardado. Con un clic se copia la fecha y la hora. El agente agrega tres repasos en los días previos.", alto_max=12)
fig(C("C07_actividades"), "Mis actividades fijas",
    "Clases, pasantía, trabajo, inglés e iglesia son actividades con fecha de inicio y de fin. Terminar una no la borra, queda en el historial y se puede reanudar.", alto_max=18)
fig(C("C08_actividad_nueva"), "Nueva actividad con vigencia",
    "Ejemplo de una pasantía de verano que empieza el 10 de enero y termina el 28 de febrero. Se puede indicar si ocupa todo el tiempo y si los avisos van sin sonido.", alto_max=12)
h3("Estudio")
n = fig(A("A06_estudio"), "Pantalla Estudio con el mapa de prerrequisitos",
        "1 mención. 2 indicadores de avance. 3 mapa de prerrequisitos por semestre. 4 suponer aprobadas las materias en curso para planificar el siguiente semestre.")
fig(C("C10_malla_suponer"), "Mapa de prerrequisitos suponiendo aprobadas las materias en curso",
    "Al activar la opción se habilitan las materias que dependen de las que se cursan. Al hacer clic en una materia se simula aprobarla y se ve qué abre.", alto_max=12)
ps("El armado del horario empieza subiendo el PDF que entrega la carrera. Mientras Bloom lo lee, la lectura se muestra en vivo con el mismo motor de la fase 2.")
fig(C("C11_lectura_vivo"), "Lectura en vivo de un PDF subido", "El rayo recorre el PDF y a la derecha aparecen las materias y paralelos que se van entendiendo.", alto_max=12)
fig(C("C12_lectura_fin"), "Resultado de la lectura",
    "Resumen con la cantidad de materias, lo que conviene revisar y las páginas leídas. En este PDF dos paralelos tienen una sesión extra el viernes, y la capa interna del PDF confirma a qué paralelo pertenece.", alto_max=12)
n = fig(A("A07_combinaciones"), "Combinaciones de inscripción",
        "1 cuántas combinaciones se revisaron y cuántas no tienen choques. 2 avisos de validación con botón para ver la fila en el PDF. 3 opciones según cada perspectiva con su puntaje. "
        "4 horario con las horas a la izquierda, sigla, paralelo resaltado, materia y aula. Las franjas grises son pasantía y trabajo. 5 tabla para la inscripción con sigla, paralelo, docente, horario y aula. "
        "6 copiar siglas y paralelos. 7 usar como horario del semestre.")
ps(f"En la Figura {n} cada clase del horario se puede tocar para abrir el recorte del PDF original. Esto se agregó para que una lectura equivocada no "
   "termine en una inscripción equivocada. Si no se marca ninguna materia, Bloom usa las recomendadas por el mapa de prerrequisitos que estén en la oferta.")
fig(C("C14_viernes_libre"), "Opción con el viernes libre", "Otra perspectiva de la misma búsqueda. El puntaje se explica en palabras debajo de la tabla.", alto_max=14)
fig(C("C15_evidencia"), "Evidencia del PDF original", "Recorte de la página con la fila del paralelo y, debajo, lo que leyó Bloom para comparar.", alto_max=10)
fig(C("C16_plan_b"), "Plan B si se llena un cupo", "Para cada materia de la recomendada se muestra la mejor alternativa si su paralelo se llena en el sorteo.", alto_max=8)
fig(C("C17_usar_horario"), "Guardar la combinación como horario del semestre",
    "Las clases reemplazan el bloque general de clases en las fechas indicadas. Desde ahí el planificador, los avisos y el calendario de exámenes usan el horario real.", alto_max=9)
fig(C("C18_estudio_completo"), "Área de estudio completa", "Mapa, armado de horario y alarmas del sorteo en una sola página.", alto_max=22)
h3("Finanzas")
fig(C("C19_finanzas_completa"), "Pantalla Finanzas",
    "Ingresos y gastos en bolivianos con categoría, gráficos de reparto, gasto diario e historial mensual. El umbral de alerta se edita. Bloom no guarda números de cuenta.", alto_max=22)
h3("Ánimo")
n = fig(A("A08_animo"), "Asistente emocional",
        "1 conversación. 2 campo para escribir. 3 frases rápidas. 4 emoji 3D según la emoción. 5 termómetro del sentimiento. 6 emociones y temas detectados. 7 Annia, la mascota del área de ánimo.")
ps(f"El asistente de la Figura {n} procesa cada mensaje sin internet. Normaliza el texto, detecta 14 emociones con negaciones e intensificadores, "
   "reconoce de qué tema se habla, como exámenes, trabajo, familia o los cachorros, y recuerda lo que se dijo antes ese día. La respuesta refleja lo "
   "que la persona escribió, propone algo concreto y usa datos reales del día, como los vasos de agua o el próximo examen. Si detecta cansancio o "
   "estrés fuerte, baja la frecuencia de avisos de ese día. Si un mensaje sugiere riesgo para la vida, prioriza pedir ayuda a alguien de confianza o a emergencias.")
fig(C("C20_animo"), "Conversación con varias emociones", "El ánimo del día alimenta el estado del coach. Un ánimo bajo lleva al agente a callar más.", alto_max=13)
h3("Progreso")
n = fig(A("A10_progreso"), "Pantalla Progreso",
        "1 indicadores del periodo. 2 puntos por día con pronóstico de Holt para la semana siguiente. 3 calendario de constancia. 4 equilibrio de hábitos.")
fig(C("C21_progreso_completo"), "Progreso completo", "Incluye agua y estudio por día, áreas para mejorar, emociones del último mes y días anteriores.", alto_max=22)
fig(C("C22_dia_pasado"), "Registrar un día anterior",
    "Si un día no se usó la aplicación, se puede contar qué se hizo. El 29 de noviembre quedó registrado como día en la iglesia y el 28 como sábado típico simulado, marcado así para editarlo.", alto_max=12)
h3("Mi agente")
n = fig(A("A09_agente"), "Pantalla Mi agente",
        "1 probar el agente ahora. 2 estado actual que ve el agente. 3 valores Q de cada acción en este momento. 4 decisión y explicación. 5 creencia del bandido sobre cada tono.")
fig(C("C23_agente_completo"), "Mi agente completo",
    "Incluye cómo llegarían los avisos ahora, el plan del agente hora por hora, el simulador, las respuestas por hora y la regla de actualización.", alto_max=22)
fig(C("C24_simulador"), "Simulador ¿Qué haría si...?",
    "Se cambia el día, la hora, el agua, el estudio, las tareas, los avisos y el ánimo, y se ve cómo cambian los valores Q. Si el estado nunca apareció en el "
    "entrenamiento, el agente lo dice y por prudencia calla.", alto_max=12)
h3("Ajustes, modo oscuro y bloqueo")
fig(C("C25_ajustes_completo"), "Ajustes",
    "Horario de sueño, metas, paleta, fuentes, mascotas, sonidos, no molestar mientras duerme, sin sonido en clases, minutos del aviso de dormir, tono fijo, exploración ε, días de gym, bloques de estudio y ducha.", alto_max=22)
fig(C("C26_oscuro"), "Área personal en modo oscuro", "", alto_max=11)
fig(C("C27_bloqueo"), "Pantalla bloqueada por inactividad", "Después de los minutos indicados sin uso, la aplicación pide la contraseña otra vez.", alto_max=11)

h2("7.5 Reglas de los avisos")
tabla("Cómo y cuándo llegan los avisos", ["Situación", "Qué hace Bloom"], [
    ["Horario de sueño, de la hora de dormir a la de despertar", "No llega nada del coach. Las alarmas que la usuaria programó sí suenan."],
    ["Clase o actividad marcada sin sonido", "El aviso llega sin sonido."],
    ["Resto del día", "Aviso normal con sonido."],
    ["Día especial con efecto pausa", "Sin metas y sin avisos."],
    ["Ánimo bajo detectado por el asistente", "Avisos solo cada dos horas ese día."],
    ["Seis avisos en el día", "La máscara solo deja silencio."],
    ["Más tarde", "Castigo de −1 al agente y reintento en 20 minutos."],
    ["Sin respuesta en 45 minutos", "Se registra como ignorado, castigo de −0,3."],
], anchos=[3.4, 4.4])

h2("7.6 API del servidor")
import re as _re
src = open(os.path.join(RAIZ, "app", "servidor.py"), encoding="utf-8").read()
DESC_API = {"login": "Inicia sesión y entrega una ficha de sesión.", "logout": "Cierra la sesión.", "salir": "Cierra la sesión.", "usuarios": "Lista los perfiles de la computadora sin datos privados.",
    "registro": "Crea un perfil nuevo.", "yo": "Datos del perfil de la sesión.", "hoy": "Resumen del día con casillas, agua, estudio y próxima decisión.",
    "check": "Marca o desmarca una casilla del día.", "agua": "Suma o resta un vaso de agua.", "semana": "Plan semanal organizado por el agente.",
    "evento": "Agrega un evento a la semana.", "examen": "Registra un examen y agrega repasos.", "quitar": "Quita una actividad solo hoy o para siempre.",
    "reorganizar": "Vuelve a planificar la semana.", "checkin": "Mensaje del área de ánimo y su respuesta.", "progreso": "Historial, pronóstico y recomendaciones.",
    "finanzas": "Movimientos de dinero, resumen y alertas.", "ajustes": "Lee o guarda los ajustes del perfil.", "alarmas": "Alarmas propias como el sorteo.",
    "malla": "Mapa de prerrequisitos con el estado de cada materia.", "ofertas": "Ofertas de horarios disponibles.", "oferta": "Detalle de una oferta o subida de un PDF nuevo.",
    "coach": "Estado, decisión y valores Q del agente.", "latido": "Señal de que la página está abierta para no duplicar avisos.", "aviso": "Respuesta Listo o Más tarde a un aviso.",
    "habitos": "Casillas propias.", "proceso": "Datos de la vista Proceso.", "record": "Sube y lee el récord académico.", "clave": "Cambia la contraseña.",
    "pasantia": "Activa o desactiva la pasantía.", "mascotas": "Nombres y tipo de las mascotas.", "r": "Respuesta desde los botones de la notificación de Windows."}
filas = []
for m in _re.finditer(r'@app\.(route|get|post|delete)\("([^"]+)"(?:, methods=\[([^\]]+)\])?\)\n(?:@privado\n)?def (\w+)\([^)]*\):\n(?:    """([^"]+?)""")?', src):
    met = m.group(3).replace('"', "") if m.group(3) else m.group(1).upper().replace("ROUTE", "GET")
    doc = (m.group(5) or "").strip().split("\n")[0]
    filas.append([m.group(2), met, limpiar(doc) if doc else DESC_API.get(m.group(2).split("/")[2] if m.group(2).count("/") > 1 else m.group(2), "Página o archivo estático de la aplicación.")])
tabla("Rutas de la API de Bloom", ["Ruta", "Método", "Descripción"], filas, anchos=[3, 1.1, 3.7], peq=True,
      nota="Las rutas de /api/proceso no piden sesión porque son las de la defensa. Todas las demás piden una ficha de sesión válida.")
