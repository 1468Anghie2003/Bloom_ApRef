/* Bloom · funciones agregadas en la tercera ronda: dias especiales, actividades con fechas, examenes desde el horario,
   asistente con NLP, Annia, registro de dias anteriores, simulador del agente y mas ajustes.
   Se carga despues de coach.js y extiende sus funciones de carga. */
const DIAS_C = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
const CATS_ACT = {universidad: "Universidad", pasantia: "Pasantía", trabajo: "Trabajo", ingles: "Inglés", iglesia: "Iglesia", gym: "Gym", evento: "Otra"};
const hoyISO = () => { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };

/* ---------- dias especiales ---------- */
async function modalEspecial(pre = {}) {
  const r = await B.api("/api/excepciones");
  modal(`<div class="etiqueta">Día especial</div><h2>Sin metas por un motivo</h2>
    <label>Causa</label><input id="ex-causa" list="ex-causas" placeholder="Viaje, enfermedad, iglesia todo el día..." value="${B.html(pre.causa || "")}"><datalist id="ex-causas">${r.causas.map(c => `<option value="${B.html(c)}">`).join("")}</datalist>
    <div class="fila" style="margin-top:6px">${r.causas.map(c => `<span class="chip" data-cz="${B.html(c)}">${B.html(c)}</span>`).join("")}</div>
    <div class="dos"><div><label>Desde</label><input type="date" id="ex-desde" value="${pre.desde || hoyISO()}"></div><div><label>Hasta</label><input type="date" id="ex-hasta" value="${pre.hasta || hoyISO()}"></div></div>
    <label>Se repite estos días de la semana</label><div class="fila" id="ex-dias">${DIAS_C.map((d, i) => `<span class="chip" data-xd="${i}">${d}</span>`).join("")}</div>
    <p class="mini suave">Si no marcas días, aplica a todos los días entre las fechas. Deja Hasta vacío para que se repita siempre.</p>
    <label>Qué hace Bloom ese día</label><select id="ex-efecto"><option value="pausa">Sin metas y sin avisos</option><option value="suave">Metas a la mitad y pocos avisos</option><option value="sin_avisos">Metas normales pero sin avisos</option></select>
    <label>Nota</label><input id="ex-nota" placeholder="Opcional">
    <div class="error" id="ex-err"></div><div class="fila" style="margin-top:12px"><button class="btn" id="ex-ok">Guardar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $$("[data-cz]").forEach(c => c.onclick = () => { $("#ex-causa").value = c.dataset.cz; });
  $$("[data-xd]").forEach(c => c.onclick = () => c.classList.toggle("on"));
  $("#ex-ok").onclick = async () => {
    const x = await B.api("/api/excepciones", {method: "POST", body: {causa: $("#ex-causa").value, desde: $("#ex-desde").value, hasta: $("#ex-hasta").value,
      dias: $$("[data-xd].on").map(c => +c.dataset.xd), efecto: $("#ex-efecto").value, nota: $("#ex-nota").value}});
    if (!x.ok) { $("#ex-err").textContent = x.error; return; }
    cerrarModal(); B.aviso("Guardado", "Tu agente reorganiza la semana con ese día especial."); S.mPer?.decir("Anotado. Ese día vamos con calma."); ir(S.vista);
  };
}
$("#h-especial").onclick = () => modalEspecial();
const _cargarHoy = cargarHoy;
cargarHoy = async function () {
  await _cargarHoy();
  const r = await B.api("/api/hoy"), e = r.excepcion;
  const chip = $("#h-exc-chip");
  if (e) { chip.style.display = ""; chip.classList.add("on"); chip.innerHTML = `${B.html(e.causa)} · ${e.efecto === "suave" ? "metas a la mitad" : e.efecto === "sin_avisos" ? "sin avisos" : "sin metas"}${e.id ? ` <b data-qx="${e.id}" style="cursor:pointer">×</b>` : ""}`;
    $("#h-ahora").textContent = `Hoy es día especial: ${e.causa}. ${e.efecto === "pausa" ? "No cuentan metas y no habrá avisos." : e.efecto === "suave" ? "Metas suaves y pocos avisos." : "Sin avisos."}`;
    chip.querySelector("[data-qx]")?.addEventListener("click", async () => { await B.api("/api/excepciones/" + e.id, {method: "DELETE"}); cargarHoy(); }); }
  else chip.style.display = "none";
};

/* ---------- actividades con fechas y dias especiales en Mi semana ---------- */
const _cargarSemana = cargarSemana;
cargarSemana = async function () { await _cargarSemana(); pintarActividades(); pintarExcepciones(); };
async function pintarActividades() {
  const r = await B.api("/api/actividades"); if (!r.ok) return;
  const est = {vigente: "#7FA88B", pausada: "#B9B0A8", terminada: "#C0506A", programada: "#C9A96E"};
  $("#actividades").innerHTML = `<table class="tabla"><tr><th>Actividad</th><th>Días</th><th>Horario</th><th>Fechas</th><th>Estado</th><th></th></tr>${r.actividades.map(a => `<tr>
    <td><b>${B.html(a.titulo)}</b><div class="mini suave">${CATS_ACT[a.categoria] || a.categoria}${a.aula ? " · " + B.html(a.aula) : ""}${a.silencio ? " · avisos sin sonido" : ""}${a.tipo === "paralelo" ? " · va en paralelo" : ""}</div></td>
    <td class="mini">${a.dias.map(d => DIAS_C[d]).join(" ")}</td><td class="mini">${a.ini} a ${a.fin}</td>
    <td class="mini">${a.desde ? "desde " + a.desde : a.hasta ? "" : "siempre"}${a.hasta ? (a.desde ? "<br>" : "") + "hasta " + a.hasta : ""}</td>
    <td><span class="chip" style="border-color:${est[a.estado]};color:#fff;background:${est[a.estado]}">${a.estado}</span></td>
    <td class="fila" style="gap:4px;flex-wrap:nowrap"><button class="btn fant peq" data-ae="${a.id}">Editar</button>${a.estado === "vigente" ? `<button class="btn fant peq" data-aa="terminar" data-ai="${a.id}">Terminar</button>` : `<button class="btn fant peq" data-aa="reanudar" data-ai="${a.id}">Reanudar</button>`}
      <button class="icono-btn" data-aa="borrar" data-ai="${a.id}" title="Borrar">${B.ico("basura", 15)}</button></td></tr>`).join("")}</table>`;
  $$("[data-ae]").forEach(b => b.onclick = () => modalActividad(r.actividades.find(a => a.id === +b.dataset.ae)));
  $$("[data-aa]").forEach(b => b.onclick = async () => {
    if (b.dataset.aa === "borrar" && !confirm("¿Borrar esta actividad para siempre? Si solo terminó, usa Terminar y queda en el historial.")) return;
    await B.api(`/api/actividades/${b.dataset.ai}/${b.dataset.aa}`, {method: "POST"}); B.aviso("Listo", "Tu agente reorganiza la semana."); cargarSemana(); });
}
function modalActividad(a = {}) {
  modal(`<div class="etiqueta">${a.id ? "Editar" : "Nueva"} actividad fija</div><h2>${a.id ? B.html(a.titulo) : "Algo que se repite cada semana"}</h2>
    <label>Nombre</label><input id="ac-t" value="${B.html(a.titulo || "")}" placeholder="Pasantía en el instituto, clases, voluntariado">
    <div class="dos"><div><label>Categoría</label><select id="ac-c">${Object.entries(CATS_ACT).map(([k, v]) => `<option value="${k}" ${a.categoria === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>
      <div><label>Aula o lugar</label><input id="ac-aula" value="${B.html(a.aula || "")}"></div></div>
    <label>Días</label><div class="fila">${DIAS_C.map((d, i) => `<span class="chip ${(a.dias || []).includes(i) ? "on" : ""}" data-ad="${i}">${d}</span>`).join("")}</div>
    <div class="dos"><div><label>Desde la hora</label><input type="time" id="ac-i" value="${a.ini || "08:00"}"></div><div><label>Hasta la hora</label><input type="time" id="ac-f" value="${a.fin || "10:00"}"></div></div>
    <div class="dos"><div><label>Empieza el</label><input type="date" id="ac-d" value="${a.desde || ""}"></div><div><label>Termina el</label><input type="date" id="ac-h" value="${a.hasta || ""}"></div></div>
    <p class="mini suave">Fechas vacías significan siempre. Así una pasantía puede terminar en semanas y otra empezar en meses sin borrar nada.</p>
    <div class="fila entre"><span>Ocupa todo ese tiempo</span><span class="interruptor ${a.tipo !== "paralelo" ? "on" : ""}" id="ac-ocupa"></span></div>
    <div class="fila entre" style="margin-top:8px"><span>Avisos sin sonido en ese horario</span><span class="interruptor ${a.silencio ? "on" : ""}" id="ac-sil"></span></div>
    <div class="error" id="ac-e"></div><div class="fila" style="margin-top:12px"><button class="btn" id="ac-ok">Guardar y reorganizar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $$("[data-ad]").forEach(c => c.onclick = () => c.classList.toggle("on"));
  ["#ac-ocupa", "#ac-sil"].forEach(k => $(k).onclick = () => $(k).classList.toggle("on"));
  $("#ac-c").onchange = () => { if ($("#ac-c").value === "universidad") $("#ac-sil").classList.add("on"); };
  $("#ac-ok").onclick = async () => {
    const r = await B.api("/api/actividades", {method: "POST", body: {id: a.id, titulo: $("#ac-t").value, categoria: $("#ac-c").value, aula: $("#ac-aula").value,
      dias: $$("[data-ad].on").map(c => +c.dataset.ad), ini: $("#ac-i").value, fin: $("#ac-f").value, desde: $("#ac-d").value, hasta: $("#ac-h").value,
      tipo: $("#ac-ocupa").classList.contains("on") ? "ocupado" : "paralelo", silencio: $("#ac-sil").classList.contains("on"), activo: 1, negociable: a.negociable ?? 1}});
    if (!r.ok) { $("#ac-e").textContent = r.error; return; }
    cerrarModal(); B.aviso("Guardado", "Tu semana se reorganizó con el cambio."); cargarSemana();
  };
}
$("#act-nueva").onclick = () => modalActividad();
$("#exc-nueva").onclick = () => modalEspecial();
async function pintarExcepciones() {
  const r = await B.api("/api/excepciones"); if (!r.ok) return;
  const ef = {pausa: "sin metas ni avisos", suave: "metas a la mitad", sin_avisos: "sin avisos"};
  $("#excepciones").innerHTML = r.excepciones.length ? `<table class="tabla"><tr><th>Causa</th><th>Fechas</th><th>Se repite</th><th>Efecto</th><th></th></tr>${r.excepciones.map(e => `<tr><td><b>${B.html(e.causa)}</b><div class="mini suave">${B.html(e.nota || "")}</div></td>
    <td class="mini">${e.desde}${e.hasta ? (e.hasta !== e.desde ? " a " + e.hasta : "") : " en adelante"}</td><td class="mini">${e.dias.length ? e.dias.map(d => DIAS_C[d]).join(" ") : "todos"}</td><td class="mini">${ef[e.efecto] || e.efecto}</td>
    <td><button class="icono-btn" data-xe="${e.id}">${B.ico("basura", 15)}</button></td></tr>`).join("")}</table>` : "<p class='mini suave'>No hay días especiales registrados.</p>";
  $$("[data-xe]").forEach(b => b.onclick = async () => { await B.api("/api/excepciones/" + b.dataset.xe, {method: "DELETE"}); cargarSemana(); });
}

/* ---------- examenes con la fecha y hora del horario ---------- */
$("#b-examen").onclick = async () => {
  const r = await B.api("/api/clases_proximas");
  modal(`<div class="etiqueta">Examen</div><h2>Registrar examen</h2><p class="mini suave">El agente agrega tres repasos en los días previos.</p>
    <label>Materia</label>${r.materias.length ? `<select id="ex-mat"><option value="">Elige una materia de tu horario</option>${r.materias.map(m => `<option>${B.html(m)}</option>`).join("")}<option value="otra">Otra</option></select>` : ""}
    <input id="ex-t" placeholder="Nombre del examen" style="${r.materias.length ? "margin-top:8px" : ""}">
    <div id="ex-ses" class="fila" style="margin-top:8px"></div>
    <div class="dos"><div><label>Fecha</label><input type="date" id="ex-f"></div><div><label>Hora</label><input type="time" id="ex-h"></div></div>
    ${r.materias.length ? "" : `<p class="mini suave">Si guardas tu horario en el área académica, aquí aparecen tus próximas clases para elegir la fecha con un clic.</p>`}
    <div class="fila" style="margin-top:12px"><button class="btn" id="ex-ok">Guardar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $("#ex-mat") && ($("#ex-mat").onchange = async () => {
    const m = $("#ex-mat").value; if (!m || m === "otra") { $("#ex-ses").innerHTML = ""; return; }
    $("#ex-t").value = "Examen " + m.split(" ").slice(2).join(" ");
    const s = await B.api("/api/clases_proximas?sigla=" + encodeURIComponent(m.split(" ")[0]));
    $("#ex-ses").innerHTML = `<span class="mini suave" style="width:100%">Próximas clases, toca una:</span>` + s.sesiones.map(x => `<span class="chip" data-sf="${x.fecha}" data-sh="${x.ini}">${new Date(x.fecha + "T12:00").toLocaleDateString("es-BO", {weekday: "short", day: "numeric", month: "short"})} ${x.ini}${x.aula ? " · " + B.html(x.aula) : ""}</span>`).join("");
    $$("[data-sf]").forEach(c => c.onclick = () => { $$("[data-sf]").forEach(x => x.classList.toggle("on", x === c)); $("#ex-f").value = c.dataset.sf; $("#ex-h").value = c.dataset.sh; });
  });
  $("#ex-ok").onclick = async () => { if (!$("#ex-f").value) return B.aviso("Falta la fecha", "Elige una clase o escribe la fecha.");
    await B.api("/api/examen", {method: "POST", body: {titulo: ($("#ex-t").value || "Examen") + ($("#ex-h").value ? " · " + $("#ex-h").value : ""), fecha: $("#ex-f").value}}); cerrarModal(); cargarSemana(); };
};

/* ---------- animo: NLP con contexto y Annia ---------- */
const NOM_EMO = {alegria: "alegría", tristeza: "tristeza", ansiedad: "ansiedad", enojo: "enojo", cansancio: "cansancio", miedo: "preocupación", gratitud: "gratitud", orgullo: "orgullo",
  soledad: "soledad", calma: "calma", frustracion: "frustración", culpa: "culpa", aburrimiento: "aburrimiento", amor: "cariño"};
const COL_EMO = {alegria: "#E8B04A", tristeza: "#6F8FC0", ansiedad: "#B04A6E", enojo: "#C0506A", cansancio: "#8B7BA8", miedo: "#7A6A8A", gratitud: "#7FA88B", orgullo: "#C9A96E",
  soledad: "#5B6E8F", calma: "#8FB3A6", frustracion: "#A5615F", culpa: "#9A8478", aburrimiento: "#B9B0A8", amor: "#D98BA3"};
const pintaDetecta = r => { $("#a-detecta").innerHTML = (Object.keys(r.emociones || {}).length ? `<div class="etiqueta" style="margin-top:12px">Lo que entendí</div><div class="fila" style="justify-content:center;gap:6px;margin-top:6px">${Object.entries(r.emociones).map(([k, v]) => `<span class="chip" style="border-color:${COL_EMO[k]};color:${COL_EMO[k]}">${NOM_EMO[k] || k} ${(+v).toFixed(1)}</span>`).join("")}</div>` : "") +
  ((r.temas || []).length ? `<div class="mini suave" style="margin-top:6px">Hablas de: ${r.temas.join(", ")}</div>` : ""); };
const _cargarAnimo = cargarAnimo;
cargarAnimo = async function () {
  await _cargarAnimo();
  if (!S.mAni) S.mAni = B.mascota("#masc-animo", "annia", S.yo.ajustes.mascota_animo || "Annia");
  const r = await B.api("/api/checkin");
  const ult = r.checkins[0]; if (ult) pintaDetecta({emociones: JSON.parse(ult.emociones || "{}"), temas: (JSON.parse(ult.tema || "{}").temas || [])});
};
enviarAnimo = async function () {
  const t = $("#a-texto").value.trim(); if (!t) return;
  $("#chat").insertAdjacentHTML("beforeend", `<div class="msj yo">${B.html(t)}</div>`); $("#a-texto").value = "";
  $("#chat").insertAdjacentHTML("beforeend", `<div class="msj ella escribiendo"><img src="/web/emojis/pensativa.png" alt=""><div><span class="puntos-esc"><i></i><i></i><i></i></span></div></div>`); $("#chat").scrollTop = 1e6;
  const r = await B.api("/api/checkin", {method: "POST", body: {texto: t}});
  await new Promise(res => setTimeout(res, 700));
  $("#chat .escribiendo")?.remove();
  $("#chat").insertAdjacentHTML("beforeend", `<div class="msj ella"><img src="/web/emojis/${r.emoji}.png" alt=""><div>${B.html(r.respuesta)}</div></div>`);
  B.entra("#chat .msj:last-child", {y: 20, opacity: 0, duration: .5}); $("#chat").scrollTop = 1e6;
  pintaSent(r.sentimiento, r.emoji); pintaDetecta(r);
  setTimeout(() => { const h = $("#chat").innerHTML; cargarAnimo().then(() => { $("#chat").scrollTop = 1e6; }); }, 1600);
  if (S.mAni) { if (r.sentimiento > .25) S.mAni.feliz(); S.mAni.decir(r.sentimiento < -.15 ? "Aquí estoy contigo." : r.sentimiento > .25 ? "¡Qué alegría!" : "Te escucho."); }
};
$("#a-enviar").onclick = () => enviarAnimo(); $("#a-texto").onkeydown = e => { if (e.key === "Enter") enviarAnimo(); };
$("#a-rapidas").onclick = e => { const c = e.target.closest(".chip"); if (c) { $("#a-texto").value = c.textContent; enviarAnimo(); } };
$("#a-rapidas").innerHTML = ["Hola", "Hoy me fue muy bien", "Estoy cansada, dormí poco", "Estoy estresada con los parciales", "Me siento sola", "Cumplí mis metas", "¿Cómo voy hoy?"].map(t => `<span class="chip">${t}</span>`).join("");

/* ---------- progreso: emociones y dias anteriores ---------- */
const _cargarProgreso = cargarProgreso;
cargarProgreso = async function () {
  await _cargarProgreso();
  const r = await B.api("/api/progreso?dias=" + (S.dias || 30));
  const em = Object.entries(r.emociones?.emociones || {}).sort((a, b) => b[1] - a[1]);
  if (em.length) B.grafico("g-emo", {grid: {left: 90, right: 30, top: 10, bottom: 20}, xAxis: {type: "value", ...B.ejes()}, yAxis: {type: "category", inverse: true, data: em.map(([k]) => NOM_EMO[k] || k), ...B.ejes()},
    series: [{type: "bar", data: em.map(([k, v]) => ({value: v, itemStyle: {color: COL_EMO[k], borderRadius: 8}})), label: {show: true, position: "right", color: B.css("--suave")}}]});
  else { echarts.getInstanceByDom($("#g-emo"))?.dispose(); $("#g-emo").innerHTML = `<div class="mini suave" style="display:grid;place-items:center;height:100%">Escribe en ¿Cómo te sientes? y aquí aparecen tus emociones.</div>`; }
  $("#p-dias").innerHTML = `<table class="tabla">${r.anteriores.map(d => `<tr><td><b>${d.dia}</b> <span class="mini suave">${d.fecha.slice(8)}/${d.fecha.slice(5, 7)}</span></td>
    <td class="mini">${d.registrado ? `${d.puntos ?? 0} pts · ${d.agua ?? 0} vasos` : "<span class='suave'>sin registro</span>"}${d.excepcion ? ` · ${B.html(d.excepcion)}` : ""}${d.simulado ? " · <span style='color:var(--oro)'>simulado</span>" : ""}${d.nota ? `<div class="suave">${B.html(d.nota)}</div>` : ""}</td>
    <td><button class="btn fant peq" data-dp="${d.fecha}">${d.registrado ? "Editar" : "Registrar"}</button></td></tr>`).join("")}</table>`;
  $$("[data-dp]").forEach(b => b.onclick = () => modalDiaPasado(b.dataset.dp));
};
$("#p-registrar").onclick = () => { const d = new Date(); d.setDate(d.getDate() - 1); modalDiaPasado(new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10)); };
async function modalDiaPasado(fecha) {
  const r = await B.api("/api/hoy?fecha=" + fecha);
  modal(`<div class="etiqueta">Registrar un día que pasó</div><h2>${r.dia} ${fecha.slice(8)}/${fecha.slice(5, 7)}</h2>
    <label>Fecha</label><input type="date" id="dp-f" value="${fecha}" max="${hoyISO()}">
    <label>Fue un día especial</label><input id="dp-causa" placeholder="Iglesia todo el día, viaje, enfermedad. Vacío si fue normal" value="${B.html(r.excepcion?.causa || "")}">
    <label>Lo que hiciste</label><div class="dp-items">${r.items.map(i => `<label class="dp-it"><input type="checkbox" data-di="${i.id}" ${i.hecho ? "checked" : ""}> ${B.html(i.titulo)}${i.ini ? ` <span class="mini suave">${i.ini}</span>` : ""}</label>`).join("")}</div>
    <div class="dos"><div><label>Vasos de agua</label><input type="number" id="dp-agua" min="0" max="20" value="${r.agua}"></div><div><label>Ánimo: <b id="dp-av"></b></label><input type="range" id="dp-an" min="0" max="2" step="0.1" value="${r.animo ?? 1}"></div></div>
    <label>Nota</label><input id="dp-nota" placeholder="Qué hiciste ese día">
    <div class="fila" style="margin-top:12px"><button class="btn" id="dp-ok">Guardar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  const av = () => { const v = +$("#dp-an").value; $("#dp-av").textContent = v < .6 ? "bajo" : v < 1.4 ? "normal" : "alto"; }; av(); $("#dp-an").oninput = av;
  $("#dp-f").onchange = () => modalDiaPasado($("#dp-f").value);
  $("#dp-ok").onclick = async () => {
    const x = await B.api("/api/dia_pasado", {method: "POST", body: {fecha: $("#dp-f").value, causa: $("#dp-causa").value.trim(), agua: +$("#dp-agua").value, animo: +$("#dp-an").value,
      nota: $("#dp-nota").value, checks: Object.fromEntries($$("[data-di]").map(c => [c.dataset.di, c.checked]))}});
    if (!x.ok) return B.aviso("Revisa", x.error);
    cerrarModal(); B.aviso("Día registrado", `${x.dia.puntos} puntos para ese día.`); cargarProgreso();
  };
}

/* ---------- mi agente: modo de avisos, plan del dia, simulador ---------- */
const ICO_AC = {silencio: "·", agua: "agua", estudio: "estudio", tarea: "tarea", dormir: "dormir"};
const COL_AC = {silencio: "#B9B0A8", agua: "#8FA7C6", estudio: "#7A1F3D", tarea: "#C9A96E", dormir: "#1F2A44"};
const _cargarLab = cargarLab;
cargarLab = async function () {
  await _cargarLab();
  const r = await B.api("/api/coach"); if (!r.ok) return;
  const M = {dormida: ["Durmiendo", "Es tu horario de sueño. El coach no envía nada hasta que despiertes. Las alarmas que tú programes sí suenan."],
    silencio: ["Sin sonido", `Estás en ${r.actividad ? B.html(r.actividad) : "un horario silencioso"}. Los avisos llegan pero sin sonido.`],
    normal: ["Normal", "Los avisos llegan con sonido, en la página si está abierta o como notificación de Windows si está cerrada."]}[r.modo];
  $("#l-modo").textContent = M[0]; $("#l-modo-txt").innerHTML = M[1];
  $("#l-dia").innerHTML = r.dia.map(x => `<div class="l-h ${x.libre ? "" : "ocup"}" title="${x.hora}:05 · ${x.accion} · Q ${x.q}"><div class="mini suave">${x.hora}h</div>
    <div class="l-b" style="background:${x.libre ? COL_AC[x.accion] : "var(--borde)"}">${x.libre ? ICO_AC[x.accion] : ""}</div></div>`).join("");
  B.entra("#l-dia .l-b", {scale: 0, stagger: .03, duration: .3});
  $("#l-aprendidas").textContent = r.aprendidas;
  const hs = Array.from({length: 17}, (_, i) => 6 + i);
  B.grafico("g-hora-resp", {grid: {left: 36, right: 10, top: 30, bottom: 24}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: hs.map(h => h + "h"), ...B.ejes()}, yAxis: {type: "value", minInterval: 1, ...B.ejes()},
    series: [["cumplido", "Listo", "#8FB39A"], ["mas_tarde", "Más tarde", "#C9A96E"], ["ignorado", "Sin respuesta", "#C0506A"]].map(([k, n, c]) => ({name: n, type: "bar", stack: "r", data: hs.map(h => r.por_hora[h]?.[k] || 0), itemStyle: {color: c}}))});
  simular();
};
const SIM = {ex: false, oc: false, dia: (new Date().getDay() + 6) % 7};
$("#s-dia-q").innerHTML = DIAS_C.map((d, i) => `<span class="chip ${i === SIM.dia ? "on" : ""}" data-sdq="${i}">${d}</span>`).join("");
$$("[data-sdq]").forEach(c => c.onclick = () => { SIM.dia = +c.dataset.sdq; $$("[data-sdq]").forEach(x => x.classList.toggle("on", x === c)); simular(); });
const simular = async () => {
  const v = id => +$(id).value;
  $("#sv-hora").textContent = v("#s-hora-q") + ":05"; $("#sv-agua").textContent = v("#s-agua-q"); $("#sv-est").textContent = v("#s-est-q"); $("#sv-tar").textContent = v("#s-tar-q");
  $("#sv-av").textContent = v("#s-av-q"); $("#sv-an").textContent = v("#s-an-q") < .6 ? "bajo" : v("#s-an-q") < 1.4 ? "normal" : "alto";
  const r = await B.api("/api/coach/simular", {method: "POST", body: {dia: SIM.dia, hora: v("#s-hora-q"), agua: v("#s-agua-q"), estudio_bloques: v("#s-est-q"), tareas_pend: v("#s-tar-q"), avisos: v("#s-av-q"), animo: v("#s-an-q"), examen: SIM.ex ? 1 : 0, ocupado: SIM.oc}});
  if (!r.ok) return; const d = r.decision, qs = Object.entries(d.q_todas), perm = new Set(d.permitidas);
  B.grafico("g-sim", {grid: {left: 70, right: 80, top: 10, bottom: 20}, xAxis: {type: "value", ...B.ejes()}, yAxis: {type: "category", data: qs.map(x => x[0]), ...B.ejes()},
    series: [{type: "bar", data: qs.map(([k, v]) => ({value: v, itemStyle: {color: k === d.accion ? B.css("--pri") : perm.has(k) ? B.css("--pri2") : B.css("--borde"), borderRadius: 8}})),
      label: {show: true, position: "right", color: B.css("--suave"), formatter: p => perm.has(p.name) ? p.value : "bloqueada"}}]});
  const bloq = qs.filter(([k]) => !perm.has(k)).map(([k]) => k);
  const nuevo = d.permitidas.every(k => d.q_todas[k] === 0);
  $("#sim-txt").innerHTML = `Elegiría <b>${d.accion}</b>. Estado ${d.s}: tipo de día ${B.html(d.info.tipo_dia)}.${bloq.length ? ` Bloqueadas por las reglas: ${bloq.join(", ")}.` : ""}` +
    (d.permitidas.length === 1 ? " A esa hora estás ocupada, por eso solo puede callar." : nuevo ? " Este estado no apareció en el entrenamiento: todos sus valores Q valen 0 y por prudencia calla. Lo aprenderá cuando lo viva contigo." : "");
};
["#s-hora-q", "#s-agua-q", "#s-est-q", "#s-tar-q", "#s-av-q", "#s-an-q"].forEach(k => $(k).oninput = simular);
$("#s-ex-q").onclick = () => { SIM.ex = !SIM.ex; $("#s-ex-q").classList.toggle("on", SIM.ex); simular(); };
$("#s-oc-q").onclick = () => { SIM.oc = !SIM.oc; $("#s-oc-q").classList.toggle("on", SIM.oc); simular(); };

/* ---------- ajustes extra ---------- */
const _cargarAjustes = cargarAjustes;
cargarAjustes = async function () {
  await _cargarAjustes();
  const a = S.yo.ajustes;
  $$("[data-aj]").forEach(t => { t.classList.toggle("on", a[t.dataset.aj] !== false); t.onclick = async () => { const on = !t.classList.contains("on"); t.classList.toggle("on", on);
    a[t.dataset.aj] = on; await B.api("/api/ajustes", {method: "POST", body: {[t.dataset.aj]: on}}); if (t.dataset.aj === "animaciones") document.documentElement.classList.toggle("sin-anim", !on); }; });
  $("#aj-avd").value = a.aviso_dormir_min || 30; $("#aj-tono").value = a.tono_fijo || ""; $("#aj-eps").value = a.explorar ?? 0.05; $("#aj-eps-v").textContent = (+$("#aj-eps").value).toFixed(2);
  $("#aj-eps").oninput = () => $("#aj-eps-v").textContent = (+$("#aj-eps").value).toFixed(2);
  const gym = a.flex_gym_dias || ["martes", "jueves", "sabado"], dn = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"];
  $("#aj-gym").innerHTML = dn.map((d, i) => `<span class="chip ${gym.includes(d) ? "on" : ""}" data-gd="${d}">${DIAS_C[i]}</span>`).join("");
  $$("[data-gd]").forEach(c => c.onclick = () => c.classList.toggle("on"));
  $("#aj-estv").value = a.estudio_veces || 3; $("#aj-ducha").value = a.ducha_cada || 2; $("#aj-m3").value = a.mascota_animo || "Annia";
};
$("#aj-avisos-g").onclick = async () => { const b = {aviso_dormir_min: +$("#aj-avd").value, tono_fijo: $("#aj-tono").value || null, explorar: +$("#aj-eps").value};
  await B.api("/api/ajustes", {method: "POST", body: b}); Object.assign(S.yo.ajustes, b); B.aviso("Guardado", "Tu agente usa los nuevos ajustes desde el próximo aviso."); };
$("#aj-habitos-g").onclick = async () => { const b = {flex_gym_dias: $$("[data-gd].on").map(c => c.dataset.gd), estudio_veces: +$("#aj-estv").value, ducha_cada: +$("#aj-ducha").value, mascota_animo: $("#aj-m3").value || "Annia"};
  await B.api("/api/ajustes", {method: "POST", body: b}); Object.assign(S.yo.ajustes, b); S.mAni = null; B.aviso("Guardado", "La semana se reorganizó con tus hábitos."); };
if (S.yo?.ajustes?.animaciones === false) document.documentElement.classList.add("sin-anim");
