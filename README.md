# Bloom

Coach personal y planificador semanal con aprendizaje por refuerzo. Proyecto de Machine Learning, carrera de Informática, UMSA.

Bloom tiene dos agentes tabulares entrenados en simulación:

1. **Coach.** Cada hora decide si avisar y de qué: agua, estudio, tarea o dormir. El tono del aviso lo elige un bandido de Thompson. Aprende de cada respuesta: Listo, Más tarde o sin respuesta.
2. **Planificador.** Coloca estudio, gym, quehaceres y repasos alrededor de la universidad, la pasantía y el trabajo. Reorganiza la semana cuando aparece un evento, un examen o se quita una actividad.

Q-learning, SARSA, Expected SARSA y Dyna-Q se comparan con métricas y pruebas estadísticas en personas simuladas nunca vistas. La app funciona sin internet, con avisos de Windows aunque la página esté cerrada.

## Instalar en Windows

1. Instala Python 3 desde python.org y marca la opción Add to PATH.
2. Descarga este repositorio y haz doble clic en `instalar.bat`.
3. Abre Bloom con el acceso directo del escritorio. También se abre solo al encender la computadora.

La primera vez la app pide crear un perfil: nombre, usuario, contraseña y mención. Después puedes subir tu record académico en PDF desde la sección Estudio y los horarios de inscripción en PDF.

## Personalizar

| Qué | Dónde |
|---|---|
| Rutina semanal, horas fijas y tareas flexibles | `config/perfil_base.json`, o una copia llamada `config/perfil_local.json` que no se sube a GitHub |
| Malla de la mención | `config/menciones/`. La de Inteligencia Artificial y Ciencias de Datos está verificada; para otra mención copia `personalizada.json` y completa las materias y prerrequisitos |
| Sonidos | carpeta `audios`, ver `LEEME.txt` |
| Paleta, modo oscuro, metas, bloqueo por inactividad | sección Ajustes de la app |

Si olvidas la contraseña ejecuta `restablecer_clave.bat`.

## Uso diario

- **Cerrar la ventana no apaga Bloom.** El servidor sigue corriendo en segundo plano y los avisos llegan como notificación de Windows. Para volver a abrir la ventana usa el icono Bloom del escritorio.
- **Al encender la laptop** Bloom arranca solo. Si alguna vez no abre, haz doble clic en `iniciar_bloom.vbs` y después en el icono Bloom.
- **Avisos:** nada del coach mientras duermes, sin sonido durante las clases y normales el resto del día. Se ajusta en Ajustes.
- **Actividades fijas** en Mi semana: clases, pasantía, trabajo o cualquier otra, con fecha de inicio y fin. Terminar no borra nada.
- **Días especiales:** viaje, enfermedad, iglesia todo el día o cualquier causa, una vez o repetidos.
- **Horario de inscripción:** sube el PDF, mira la lectura en vivo, revisa las alertas y compara cada clase con el PDF original con un clic.
- **Proceso:** el botón Proceso del inicio abre la vista de la defensa. Cada fase tiene su demostración en vivo con reproducir, pausar y paso a paso. Salir al login vuelve al inicio.

## Pipeline

Doce fases en `pipeline/`, cada una con unas diez imágenes numeradas, su bitácora y su manifest:

| Fase | Contenido |
|---|---|
| 01 | Perfil, rutina y capacidad semanal |
| 02 | Extracción de PDF de horarios y record |
| 03 | Oferta académica y combinaciones de inscripción |
| 04 | Malla, prerrequisitos y ruta de avance |
| 05 | Tipos de día con K-means, HDBSCAN y OPTICS |
| 06 | MDP, ecuación de Bellman, iteración de valor y de política, TD(0) |
| 07 | Entrenamiento del coach con fotos del entrenamiento |
| 08 | Evaluación y selección del algoritmo |
| 09 | Política aprendida y función de valor |
| 10 | Robustez, hiperparámetros, bandido de tono y adaptación en vivo |
| 11 | Agente planificador de la semana |
| 12 | Minería del historial y despliegue |

```
cd pipeline
python ejecutar_todo.py            # corrida completa, unos 15 minutos
python ejecutar_todo.py --rapido   # prueba corta
```

La bitácora maestra queda en `bitacora/bitacora_maestra.xlsx` y la vista Proceso de la app muestra fases, imágenes, scripts, entrenamiento en vivo y resultados.

## Privacidad

Todo se guarda solo en la computadora. La carpeta `_privado`, `config/usuario_local.json` y `app/datos` no se suben a GitHub. Las contraseñas se guardan con PBKDF2 y la app nunca guarda números de cuenta.

## Créditos

Emojis 3D: Microsoft Fluent Emoji, licencia MIT. Gráficos: Apache ECharts. Animaciones: GSAP. Tipografías: Playfair Display, Cormorant Garamond, DM Sans, Great Vibes y JetBrains Mono, licencia SIL OFL.


## Dashboard publicado

Vista Proceso de solo lectura en GitHub Pages: https://1468anghie2003.github.io/Bloom_ApRef/
Código: https://github.com/1468Anghie2003/Bloom_ApRef

Para regenerarlo después de cambiar algo: `python publicar/crear_pagina_publica.py`, luego commit y push de la carpeta `docs/`.
En GitHub: Settings, Pages, Deploy from a branch, main, carpeta /docs.
