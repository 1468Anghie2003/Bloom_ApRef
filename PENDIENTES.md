# Ronda 3 de cambios (30 nov 2026, 14:30)

Pedidos de Anghie en esta ronda. Marcar [x] al terminar.

## Proceso (defensa)
- [x] Lightbox de imágenes queda borroso sin mostrar la imagen
- [x] Ciclo de componentes: texto blanco sobre pastel no se lee
- [x] Botón para salir de Proceso al login
- [x] Fases: reproducción play pausa paso velocidad y demo EN VIVO de cada fase con datos reales
- [x] Conclusiones con imágenes y gráficos interactivos
- [x] Mejorar entrenamiento en vivo y más gráficas de RL
- [ ] Explicarle cómo funciona Planificación en vivo

## Horario
- [ ] Verificar lector con sus PDF reales en _privado
- [ ] Mostrar aulas, resaltar paralelo, sigla completa
- [ ] Grilla con horas a la izquierda como horario clásico
- [ ] Bug: BD2 sale solo viernes. Cada materia suele ir 2 días de 2 h
- [ ] Combinaciones mejores. Qué pasa si no marca nada
- [ ] Exámenes pueden tomar fecha y hora del horario

## Coach
- [ ] Sin avisos mientras duerme. En clases sin sonido. Fuera de eso normal
- [ ] Actividades con vigencia (desde hasta), agregar y quitar libremente
- [ ] Excepciones del día con causas propias, una vez o repetidas
- [ ] Ánimo con NLP y contexto de conversación, offline
- [ ] Progreso con registro previo de 2 días. 29 nov todo el día en la iglesia
- [ ] Mi agente con más cosas. Ajustes con más parámetros
- [ ] Mascota Annia, cachorra naranja

## Notas
- Carpeta vieja en ApRefuerzo ya borrada. Solo queda Bloom.
- En la laptop NO sobrescribir app/datos (su base de datos).

## Hecho en esta ronda (detalle técnico)
- app/web/js/demos.js: reproductor y demos de las 12 fases. B.entra en comun.js evita que las animaciones dejen cosas invisibles.
- Lector de horarios con traza, validación (2 sesiones de 2 h) y posición en el PDF para evidencia. Ofertas regeneradas con fuente_pdf.
- Combinador nuevo: puntaje 0 a 100 explicado, inglés no choca, perspectivas variadas (viernes libre, menos choques, docentes, menos días, sin horas muertas). Fase 03 re-ejecutada.
- Pendiente: correr ejecutar_todo.py --solo-bitacora para rehacer la bitácora maestra con la nueva corrida de F03.
