/* Bloom: cara personal. Cada vista carga sus datos del servidor local y los dibuja con animaciones. */
if (!B.token()) location.href = "/";
B.efectos();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const S = {yo: null, vista: "hoy", lunes: null, sim: new Set(), tipoMov: "gasto", dias: 30};
const CAT = {universidad: "#7A1F3D", pasantia: "#1F2A44", trabajo: "#8B6B4E", ingles: "#9B86C9", cachorros: "#D98BA3", cuidado: "#C9A96E",
  transporte: "#8FA7C6", comida: "#8FB39A", iglesia: "#A0789A", evento: "#E07A5F", estudio: "#B04A6E", repaso: "#E07A5F", gym: "#2E4A7A",
  hogar: "#A57E5C", preparacion: "#C9A96E", ocio: "#9B86C9", salud: "#1F2A44", rutina: "#D98BA3", habito: "#9B86C9", propio: "#8FB39A", personal: "#8FB39A"};
const NOMCAT = {universidad: "Universidad", pasantia: "Pasantía", trabajo: "Trabajo", ingles: "Inglés", cachorros: "Cachorros", cuidado: "Cuidado",
  transporte: "Transporte", comida: "Comida", iglesia: "Iglesia", evento: "Eventos", estudio: "Estudio", repaso: "Repaso", gym: "Gym", hogar: "Hogar",
  preparacion: "Preparación", ocio: "Ocio"};

/* navegacion */
$$(".pestana").forEach(p => { if (p.dataset.i) p.insertAdjacentHTML("afterbegin", B.ico(p.dataset.i, 19)); });
const ir = v => {
  S.vista = v;
  $$(".vista").forEach(x => x.classList.toggle("on", x.id === "v-" + v));
  $$(".pestana[data-v]").forEach(p => p.classList.toggle("on", p.dataset.v === v));
  const p = $(`.pestana[data-v="${v}"]`); if (p) $("#indicador").style.top = p.offsetTop + "px";
  B.entra(`#v-${v} .tarjeta, #v-${v} .cabecera`, {y: 26, opacity: 0, stagger: .05, duration: .7, ease: "power3.out", clearProps: "all"});
  ({hoy: cargarHoy, semana: cargarSemana, estudio: cargarEstudio, finanzas: cargarFinanzas, animo: cargarAnimo, progreso: cargarProgreso, lab: cargarLab, ajustes: cargarAjustes}[v] || (() => {}))();
  history.replaceState(null, "", "#" + v);
  setTimeout(() => { B.inclinar(); Object.values(B.graficos).forEach(g => g.resize()); }, 60);
};
$$(".pestana[data-v]").forEach(p => p.onclick = () => ir(p.dataset.v));
const pintaModo = () => { const o = document.documentElement.dataset.modo === "oscuro"; $("#b-modo").innerHTML = B.ico(o ? "sol" : "luna", 19) + (o ? "Modo claro" : "Modo oscuro"); };
$("#b-modo").onclick = async () => { const m = document.documentElement.dataset.modo === "oscuro" ? "claro" : "oscuro"; B.tema(null, m); pintaModo(); await B.api("/api/ajustes", {method: "POST", body: {modo: m}}); ir(S.vista); };
$("#b-salir").onclick = async () => { await B.api("/api/salir", {method: "POST"}); sessionStorage.removeItem("bloom_token"); location.href = "/"; };

/* bloqueo por inactividad */
let ultimo = Date.now();
["pointermove", "keydown", "pointerdown", "wheel"].forEach(e => addEventListener(e, () => { ultimo = Date.now(); }, {passive: true}));
const bloquear = () => { $("#bloqueo").classList.add("on"); $("#b-clave").value = ""; setTimeout(() => $("#b-clave").focus(), 100); };
$("#b-bloquear").onclick = bloquear;
setInterval(() => { const m = (S.yo?.ajustes?.bloqueo_min || 10) * 60000; if (Date.now() - ultimo > m && !$("#bloqueo").classList.contains("on")) bloquear(); }, 5000);
const desbloq = async () => { const r = await B.api("/api/desbloquear", {method: "POST", body: {clave: $("#b-clave").value}});
  if (r.ok) { $("#bloqueo").classList.remove("on"); $("#b-error").textContent = ""; ultimo = Date.now(); } else $("#b-error").textContent = r.error || "Contraseña incorrecta."; };
$("#b-entrar").onclick = desbloq; $("#b-clave").onkeydown = e => { if (e.key === "Enter") desbloq(); };

/* latido: avisos con la pagina abierta */
const latido = async () => {
  const r = await B.api("/api/latido", {method: "POST"});
  (r.avisos || []).forEach(a => {
    B.sonar(a.sonido);
    const acc = a.aviso_id ? [["Listo", () => responder(a.aviso_id, "cumplido")], ["Más tarde", () => responder(a.aviso_id, "mas_tarde"), 1]] : [["Entendido", () => {}]];
    B.aviso(a.titulo, a.texto, acc, 0);
    if (S.mPer) S.mPer.decir(a.titulo);
  });
};
const responder = async (id, res) => {
  const r = await B.api(`/api/aviso/${id}`, {method: "POST", body: {resultado: res}});
  if (res === "cumplido") { S.mPer?.feliz(); B.sonar("logro.mp3"); }
  if (r.aprendio) B.aviso("Tu agente aprendió", `Recompensa ${r.aprendio.r}. El valor de esa decisión cambió ${r.aprendio.delta > 0 ? "hacia arriba" : "hacia abajo"}.`, [], 3500);
  if (S.vista === "hoy") cargarHoy();
};
setInterval(latido, 15000);

/* ---------- HOY ---------- */
const anillo = (pts, max) => {
  const r = 70, c = 2 * Math.PI * r, f = Math.min(1, pts / Math.max(1, max));
  $("#anillo").innerHTML = `<svg width="170" height="170"><defs><linearGradient id="ga" x1="0" x2="1"><stop offset="0" stop-color="${B.css("--pri2")}"/><stop offset="1" stop-color="${B.css("--oro")}"/></linearGradient></defs>
    <circle cx="85" cy="85" r="${r}" stroke="${B.css("--borde")}" stroke-width="14" fill="none"/>
    <circle id="arco" cx="85" cy="85" r="${r}" stroke="url(#ga)" stroke-width="14" fill="none" stroke-linecap="round" stroke-dasharray="${c}" stroke-dashoffset="${c}"/></svg>
    <div class="centro"><div><div class="numero" id="pts-num">0</div><div class="mini suave">de ${max}</div></div></div>`;
  gsap.to("#arco", {attr: {"stroke-dashoffset": c * (1 - f)}, duration: 1.4, ease: "power3.out"});
  const o = {v: 0}; gsap.to(o, {v: pts, duration: 1.2, onUpdate: () => { const e = $("#pts-num"); if (e) e.textContent = Math.round(o.v); }});
};
async function cargarHoy() {
  const d = await B.api("/api/hoy");
  if (!d.ok) return;
  S.hoy = d;
  $("#h-fecha").textContent = B.fechaLarga(d.fecha);
  const h = new Date().getHours();
  $("#h-saludo").textContent = `${h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches"}, ${S.yo.nombre}`;
  anillo(d.puntos, d.puntos_posibles);
  $("#h-pts-txt").textContent = `${d.items.filter(i => i.hecho).length} de ${d.items.length} casillas. Sin rachas: cada día cuenta por sí solo.`;
  $("#vasos").innerHTML = Array.from({length: d.agua_meta}, (_, i) => `<div class="vaso ${i < d.agua ? "lleno" : ""}" data-i="${i}"><i></i></div>`).join("");
  $("#h-litros").textContent = `${d.agua_litros} de ${(d.agua_meta * .25).toFixed(1)} L`;
  $("#h-estudio").textContent = d.estudio_min + " min";
  $("#h-estudio-meta").textContent = `Meta diaria ${d.estudio_meta} min`;
  B.grafico("g-estudio-hoy", {grid: {left: 0, right: 0, top: 6, bottom: 0}, xAxis: {type: "value", max: Math.max(d.estudio_meta, d.estudio_min), show: false}, yAxis: {type: "category", data: [""], show: false},
    series: [{type: "bar", data: [d.estudio_min], barWidth: 18, itemStyle: {borderRadius: 9, color: B.css("--pri2")}, showBackground: true, backgroundStyle: {color: B.css("--borde"), borderRadius: 9}}]});
  $("#h-desp").textContent = d.despertar; $("#h-dorm").textContent = d.dormir;
  $$("[data-exc]").forEach(c => c.classList.toggle("on", d.excepcion === c.dataset.exc));
  $("#h-ahora").textContent = d.excepcion ? `Día de ${d.excepcion}: solo cuentan las clases y no habrá avisos.` : "Los avisos llegan aunque la página esté cerrada.";
  pintarChecks(d.items);
  const ahora = new Date().toTimeString().slice(0, 5);
  const sig = d.items.filter(i => !i.hecho && i.ini && i.ini >= ahora)[0];
  $("#h-siguiente").innerHTML = sig ? `<div style="font-family:var(--fuente-titulo);font-size:1.3rem;color:var(--titulo)">${B.html(sig.titulo)}</div><div class="mini suave">${sig.ini}${sig.fin ? " a " + sig.fin : ""}</div>` : `<div class="acento" style="font-size:1.2rem">Todo al día por ahora.</div>`;
  const pr = await B.api("/api/progreso?dias=7");
  B.grafico("g-semana-pts", {grid: {left: 30, right: 10, top: 10, bottom: 24}, tooltip: B.tooltip(),
    xAxis: {type: "category", data: pr.dias.map(x => B.DIAS_TXT[(new Date(x.fecha + "T12:00").getDay() + 6) % 7].slice(0, 3)), ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{type: "bar", data: pr.dias.map(x => x.puntos), barWidth: "50%", itemStyle: {borderRadius: [10, 10, 4, 4], color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{offset: 0, color: B.css("--pri2")}, {offset: 1, color: B.css("--acento")}])}}]});
  const co = await B.api("/api/coach");
  if (co.ok) $("#h-coach").innerHTML = `En su próxima decisión, a las ${co.decision.hora}, tu agente elegiría: <b>${co.decision.accion}</b>${co.decision.tono ? " con tono " + co.decision.tono : ""}.`;
}
function pintarChecks(items) {
  $("#checks").innerHTML = items.map(i => `
    <div class="check ${i.hecho ? "hecho" : ""} ${i.franja ? "agente" : ""}" data-id="${i.id}">
      <span class="barra" style="background:${CAT[i.categoria] || CAT[i.tipo] || "#ccc"}"></span>
      <span class="caja">${B.ico("check", 16)}</span>
      <div><div class="t">${B.html(i.titulo)}</div><div class="meta">${i.ini ? i.ini + (i.fin ? " a " + i.fin : "") : "Durante el día"}${i.franja ? " · elegido por tu agente" : ""}</div></div>
      <div class="fila" style="gap:6px"><span class="menu-check">
        ${i.id.startsWith("p_") || i.id.startsWith("f_") ? `<button class="icono-btn" title="Quitar" data-quitar="${i.id}">${B.ico("x", 16)}</button>` : ""}
        ${i.id.startsWith("u_") ? `<button class="icono-btn" title="Eliminar casilla" data-borrar="${i.id.slice(2)}">${B.ico("basura", 16)}</button>` : ""}</span>
        <span class="pts">+${i.puntos}</span></div>
    </div>`).join("");
  $$(".check .caja").forEach(c => c.onclick = async () => {
    const el = c.closest(".check"), it = items.find(x => x.id === el.dataset.id), hecho = !el.classList.contains("hecho");
    el.classList.toggle("hecho", hecho);
    gsap.fromTo(c, {scale: .6}, {scale: 1, duration: .5, ease: "back.out(3)"});
    if (hecho) { S.mPer?.feliz(); B.sonar("logro.mp3"); }
    const r = await B.api("/api/check", {method: "POST", body: {id: it.id, hecho, s: it.s, a: it.a, tipo: it.tipo}});
    anillo(r.dia.puntos, r.dia.puntos_posibles);
    if (r.aprendio) B.aviso("Planificador actualizado", `Bloque ${hecho ? "cumplido" : "desmarcado"}: recompensa ${r.aprendio.r.toFixed(2)}. Así aprende tus mejores horarios.`, [], 3500);
  });
  $$("[data-quitar]").forEach(b => b.onclick = () => quitarModal(b.dataset.quitar.slice(2), items.find(x => x.id === b.dataset.quitar).titulo, S.hoy.fecha));
  $$("[data-borrar]").forEach(b => b.onclick = async () => { await B.api("/api/habitos/" + b.dataset.borrar, {method: "DELETE"}); cargarHoy(); });
}
const modal = (html) => { $("#modal-c").innerHTML = html; $("#modal").classList.add("on"); B.entra("#modal-c", {scale: .92, opacity: 0, duration: .45, ease: "back.out(1.6)"}); };
const cerrarModal = () => $("#modal").classList.remove("on");
$("#modal").onclick = e => { if (e.target.id === "modal") cerrarModal(); };
function quitarModal(bloque, titulo, fecha) {
  modal(`<div class="etiqueta">Quitar actividad</div><h2>${B.html(titulo)}</h2><p class="suave">Tu agente reorganiza la semana alrededor del cambio.</p>
    <div class="fila" style="margin-top:16px"><button class="btn" id="q-hoy">Solo ${fecha === S.hoy?.fecha ? "hoy" : "ese día"}</button><button class="btn sec" id="q-siempre">Para siempre</button><button class="btn fant" id="q-no">Cancelar</button></div>`);
  $("#q-no").onclick = cerrarModal;
  const base = bloque.replace(/_\d+(_\d+)?(_comp)?$/, "");
  $("#q-hoy").onclick = async () => { await B.api("/api/quitar", {method: "POST", body: {bloque, alcance: "hoy", fecha}}); cerrarModal(); B.aviso("Listo", "Quitado solo por ese día."); ir(S.vista); };
  $("#q-siempre").onclick = async () => { await B.api("/api/quitar", {method: "POST", body: {bloque: bloque.startsWith("p_") ? base : base, alcance: "siempre"}}); cerrarModal(); B.aviso("Listo", "Quitado de tu rutina. Puedes restaurarlo en Mi semana."); ir(S.vista); };
}
$("#mas-agua").innerHTML = B.ico("agua", 16) + "Un vaso";
const agua = async d => { const r = await B.api("/api/agua", {method: "POST", body: {delta: d}}); if (d > 0) { S.mPer?.decir(r.dia.agua >= r.dia.agua_meta ? "Meta de agua cumplida." : "Glu glu, bien hecho."); } cargarHoy(); };
$("#mas-agua").onclick = () => agua(1); $("#menos-agua").onclick = () => agua(-1);
$("#vasos").onclick = e => { const v = e.target.closest(".vaso"); if (v) agua(+v.dataset.i < S.hoy.agua ? -1 : 1); };
$$("[data-exc]").forEach(c => c.onclick = async () => { await B.api("/api/excepcion", {method: "POST", body: {tipo: c.classList.contains("on") ? null : c.dataset.exc}}); cargarHoy(); });
$("#nuevo-habito").onclick = () => {
  modal(`<div class="etiqueta">Nueva casilla</div><h2>Agregar a mi lista</h2><label>Qué</label><input id="nh-t" placeholder="Por ejemplo, leer 10 páginas">
    <div class="dos"><div><label>Puntos</label><input id="nh-p" type="number" value="5" min="1" max="50"></div><div><label>Categoría</label><select id="nh-c"><option value="personal">Personal</option><option value="salud">Salud</option><option value="estudio">Estudio</option><option value="hogar">Hogar</option></select></div></div>
    <label>Días</label><div class="fila" id="nh-d">${B.DIAS_TXT.map((d, i) => `<span class="chip on" data-d="${i}">${d.slice(0, 3)}</span>`).join("")}</div>
    <div class="fila" style="margin-top:16px"><button class="btn" id="nh-ok">Agregar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $("#nh-d").onclick = e => e.target.closest(".chip")?.classList.toggle("on");
  $("#nh-ok").onclick = async () => { const dias = $$("#nh-d .chip.on").map(c => +c.dataset.d);
    await B.api("/api/habitos", {method: "POST", body: {titulo: $("#nh-t").value || "Casilla", puntos: +$("#nh-p").value, categoria: $("#nh-c").value, dias: dias.length === 7 ? [] : dias}}); cerrarModal(); cargarHoy(); };
};

/* ---------- SEMANA ---------- */
const H0 = 5, H1 = 23, PX = 34;
async function cargarSemana() {
  const q = S.lunes ? "?lunes=" + S.lunes : "";
  const r = await B.api("/api/semana" + q);
  const p = r.plan; S.plan = p; S.lunes = p.lunes;
  $("#t-pasantia").classList.toggle("on", r.pasantia);
  const hoy = new Date().toISOString().slice(0, 10);
  let html = `<div></div>` + p.fechas.map((f, i) => `<div class="dia-cab ${f === hoy ? "hoy" : ""}">${B.DIAS_TXT[i]}<div class="mini suave">${f.slice(8)}/${f.slice(5, 7)}</div></div>`).join("");
  html += `<div style="position:relative;height:${(H1 - H0) * PX}px">${Array.from({length: H1 - H0}, (_, i) => `<div class="hora" style="position:absolute;top:${i * PX}px;right:0">${H0 + i}:00</div>`).join("")}</div>`;
  for (let d = 0; d < 7; d++) {
    const bl = [...p.fijos.filter(b => b.dia === d).map(b => ({...b, agente: false})),
      ...p.bloques.filter(b => b.dia === d).map(b => ({...b, categoria: b.tipo, agente: true}))];
    html += `<div class="dia-col" style="height:${(H1 - H0) * PX}px;background:repeating-linear-gradient(180deg,transparent 0 ${PX - 1}px,var(--borde) ${PX - 1}px ${PX}px)">` +
      bl.map((b, k) => { const t = (B.min(b.ini) - H0 * 60) / 60 * PX, h = Math.max(14, (B.min(b.fin) - B.min(b.ini)) / 60 * PX - 2);
        return `<div class="bloque ${b.agente ? "agente" : ""} ${h < 24 ? "corto" : ""} ${b.tipo === "paralelo" ? "paralelo" : ""}" data-d="${d}" data-k="${k}" style="top:${t}px;height:${h}px;background:${CAT[b.categoria] || CAT[b.tipo] || "#999"}">
          <b>${B.html(b.titulo)}</b>${h > 30 ? `<span>${b.ini} a ${b.fin}</span>` : ""}</div>`; }).join("") + `</div>`;
    S["bl" + d] = bl;
  }
  if (new Date().toISOString().slice(0, 10) >= p.fechas[0] && hoy <= p.fechas[6]) {
    const n = new Date(), t = ((n.getHours() * 60 + n.getMinutes()) - H0 * 60) / 60 * PX, col = (n.getDay() + 6) % 7;
    html = html.replace(/(<div class="dia-col"[^>]*>)/g, (m, a, off) => m);
    setTimeout(() => { const c = $$("#semana .dia-col")[col]; if (c && t > 0) c.insertAdjacentHTML("beforeend", `<div style="position:absolute;left:0;right:0;top:${t}px;height:2px;background:var(--pri);box-shadow:0 0 10px var(--pri);z-index:6"></div>`); }, 10);
  }
  $("#semana").innerHTML = html;
  B.entra(".bloque", {opacity: 0, y: -6, stagger: {amount: .4}, duration: .3, ease: "power2.out"});
  $$(".bloque").forEach(el => el.onclick = () => detalleBloque(S["bl" + el.dataset.d][+el.dataset.k], +el.dataset.d));
  const usadas = [...new Set([...p.fijos.map(b => b.categoria), ...p.bloques.map(b => b.tipo)])].filter(c => NOMCAT[c]);
  $("#leyenda").innerHTML = usadas.map(c => `<span><i style="background:${CAT[c]}"></i>${NOMCAT[c]}</span>`).join("") + `<span><i style="outline:2px dashed var(--suave)"></i>Colocado por el agente</span>`;
  const horas = {}; const carga = Array(7).fill(0);
  [...p.fijos.filter(b => b.tipo !== "paralelo"), ...p.bloques.map(b => ({...b, categoria: b.tipo}))].forEach(b => {
    const hh = (B.min(b.fin) - B.min(b.ini)) / 60; horas[b.categoria] = (horas[b.categoria] || 0) + hh; carga[b.dia] += hh; });
  B.grafico("g-cat", {tooltip: {trigger: "item"}, series: [{type: "pie", radius: ["45%", "75%"], itemStyle: {borderRadius: 10, borderColor: B.css("--fondo"), borderWidth: 3},
    minShowLabelAngle: 12, label: {color: B.css("--suave"), fontSize: 11}, data: Object.entries(horas).filter(([k]) => NOMCAT[k]).map(([k, v]) => ({name: NOMCAT[k], value: +v.toFixed(1), itemStyle: {color: CAT[k]}}))}]});
  B.grafico("g-carga", {grid: {left: 30, right: 10, top: 10, bottom: 24}, tooltip: B.tooltip(), xAxis: {type: "category", data: B.DIAS_TXT.map(d => d.slice(0, 3)), ...B.ejes()}, yAxis: {type: "value", name: "horas", ...B.ejes()},
    series: [{type: "bar", data: carga.map(v => +v.toFixed(1)), itemStyle: {borderRadius: [10, 10, 4, 4], color: B.css("--pri2")}}]});
  const sl = p.sin_lugar.length ? `<div class="alerta" style="margin-bottom:10px">Sin lugar esta semana: ${p.sin_lugar.join(", ")}</div>` : "";
  $("#cambios").innerHTML = sl + `<div class="mini suave" style="margin-bottom:6px">Estudio planificado ${p.estudio_min} de ${p.meta_estudio} minutos</div>` +
    r.eventos.filter(e => e.fecha >= p.fechas[0] && e.fecha <= p.fechas[6]).map(e => `<div class="fila entre mov" style="grid-template-columns:1fr auto"><span>${B.html(e.titulo)} · ${e.fecha.slice(5)} ${e.ini}</span><button class="icono-btn" data-ev="${e.id}">${B.ico("basura", 15)}</button></div>`).join("") +
    r.examenes.map(e => `<div class="fila entre mov" style="grid-template-columns:1fr auto"><span>Examen ${B.html(e.titulo)} · ${e.fecha.slice(5)}</span><button class="icono-btn" data-exm="${e.id}">${B.ico("basura", 15)}</button></div>`).join("") +
    r.quitados.map(q => `<div class="fila entre mov" style="grid-template-columns:1fr auto"><span>Quitado ${q.fecha ? "el " + q.fecha.slice(5) : "para siempre"}: ${B.html(q.bloque)}</span><button class="btn fant peq" data-rest="${q.id}">Restaurar</button></div>`).join("") || "<span class='suave'>Sin cambios.</span>";
  $$("[data-ev]").forEach(b => b.onclick = async () => { await B.api("/api/evento/" + b.dataset.ev, {method: "DELETE"}); cargarSemana(); });
  $$("[data-exm]").forEach(b => b.onclick = async () => { await B.api("/api/examen/" + b.dataset.exm, {method: "DELETE"}); cargarSemana(); });
  $$("[data-rest]").forEach(b => b.onclick = async () => { await B.api("/api/quitar/" + b.dataset.rest, {method: "DELETE"}); cargarSemana(); });
}
function detalleBloque(b, d) {
  const fecha = S.plan.fechas[d];
  const alt = (b.alternativas || []).map(a => `<tr><td>${a.dia}</td><td>${a.franja}</td><td>${a.q}</td></tr>`).join("");
  modal(`<div class="etiqueta">${B.DIAS_TXT[d]} ${b.ini} a ${b.fin}</div><h2>${B.html(b.titulo)}</h2>
    ${b.agente ? `<p class="suave">Lo colocó tu agente planificador. Estas eran sus mejores opciones según la tabla Q aprendida:</p>
      <table class="tabla"><tr><th>Día</th><th>Franja</th><th>Valor Q</th></tr>${alt}</table>` : `<p class="suave">Bloque fijo de tu rutina${b.negociable === false ? ", no negociable" : ""}.</p>`}
    <div class="fila" style="margin-top:16px">${b.negociable !== false && b.tipo !== "evento" ? `<button class="btn" id="d-quitar">Quitar</button>` : ""}<button class="btn fant" onclick="cerrarModal()">Cerrar</button></div>`);
  const q = $("#d-quitar"); if (q) q.onclick = () => quitarModal(b.id, b.titulo, fecha);
}
$("#t-pasantia").onclick = async () => { const on = !$("#t-pasantia").classList.contains("on"); await B.api("/api/ajustes", {method: "POST", body: {pasantia: on}}); B.aviso("Semana reorganizada", on ? "Con pasantía." : "Sin pasantía: el viernes pasa a trabajo de jornada completa."); cargarSemana(); };
$("#b-reorg").onclick = async () => { await B.api("/api/semana/reorganizar", {method: "POST"}); S.lunes = null; cargarSemana(); B.aviso("Listo", "Tu agente volvió a organizar la semana con lo que aprendió."); };
const mover = k => { const d = new Date(S.lunes + "T12:00"); d.setDate(d.getDate() + 7 * k); S.lunes = d.toISOString().slice(0, 10); cargarSemana(); };
$("#sem-ant").onclick = () => mover(-1); $("#sem-sig").onclick = () => mover(1);
$("#b-evento").onclick = () => {
  modal(`<div class="etiqueta">Nuevo evento</div><h2>Agregar a la semana</h2><label>Título</label><input id="ev-t" placeholder="Cumpleaños, reunión, viaje">
    <div class="dos"><div><label>Fecha</label><input type="date" id="ev-f" value="${new Date().toISOString().slice(0, 10)}"></div><div><label>Categoría</label><select id="ev-c"><option value="evento">Evento</option><option value="universidad">Universidad</option><option value="trabajo">Trabajo</option><option value="iglesia">Iglesia</option></select></div></div>
    <div class="dos"><div><label>Desde</label><input type="time" id="ev-i" value="16:00"></div><div><label>Hasta</label><input type="time" id="ev-h" value="18:00"></div></div>
    <div class="error" id="ev-e"></div><div class="fila" style="margin-top:12px"><button class="btn" id="ev-ok">Agregar y reorganizar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $("#ev-ok").onclick = async () => { const r = await B.api("/api/evento", {method: "POST", body: {titulo: $("#ev-t").value || "Evento", fecha: $("#ev-f").value, ini: $("#ev-i").value, fin: $("#ev-h").value, categoria: $("#ev-c").value}});
    if (!r.ok) { $("#ev-e").textContent = r.error; return; } cerrarModal(); S.lunes = r.plan.lunes; cargarSemana(); B.aviso("Semana reorganizada", "Tu agente movió lo necesario alrededor del evento."); };
};
$("#b-examen").onclick = () => {
  modal(`<div class="etiqueta">Examen</div><h2>Registrar examen</h2><p class="mini suave">El agente agrega tres repasos en los días previos.</p><label>Materia</label><input id="ex-t"><label>Fecha</label><input type="date" id="ex-f">
    <div class="fila" style="margin-top:12px"><button class="btn" id="ex-ok">Guardar</button><button class="btn fant" onclick="cerrarModal()">Cancelar</button></div>`);
  $("#ex-ok").onclick = async () => { await B.api("/api/examen", {method: "POST", body: {titulo: $("#ex-t").value, fecha: $("#ex-f").value}}); cerrarModal(); cargarSemana(); };
};

/* ---------- ESTUDIO ---------- */
async function cargarEstudio() {
  const r = await B.api("/api/malla?simuladas=" + [...S.sim].join(",") + "&suponer=" + (S.suponer === false ? 0 : 1));
  if (!r.ok) return;
  S.malla = r;
  $("#e-mencion").textContent = r.malla.nombre + (r.malla.verificada ? "" : " · plantilla para completar");
  const est = r.estado, cur = est.materias.filter(m => m.estado === "en_curso").length, disp = est.materias.filter(m => m.estado === "disponible").length;
  $("#e-kpis").innerHTML = [["Avance de la malla", est.porcentaje + " %", `${est.aprobadas} de ${est.total} materias`], ["Cursando", cur, "este semestre"],
    ["Disponibles", disp, S.suponer === false ? "con lo aprobado hoy" : "si apruebas lo que cursas"], ["Semestres para terminar", r.ruta.length, "con 6 materias por semestre"]]
    .map(([a, b, c]) => `<div class="tarjeta alzar"><div class="etiqueta">${a}</div><div class="numero">${b}</div><div class="mini suave">${c}</div></div>`).join("");
  const rec = new Set(r.recomendadas.map(x => x.sigla));
  const sems = {};
  est.materias.forEach(m => { const k = m.semestre === "E" ? "E" : m.semestre; (sems[k] = sems[k] || []).push(m); });
  const caja = m => `<div class="materia ${m.estado} ${rec.has(m.sigla) ? "recomendada" : ""}" data-s="${m.sigla}" title="${B.html(m.faltan.length ? "Falta: " + m.faltan.join(", ") : "")}"><b>${m.sigla}</b>${B.html(m.nombre)}</div>`;
  $("#electivas").innerHTML = (sems.E || []).length ? `<div class="etiqueta" style="margin:6px 0 8px">Electivas disponibles para la mención</div><div class="electivas">${sems.E.map(caja).join("")}</div>` : "";
  delete sems.E;
  $("#malla").innerHTML = Object.keys(sems).sort((a, b) => a - b).map(k => `<div class="sem"><h4>${k === "E" ? "Electivas" : "Semestre " + k}</h4>
    ${sems[k].map(m => `<div class="materia ${m.estado} ${rec.has(m.sigla) ? "recomendada" : ""}" data-s="${m.sigla}" title="${B.html(m.faltan.length ? "Falta: " + m.faltan.join(", ") : "")}"><b>${m.sigla}</b>${B.html(m.nombre)}</div>`).join("")}</div>`).join("");
  const mapa = Object.fromEntries(est.materias.map(m => [m.sigla, m]));
  $$(".materia").forEach(el => {
    const m = mapa[el.dataset.s];
    el.onmouseenter = () => { const rel = new Set([m.sigla, ...m.desbloquea, ...m.prerrequisitos.flatMap(p => String(p).split("|"))]);
      $$(".materia").forEach(x => { x.classList.toggle("resalta", rel.has(x.dataset.s) && x !== el); x.classList.toggle("atenua", !rel.has(x.dataset.s)); }); el.classList.add("resalta"); };
    el.onmouseleave = () => $$(".materia").forEach(x => x.classList.remove("resalta", "atenua"));
    el.onclick = () => { if (["disponible", "bloqueada", "simulada"].includes(m.estado)) { S.sim.has(m.sigla) ? S.sim.delete(m.sigla) : S.sim.add(m.sigla); cargarEstudio();
      S.mAca?.decir(S.sim.has(m.sigla) ? `Si apruebas ${m.sigla} se abren ${m.desbloquea.length} materias.` : "Simulación quitada."); } };
  });
  B.entra(".materia", {y: 12, opacity: 0, stagger: {amount: .4}, duration: .35});
  $("#recomendadas").innerHTML = r.recomendadas.map((m, i) => `<div class="mov" style="grid-template-columns:34px 1fr auto"><span class="numero" style="font-size:1.3rem">${i + 1}</span>
    <div><b>${m.sigla}</b> ${B.html(m.nombre)}<div class="mini suave">${B.html(m.razones.join(", "))}</div></div><span class="pts">${m.puntaje}</span></div>`).join("");
  B.grafico("g-ruta", {grid: {left: 40, right: 10, top: 20, bottom: 30}, tooltip: {trigger: "item", formatter: p => p.data.lista},
    xAxis: {type: "category", data: r.ruta.map((_, i) => "Semestre " + (i + 1)), ...B.ejes()}, yAxis: {type: "value", name: "materias", ...B.ejes()},
    series: [{type: "bar", data: r.ruta.map(s => ({value: s.length, lista: s.map(x => x.sigla || x).join("<br>")})), barWidth: "45%", itemStyle: {borderRadius: [12, 12, 4, 4], color: B.css("--pri2")},
      label: {show: true, position: "top", color: B.css("--suave")}}]});
  $("#ruta-txt").textContent = `Si apruebas lo que cursas, podrías terminar en ${r.ruta.length} semestres tomando como máximo 6 materias.`;
  cargarOfertas(); cargarAlarmas();
}
$("#limpiar-sim").onclick = () => { S.sim.clear(); cargarEstudio(); };
$("#suponer").onclick = () => { S.suponer = S.suponer === false; $("#suponer").classList.toggle("on", S.suponer); cargarEstudio(); };
$("#up-record").onchange = async e => { const fd = new FormData(); fd.append("archivo", e.target.files[0]); const r = await B.api("/api/record", {method: "POST", body: fd});
  B.aviso(r.ok ? "Record leído" : "No se pudo leer", r.ok ? `${r.record.aprobadas.length} materias aprobadas, promedio ${r.record.promedio}.` : r.error); cargarEstudio(); };
async function cargarOfertas() {
  const r = await B.api("/api/ofertas");
  const sel = $("#oferta"), prev = sel.value;
  sel.innerHTML = r.ofertas.map(o => `<option value="${o.id}">${o.id.replace("oferta_", "Horarios ")}${o.origen === "subida" ? " · subido" : ""}</option>`).join("");
  sel.value = prev || (r.ofertas.find(o => o.id.includes("2-2026")) || r.ofertas[r.ofertas.length - 1] || {}).id;
  verOferta();
}
$("#oferta").onchange = () => verOferta();
async function verOferta() {
  const id = $("#oferta").value; if (!id) return;
  const r = await B.api("/api/oferta/" + id);
  const ac = S.malla.academico, prio = new Set(ac.prioridades || []), pref = new Set(S.malla.recomendadas.map(x => x.sigla));
  S.oferta = r.oferta;
  $("#lista-materias").innerHTML = r.oferta.materias.map(m => `<div class="mov" style="grid-template-columns:28px 1fr auto"><input type="checkbox" data-m="${m.sigla}" ${pref.has(m.sigla) || prio.has(m.sigla) ? "checked" : ""} style="width:18px;height:18px">
    <div><b>${m.sigla}</b> ${B.html(m.nombre)}<div class="mini suave">${m.paralelos.length} paralelo${m.paralelos.length > 1 ? "s" : ""}</div></div>
    <span class="chip ${prio.has(m.sigla) ? "on" : ""}" data-prio="${m.sigla}">Prioridad</span></div>`).join("");
  $$("[data-prio]").forEach(c => c.onclick = () => c.classList.toggle("on"));
  $("#docentes").innerHTML = r.varios.map(m => `<div style="margin-bottom:10px"><div class="mini"><b>${m.sigla}</b> ${B.html(m.nombre)}</div><div class="fila" style="gap:6px;margin-top:4px">
    <span class="chip on" data-doc="${m.sigla}" data-p="">Sin preferencia</span>${m.opciones.map(o => `<span class="chip" data-doc="${m.sigla}" data-p="${o.paralelo}">${o.paralelo} ${B.html(o.docente)}${o.favorito ? " ★" : ""}</span>`).join("")}</div></div>`).join("") || "<span class='mini suave'>Todas tienen un solo paralelo.</span>";
  $$("[data-doc]").forEach(c => c.onclick = () => { $$(`[data-doc="${c.dataset.doc}"]`).forEach(x => x.classList.toggle("on", x === c)); });
  r.varios.forEach(m => { const fav = m.opciones.find(o => o.favorito); if (fav) $(`[data-doc="${m.sigla}"][data-p="${fav.paralelo}"]`)?.click(); });
}
$("#up-oferta").onchange = async e => {
  const fd = new FormData(); fd.append("archivo", e.target.files[0]); e.target.value = "";
  modal(`<h3>Leyendo tu PDF...</h3><p class="mini suave">Un momento, Bloom está separando las capas del documento.</p>`);
  const r = await B.api("/api/oferta", {method: "POST", body: fd});
  if (!r.ok) { modal(`<h3>No se pudo leer</h3><p>${B.html(r.error)}</p><button class="btn" onclick="document.getElementById('modal').classList.remove('on')">Entendido</button>`); return; }
  modal(`<div class="fila entre"><div><div class="etiqueta">Lectura en vivo</div><h3 style="margin:.2rem 0">Así entendió Bloom tu PDF</h3></div><button class="btn sec peq" id="lec-saltar">Ver resultado</button></div><div id="lec-cont" style="margin-top:10px"></div><div id="lec-fin"></div>`);
  $("#modal-c").style.maxWidth = "1100px"; $("#modal-c").style.width = "94vw";
  const st = DEMO.lecturaPreparar($("#lec-cont"), r.traza); let i = 0, vivo = true;
  const fin = () => { vivo = false; DEMO.lecturaPintar($("#lec-cont"), st, st.n - 1);
    const v = r.validacion || [];
    $("#lec-fin").innerHTML = `<div class="r3" style="margin-top:12px"><div class="tarjeta alzar"><div class="etiqueta">Materias</div><div class="numero">${r.materias}</div></div>
      <div class="tarjeta alzar"><div class="etiqueta">Para revisar</div><div class="numero">${v.filter(x => x.nivel !== "bajo").length}</div></div>
      <div class="tarjeta alzar"><div class="etiqueta">Páginas leídas</div><div class="numero">${r.traza.paginas.length}</div></div></div>
      ${v.length ? `<div class="alerta" style="margin-top:10px">${v.map(x => B.html(x.texto)).join("<br>")}</div>` : `<p class="suave">Todo coincide con lo esperado: cada paralelo tiene horario.</p>`}
      <button class="btn" id="lec-ok" style="margin-top:10px">Usar esta oferta</button>`;
    $("#lec-ok").onclick = async () => { cerrarModal(); $("#modal-c").style.maxWidth = ""; $("#modal-c").style.width = ""; await cargarOfertas(); $("#oferta").value = r.id; verOferta(); }; };
  $("#lec-saltar").onclick = fin;
  const paso = () => { if (!vivo || !$("#lec-cont")) return; DEMO.lecturaPintar($("#lec-cont"), st, i); i++; if (i < st.n) setTimeout(paso, 650); else fin(); };
  paso();
};
const HDIAS = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"];
async function evidencia(sigla, paralelo) {
  modal(`<h3>${sigla} paralelo ${paralelo}</h3><p class="mini suave">Buscando la fila en el PDF original...</p>`);
  const r = await B.api(`/api/oferta/${$("#oferta").value}/evidencia?sigla=${encodeURIComponent(sigla)}&paralelo=${encodeURIComponent(paralelo || "")}`);
  const m = (S.oferta?.materias || []).find(x => x.sigla === sigla), p = m?.paralelos.find(x => x.paralelo === paralelo);
  modal(`<div class="etiqueta">Evidencia del PDF</div><h3 style="margin:.2rem 0">${sigla} ${B.html(m?.nombre || "")} · paralelo <span class="gh-par" style="font-size:1rem">${paralelo}</span></h3>
    ${r.ok ? `<img src="${r.png}" style="width:100%;border-radius:12px;border:1px solid var(--borde);margin-top:8px"><p class="mini suave">${B.html(r.archivo)}, página ${r.pagina}. Lo que ves es el PDF tal cual, sin procesar.</p>` : `<p class="alerta">${B.html(r.error)}</p>`}
    ${p ? `<table class="tabla" style="margin-top:8px"><tr><th>Lo que leyó Bloom</th><th>Días</th><th>Hora</th><th>Aula</th></tr>${p.horarios.map(h => `<tr><td>${B.html(p.docente || "sin docente")}</td><td>${h.dias.join(" y ")}</td><td>${h.ini} a ${h.fin}</td><td>${B.html(h.aula || "")}</td></tr>`).join("")}</table>` : ""}
    <button class="btn" style="margin-top:12px" onclick="document.getElementById('modal').classList.remove('on')">Cerrar</button>`);
  $("#modal-c").style.maxWidth = "980px"; $("#modal-c").style.width = "92vw";
}
$("#combinar").onclick = async () => {
  const elegidas = $$("[data-m]:checked").map(x => x.dataset.m), prioritarias = $$("[data-prio].on").map(x => x.dataset.prio);
  const preferidos = Object.fromEntries($$("[data-doc].on").filter(x => x.dataset.p).map(x => [x.dataset.doc, x.dataset.p]));
  $("#comb-info").textContent = "Revisando todas las combinaciones posibles...";
  const r = await B.api("/api/combinar", {method: "POST", body: {oferta: $("#oferta").value, elegidas, prioritarias, preferidos, top: 8}});
  if (!r.ok) { $("#comb-info").textContent = r.error; $("#comb-tabs").innerHTML = ""; $("#comb-detalle").innerHTML = ""; return; }
  S.comb = r;
  $("#comb-info").innerHTML = `${r.revisadas} combinaciones revisadas, ${r.total_validas} sin choques entre clases.` + (r.auto_elegidas ? ` No marcaste materias: usé ${r.auto_elegidas.join(", ")}.` : "") + (r.no_ofertadas.length ? ` No ofertadas: ${r.no_ofertadas.join(", ")}.` : "");
  $("#comb-validacion").innerHTML = (r.validacion || []).filter(v => v.nivel !== "bajo").map(v => `<div class="aviso-pdf"><span>${B.html(v.texto)}</span>${r.tiene_pdf ? `<button class="btn sec peq" data-ev="${v.sigla}" data-evp="${v.paralelo || ""}">Ver en el PDF</button>` : ""}</div>`).join("");
  $$("[data-ev]").forEach(b => b.onclick = () => evidencia(b.dataset.ev, b.dataset.evp));
  if (!r.opciones.length) { $("#comb-tabs").innerHTML = ""; $("#comb-detalle").innerHTML = `<p class="alerta">No hay ninguna combinación sin choques entre clases. Quita una materia o marca menos prioridades.</p>`; return; }
  $("#comb-tabs").innerHTML = r.opciones.map((o, i) => `<button class="opc ${i === 0 ? "on" : ""}" data-op="${i}"><b>${o.perspectivas[0] || "Opción " + (i + 1)}</b><span class="pts">${o.puntaje_100}</span>
    <span class="mini">${o.perspectivas.length ? o.perspectivas.slice(1).join(" · ") : `${o.resumen.dias_u} días · ${o.resumen.horas_choque} h de choque`}</span>
    <span class="mini suave">${Object.entries(o.eleccion).map(([s, v]) => s.slice(4) + v.paralelo).join(" ")}</span></button>`).join("");
  $$("[data-op]").forEach(b => b.onclick = () => { $$("[data-op]").forEach(x => x.classList.toggle("on", x === b)); verOpcion(+b.dataset.op); });
  verOpcion(0);
  const pb = Object.entries(r.plan_b || {}), rec = r.opciones[0];
  $("#planb").innerHTML = pb.length ? `<h3>Plan B si se llena un cupo de la recomendada</h3><table class="tabla"><tr><th>Si se llena</th><th>Mejor alternativa</th><th>Puntaje</th></tr>${pb.map(([s, o]) => `<tr><td><b>${s} ${rec.eleccion[s].paralelo}</b></td>
    <td>${o ? Object.entries(o.eleccion).filter(([k, v]) => v.paralelo !== rec.eleccion[k]?.paralelo).map(([k, v]) => `<b>${k} ${v.paralelo}</b> ${B.html(v.docente || "")}`).join(", ") || "sin cambios" : "no hay alternativa sin choques"}</td><td>${o ? o.puntaje_100 : ""}</td></tr>`).join("")}</table>` : "";
};
function verOpcion(i) {
  const o = S.comb.opciones[i], R = o.resumen;
  const filas = Object.entries(o.eleccion).map(([s, v]) => { const ses = o.sesiones.filter(x => x.sigla === s);
    const hs = []; ses.forEach(x => { const k = `${x.ini}-${x.fin}-${x.aula}`, e = hs.find(h => h.k === k); if (e) e.d.push(x.dia); else hs.push({k, d: [x.dia], ini: x.ini, fin: x.fin, aula: x.aula}); });
    return {s, v, hs}; });
  $("#comb-detalle").innerHTML = `<div class="comb-det">
    <div><div id="comb-grilla"></div><p class="mini suave">Rayado gris: pasantía y trabajo. Haz clic en una clase para verla en el PDF original.</p></div>
    <div><div class="etiqueta">Para la inscripción</div>
      <table class="tabla insc"><tr><th>Sigla</th><th>Par.</th><th>Materia y docente</th><th>Horario y aula</th></tr>${filas.map(({s, v, hs}) => `<tr><td><b>${s}</b></td><td><span class="par-grande">${v.paralelo}</span></td>
        <td>${B.html(v.materia || "")}<div class="mini suave">${B.html(v.docente || "Por confirmar")}</div></td><td class="mini">${hs.map(h => `${h.d.map(d => d.slice(0, 2)).join(" y ")} ${h.ini} a ${h.fin}<br><span class="aula-chip">${B.html(h.aula || "aula por confirmar")}</span>`).join("<br>")}</td></tr>`).join("")}</table>
      <div class="fila" style="margin-top:8px"><button class="btn sec peq" id="copiar-insc">Copiar siglas y paralelos</button><button class="btn peq" id="usar-horario">Usar como mi horario del semestre</button></div>
      <div class="r3" style="margin-top:12px;gap:8px">${[["Días en la U", R.dias_u], ["Horas de clase", R.horas_clase], ["Horas que chocan", R.horas_choque], ["Horas muertas", R.horas_muertas], ["Viernes", R.viernes_libre ? "libre" : "con clase"], ["Entra", R.primera + " a " + R.ultima]]
        .map(([a, b]) => `<div class="dk"><div class="etiqueta">${a}</div><div class="dv">${b}</div></div>`).join("")}</div>
      <div class="etiqueta" style="margin-top:12px">Por qué tiene ${o.puntaje_100} de 100</div>
      <ul class="mini" style="margin:6px 0 0;padding-left:18px;line-height:1.7">${o.explicacion.map(e => `<li>${e.puntos > 0 ? "+" : ""}${e.puntos} por ${B.html(e.texto)}${e.cantidad !== 1 ? ` (${e.cantidad})` : ""}</li>`).join("")}</ul>
      ${o.choques.length ? `<div class="mini suave" style="margin-top:6px">Choques: ${o.choques.map(c => `${c.sigla} con ${B.html(c.con)} el ${c.dia.toLowerCase()} ${c.ini} a ${c.fin}`).join("; ")}.</div>` : ""}
      ${o.sin_entrar ? `<div class="alerta" style="margin-top:8px">No entra: ${o.sin_entrar.join(", ")}</div>` : ""}</div></div>`;
  const dias = HDIAS.filter(d => d !== "SABADO" || o.sesiones.some(x => x.dia === "SABADO"));
  const h0 = Math.min(7, ...o.sesiones.map(x => +x.ini.slice(0, 2))), h1 = Math.max(21, ...o.sesiones.map(x => Math.ceil(B.min(x.fin) / 60)));
  DEMO.grilla($("#comb-grilla"), o.sesiones, {fijos: (S.comb.fijos || []).filter(f => f.categoria !== "ingles"), h0, h1, alto: 22, dias, clic: (s, p) => evidencia(s, p)});
  $("#copiar-insc").onclick = () => { const txt = filas.map(({s, v}) => `${s} ${v.paralelo}`).join("\n"); navigator.clipboard?.writeText(txt).then(() => B.aviso("Copiado", txt.replaceAll("\n", ", "))).catch(() => B.aviso("Para copiar", txt)); };
  $("#usar-horario").onclick = () => usarHorario(o);
  B.entra("#comb-detalle .tabla tr", {x: 16, opacity: 0, stagger: .05, duration: .35});
}
async function usarHorario(o) {
  const hoy = new Date(), fin = new Date(hoy.getTime() + 120 * 864e5), iso = d => d.toISOString().slice(0, 10);
  modal(`<h3>Usar como mi horario</h3><p class="mini">Las clases reemplazan el bloque general "Clases en la U" durante las fechas que indiques. Así el planificador, los avisos y el calendario de exámenes usan tu horario real.</p>
    <div class="fila"><label class="mini">Desde <input type="date" id="uh-desde" value="${iso(hoy)}" style="width:auto"></label><label class="mini">Hasta <input type="date" id="uh-hasta" value="${iso(fin)}" style="width:auto"></label></div>
    <div class="fila" style="margin-top:12px"><button class="btn" id="uh-ok">Guardar</button><button class="btn fant" onclick="document.getElementById('modal').classList.remove('on')">Cancelar</button></div>`);
  $("#uh-ok").onclick = async () => { const r = await B.api("/api/mi_horario", {method: "POST", body: {sesiones: o.sesiones, desde: $("#uh-desde").value, hasta: $("#uh-hasta").value}});
    cerrarModal(); B.aviso(r.ok ? "Horario guardado" : "No se pudo", r.ok ? `${r.clases} clases agregadas a tu semana. Tu agente reorganiza lo flexible alrededor.` : r.error); };
}
async function cargarAlarmas() {
  const r = await B.api("/api/alarmas");
  $("#alarmas").innerHTML = r.alarmas.map(a => `<div class="mov" style="grid-template-columns:150px 1fr auto 30px"><span>${a.fechahora.replace("T", " ")}</span><span>${B.html(a.titulo)}</span><span class="mini suave">${a.sonada ? "sonó" : "pendiente"}</span>
    <button class="icono-btn" data-al="${a.id}">${B.ico("basura", 15)}</button></div>`).join("");
  $$("[data-al]").forEach(b => b.onclick = async () => { await B.api("/api/alarmas/" + b.dataset.al, {method: "DELETE"}); cargarAlarmas(); });
}
$("#s-guardar").onclick = async () => { if (!$("#s-fecha").value || !$("#s-hora").value) return B.aviso("Falta dato", "Indica fecha y hora del sorteo.");
  await B.api("/api/alarmas", {method: "POST", body: {fecha: $("#s-fecha").value, hora: $("#s-hora").value, titulo: $("#s-titulo").value}}); S.mAca?.decir("Alarma lista. No se nos pasa."); cargarAlarmas(); };

/* ---------- FINANZAS ---------- */
async function cargarFinanzas() {
  const r = await B.api("/api/finanzas?mes=" + ($("#f-mes").value || ""));
  if (!r.ok) return;
  S.fin = r; $("#f-mes").value = r.mes;
  if (!$("#f-fecha").value) $("#f-fecha").value = new Date().toISOString().slice(0, 10);
  $("#f-alertas").innerHTML = r.alertas.map(a => `<div class="alerta">${a}</div>`).join("");
  $("#f-kpis").innerHTML = [["Ingresos del mes", r.ingresos], ["Gastos del mes", r.gastos], ["Saldo", r.saldo], ["Gasto de esta semana", r.gasto_semana]]
    .map(([a, b]) => `<div class="tarjeta alzar"><div class="etiqueta">${a}</div><div class="numero">Bs ${Math.round(b)}</div></div>`).join("");
  pintaCats();
  $("#f-us").value = r.config.umbral_semanal; $("#f-um").value = r.config.umbral_mensual; $("#f-fuentes").value = r.config.fuentes.join(", ");
  const pie = (id, obj) => Object.keys(obj).length ? B.grafico(id, {tooltip: {trigger: "item", formatter: "{b}: Bs {c} ({d} %)"}, series: [{type: "pie", radius: ["42%", "74%"], roseType: "radius",
    itemStyle: {borderRadius: 10, borderColor: B.css("--fondo"), borderWidth: 2}, label: {color: B.css("--suave"), fontSize: 11}, data: Object.entries(obj).map(([k, v]) => ({name: k, value: +v.toFixed(1)}))}]})
    : (echarts.getInstanceByDom($("#" + id))?.dispose(), $("#" + id).innerHTML = `<div class="suave mini" style="display:grid;place-items:center;height:100%">Sin movimientos este mes</div>`);
  pie("g-fcat", r.por_categoria); pie("g-ffuente", r.por_fuente);
  const dias = Object.keys(r.por_dia).sort();
  B.grafico("g-fdia", {grid: {left: 40, right: 10, top: 20, bottom: 30}, tooltip: B.tooltip(), xAxis: {type: "category", data: dias.map(d => d.slice(8)), ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{type: "line", smooth: true, data: dias.map(d => r.por_dia[d]), areaStyle: {opacity: .25}, symbolSize: 8, lineStyle: {width: 3}},
      {type: "line", data: dias.map(() => +(r.config.umbral_semanal / 7).toFixed(1)), lineStyle: {type: "dashed", color: B.css("--mal")}, symbol: "none", name: "límite diario"}]});
  const meses = [...new Set(r.historial.map(h => h.mes))];
  const v = (m, t) => (r.historial.find(h => h.mes === m && h.tipo === t) || {}).total || 0;
  B.grafico("g-fhist", {grid: {left: 40, right: 10, top: 30, bottom: 30}, legend: {textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: meses, ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{name: "Ingresos", type: "bar", data: meses.map(m => v(m, "ingreso")), itemStyle: {borderRadius: [8, 8, 0, 0], color: "#8FB39A"}}, {name: "Gastos", type: "bar", data: meses.map(m => v(m, "gasto")), itemStyle: {borderRadius: [8, 8, 0, 0], color: B.css("--pri2")}}]});
  $("#f-movs").innerHTML = r.movimientos.map(m => `<div class="mov"><span class="mini suave">${m.fecha.slice(5)}</span><span>${B.html(m.categoria)}<div class="mini suave">${B.html(m.nota || "")}</div></span>
    <span class="monto ${m.tipo}">${m.tipo === "gasto" ? "-" : "+"} Bs ${m.monto}</span><button class="icono-btn" data-fm="${m.id}">${B.ico("basura", 15)}</button></div>`).join("") || "<span class='suave mini'>Sin movimientos este mes.</span>";
  $$("[data-fm]").forEach(b => b.onclick = async () => { await B.api("/api/finanzas/" + b.dataset.fm, {method: "DELETE"}); cargarFinanzas(); });
}
const pintaCats = () => { const l = S.tipoMov === "gasto" ? S.fin.config.categorias : S.fin.config.fuentes; $("#f-cat").innerHTML = l.map(c => `<option>${B.html(c)}</option>`).join(""); };
$$("[data-ft]").forEach(c => c.onclick = () => { S.tipoMov = c.dataset.ft; $$("[data-ft]").forEach(x => x.classList.toggle("on", x === c)); pintaCats(); });
$("#f-mes").onchange = cargarFinanzas;
$("#f-guardar").onclick = async () => { const r = await B.api("/api/finanzas", {method: "POST", body: {tipo: S.tipoMov, monto: $("#f-monto").value, fecha: $("#f-fecha").value, categoria: $("#f-cat").value, nota: $("#f-nota").value}});
  if (!r.ok) return B.aviso("Revisa", r.error); $("#f-monto").value = ""; $("#f-nota").value = ""; cargarFinanzas(); };
$("#f-cfg").onclick = async () => { await B.api("/api/finanzas/config", {method: "POST", body: {umbral_semanal: +$("#f-us").value, umbral_mensual: +$("#f-um").value, fuentes: $("#f-fuentes").value.split(",").map(s => s.trim()).filter(Boolean)}});
  B.aviso("Guardado", "Límites actualizados."); cargarFinanzas(); };

/* ---------- ANIMO ---------- */
const RAPIDAS = ["Hoy me fue muy bien", "Estoy cansada", "Me siento tranquila", "Estoy estresada con los parciales", "Cumplí mis metas"];
$("#a-rapidas").innerHTML = RAPIDAS.map(t => `<span class="chip">${t}</span>`).join("");
$("#a-rapidas").onclick = e => { const c = e.target.closest(".chip"); if (c) { $("#a-texto").value = c.textContent; enviarAnimo(); } };
async function cargarAnimo() {
  const r = await B.api("/api/checkin");
  $("#chat").innerHTML = `<div class="msj ella"><img src="/web/emojis/abrazo.png" alt=""><div>Hola, ${B.html(S.yo.nombre)}. Este es tu espacio. Cuéntame cómo te sientes y te respondo con lo que veo en tu día.</div></div>` +
    r.checkins.slice().reverse().map(c => `<div class="msj yo">${B.html(c.texto)}</div><div class="msj ella"><img src="/web/emojis/${c.emoji}.png" alt=""><div>${B.html(c.respuesta)}<div class="mini suave" style="margin-top:4px">Sentimiento ${(+c.sentimiento).toFixed(2)}</div></div></div>`).join("");
  $("#chat").scrollTop = 1e6;
  const ult = r.checkins[0]; if (ult) pintaSent(ult.sentimiento, ult.emoji);
  const cs = r.checkins.slice().reverse();
  B.grafico("g-animo", {grid: {left: 36, right: 16, top: 20, bottom: 30}, tooltip: B.tooltip(), xAxis: {type: "category", data: cs.map(c => c.fechahora.slice(5, 16).replace("T", " ")), ...B.ejes()},
    yAxis: {type: "value", min: -1, max: 1, ...B.ejes()}, visualMap: {show: false, min: -1, max: 1, inRange: {color: ["#C0506A", "#E9D5BC", "#7FA88B"]}},
    series: [{type: "line", smooth: true, data: cs.map(c => ({value: +(+c.sentimiento).toFixed(2), symbol: `image:///web/emojis/${c.emoji}.png`, symbolSize: 26})), lineStyle: {width: 3}, areaStyle: {opacity: .12}}]});
}
const pintaSent = (s, emo) => { $("#a-emoji").src = `/web/emojis/${emo}.png`; gsap.fromTo("#a-emoji", {scale: .4, rotate: -20}, {scale: 1, rotate: 0, duration: .8, ease: "elastic.out(1,.5)"});
  $("#a-termo").style.left = ((+s + 1) / 2 * 100) + "%"; };
async function enviarAnimo() {
  const t = $("#a-texto").value.trim(); if (!t) return;
  $("#chat").insertAdjacentHTML("beforeend", `<div class="msj yo">${B.html(t)}</div>`); $("#a-texto").value = "";
  const r = await B.api("/api/checkin", {method: "POST", body: {texto: t}});
  $("#chat").insertAdjacentHTML("beforeend", `<div class="msj ella"><img src="/web/emojis/${r.emoji}.png" alt=""><div>${B.html(r.respuesta)}</div></div>`);
  B.entra("#chat .msj:last-child", {y: 20, opacity: 0, duration: .5}); $("#chat").scrollTop = 1e6;
  pintaSent(r.sentimiento, r.emoji); setTimeout(cargarAnimo, 1500);
}
$("#a-enviar").onclick = enviarAnimo; $("#a-texto").onkeydown = e => { if (e.key === "Enter") enviarAnimo(); };

/* ---------- PROGRESO ---------- */
$$("[data-pd]").forEach(c => c.onclick = () => { S.dias = +c.dataset.pd; $$("[data-pd]").forEach(x => x.classList.toggle("on", x === c)); cargarProgreso(); });
async function cargarProgreso() {
  const r = await B.api("/api/progreso?dias=" + Math.max(S.dias, 7));
  const reg = r.dias.filter(d => d.registrado);
  const prom = k => reg.length ? (reg.reduce((a, d) => a + (d[k] || 0), 0) / reg.length) : 0;
  $("#p-kpis").innerHTML = [["Puntos acumulados", r.total_puntos], ["Promedio diario", prom("puntos").toFixed(0)], ["Estudio promedio", prom("estudio").toFixed(0) + " min"], ["Días registrados", reg.length]]
    .map(([a, b]) => `<div class="tarjeta alzar"><div class="etiqueta">${a}</div><div class="numero">${b}</div></div>`).join("");
  const f = r.dias.map(d => d.fecha.slice(5)), fut = r.pronostico.map((_, i) => { const x = new Date(r.dias[r.dias.length - 1].fecha + "T12:00"); x.setDate(x.getDate() + i + 1); return x.toISOString().slice(5, 10); });
  B.grafico("g-puntos", {grid: {left: 40, right: 16, top: 30, bottom: 50}, tooltip: B.tooltip(), legend: {textStyle: {color: B.css("--suave")}},
    dataZoom: [{type: "inside"}, {type: "slider", height: 16, bottom: 8, borderColor: "transparent", fillerColor: B.css("--brillo")}],
    xAxis: {type: "category", data: [...f, ...fut], ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{name: "Puntos", type: "bar", data: r.dias.map(d => ({value: d.puntos, itemStyle: {color: d.atipico ? B.css("--mal") : d.excepcion ? "#C9A96E" : B.css("--pri2"), borderRadius: [8, 8, 2, 2]}})), barMaxWidth: 22},
      {name: "Pronóstico", type: "line", data: [...r.dias.map(() => null), ...r.pronostico], lineStyle: {type: "dashed", width: 3, color: B.css("--oro")}, symbolSize: 9, smooth: true},
      {name: "Tendencia", type: "line", data: r.dias.map((d, i, a) => { const v = a.slice(Math.max(0, i - 6), i + 1).filter(x => x.registrado); return v.length ? +(v.reduce((s, x) => s + x.puntos, 0) / v.length).toFixed(1) : null; }),
        smooth: true, symbol: "none", lineStyle: {width: 2, color: "#9B86C9"}}]});
  const año = new Date().getFullYear();
  B.grafico("g-cal", {tooltip: {formatter: p => `${p.data[0]}: ${p.data[1]} puntos`}, visualMap: {show: false, min: 0, max: Math.max(50, ...r.dias.map(d => d.puntos)), inRange: {color: [B.css("--fondo2"), B.css("--acento"), B.css("--pri2"), B.css("--pri")]}},
    calendar: {range: [r.dias[0].fecha, r.dias[r.dias.length - 1].fecha], cellSize: ["auto", 18], top: 30, left: 30, right: 10, itemStyle: {borderColor: B.css("--fondo"), borderWidth: 3, color: "transparent"},
      splitLine: {show: false}, dayLabel: {color: B.css("--suave"), firstDay: 1, nameMap: ["D", "L", "M", "M", "J", "V", "S"]}, monthLabel: {color: B.css("--suave"), nameMap: "ES"}, yearLabel: {show: false}},
    series: [{type: "heatmap", coordinateSystem: "calendar", data: r.dias.map(d => [d.fecha, d.puntos])}]});
  const meta = S.hoy || {agua_meta: 8, estudio_meta: 90};
  const val = [Math.min(100, prom("agua") / meta.agua_meta * 100), Math.min(100, prom("estudio") / meta.estudio_meta * 100), prom("sueno") * 100, Math.min(100, prom("tareas") * 20), (reg.filter(d => d.animo != null).reduce((a, d) => a + d.animo, 0) / Math.max(1, reg.filter(d => d.animo != null).length)) * 50];
  B.grafico("g-radar", {radar: {indicator: ["Agua", "Estudio", "Sueño", "Tareas", "Ánimo"].map(n => ({name: n, max: 100})), axisName: {color: B.css("--suave")}, splitLine: {lineStyle: {color: B.css("--borde")}}, splitArea: {show: false}, axisLine: {lineStyle: {color: B.css("--borde")}}},
    series: [{type: "radar", data: [{value: val.map(v => +v.toFixed(0)), areaStyle: {opacity: .3}, lineStyle: {width: 3}}]}]});
  B.grafico("g-agua-est", {grid: {left: 40, right: 40, top: 30, bottom: 30}, legend: {textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: f, ...B.ejes()},
    yAxis: [{type: "value", name: "vasos", ...B.ejes()}, {type: "value", name: "min", ...B.ejes(), splitLine: {show: false}}],
    series: [{name: "Agua", type: "bar", data: r.dias.map(d => d.agua), itemStyle: {color: "#8FA7C6", borderRadius: [6, 6, 0, 0]}}, {name: "Estudio", type: "line", yAxisIndex: 1, smooth: true, data: r.dias.map(d => d.estudio), lineStyle: {width: 3}}]});
  $("#p-rec").innerHTML = r.recomendaciones.length ? r.recomendaciones.map(x => `<div style="margin-bottom:12px"><b class="acento" style="font-size:1.2rem;color:var(--titulo)">${x.area}</b><div class="mini">${x.texto}</div></div>`).join("")
    : `<p class="suave">Con más días registrados aquí aparecerán las áreas donde conviene mejorar. Si un día no sale, déjalo pasar: mañana se reorganiza.</p>`;
}

/* ---------- LAB ---------- */
async function cargarLab() {
  const r = await B.api("/api/coach");
  if (!r.ok) return;
  const e = r.estado, d = r.decision;
  $("#l-estado").innerHTML = `<table class="tabla">${[["Tipo de día", d.info.tipo_dia], ["Franja", ["Madrugada", "Mañana", "Mediodía", "Tarde", "Noche", "21h", "22h"][d.info.franja]], ["Vasos de agua", e.agua],
    ["Bloques de estudio", e.estudio_bloques + " de " + d.info.meta_estudio], ["Tareas pendientes", e.tareas_pend], ["Ánimo", e.animo], ["Avisos hoy", e.avisos], ["Examen cerca", e.examen ? "sí" : "no"]]
    .map(([a, b]) => `<tr><td class="suave">${a}</td><td><b>${b}</b></td></tr>`).join("")}</table><div class="mini suave" style="margin-top:8px">Estado número ${d.s} de la tabla Q</div>`;
  const qs = Object.entries(d.q_todas || d.q), perm = new Set(d.permitidas || Object.keys(d.q));
  B.grafico("g-q", {grid: {left: 70, right: 70, top: 10, bottom: 20}, xAxis: {type: "value", ...B.ejes()}, yAxis: {type: "category", data: qs.map(x => x[0]), ...B.ejes()},
    series: [{type: "bar", data: qs.map(([k, v]) => ({value: v, itemStyle: {color: k === d.accion ? B.css("--pri") : perm.has(k) ? B.css("--pri2") : B.css("--borde"), borderRadius: 8}})),
      label: {show: true, position: "right", color: B.css("--suave"), formatter: p => perm.has(p.name) ? p.value : p.value + " bloqueada"}}]});
  $("#l-dec").textContent = `En la próxima decisión, a las ${d.hora}, elegiría ${d.accion}${d.tono ? " con tono " + d.tono : ""}: es la acción con mayor valor Q entre las que permiten las reglas.`;
  const xs = Array.from({length: 60}, (_, i) => i / 59), lb = (x) => { let s = 0; for (let k = 1; k < 200; k++) s += Math.log(k); return s; };
  const beta = (x, a, b) => { const lg = n => { let s = 0; for (let k = 2; k < n; k++) s += Math.log(k); return s; }; const lB = lg(Math.round(a)) + lg(Math.round(b)) - lg(Math.round(a + b));
    return x <= 0 || x >= 1 ? 0 : Math.exp((a - 1) * Math.log(x) + (b - 1) * Math.log(1 - x) - lB); };
  B.grafico("g-tonos", {grid: {left: 30, right: 10, top: 30, bottom: 24}, legend: {textStyle: {color: B.css("--suave")}}, xAxis: {type: "value", min: 0, max: 1, ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: ["suave", "animado", "firme"].map((t, k) => ({name: t, type: "line", smooth: true, symbol: "none", areaStyle: {opacity: .15}, lineStyle: {width: 3}, data: xs.map(x => [x, +beta(x, r.tonos.a[k], r.tonos.b[k]).toFixed(3)])}))});
  const cnt = {cumplido: 0, mas_tarde: 0, ignorado: 0, pendiente: 0};
  r.avisos.forEach(a => cnt[a.resultado || "pendiente"]++);
  if (!r.avisos.length) { echarts.getInstanceByDom($("#g-resp"))?.dispose(); $("#g-resp").innerHTML = `<div class="suave mini" style="display:grid;place-items:center;height:100%">Aún no hay avisos. Llegan cada hora desde las 6:00 según decida tu agente.</div>`; }
  else B.grafico("g-resp", {tooltip: {trigger: "item"}, series: [{type: "pie", radius: ["45%", "72%"], itemStyle: {borderRadius: 10, borderColor: B.css("--fondo"), borderWidth: 3}, label: {color: B.css("--suave")},
    data: [["Listo", cnt.cumplido, "#8FB39A"], ["Más tarde", cnt.mas_tarde, "#C9A96E"], ["Sin respuesta", cnt.ignorado, "#C0506A"], ["Pendiente", cnt.pendiente, "#9B86C9"]].map(([n, v, c]) => ({name: n, value: v, itemStyle: {color: c}}))}]});
  $("#l-avisos").innerHTML = `<table class="tabla"><tr><th>Hora</th><th>Aviso</th><th>Tono</th><th>Respuesta</th></tr>${r.avisos.map(a => `<tr><td>${a.fechahora.slice(5, 16).replace("T", " ")}</td><td>${a.accion}</td><td>${a.tono}</td><td>${a.resultado || "pendiente"}</td></tr>`).join("")}</table>`;
}
$("#l-probar").onclick = async () => { const r = await B.api("/api/coach/probar", {method: "POST"});
  if (r.decision && !r.decision.a) B.aviso("Tu agente eligió silencio", "En este estado el valor de no avisar es el más alto, por ejemplo porque estás en un bloque ocupado o ya hubo muchos avisos hoy.");
  setTimeout(latido, 400); setTimeout(cargarLab, 1200); };

/* ---------- AJUSTES ---------- */
const PALETAS = [["rosa", "Rosa perla", "linear-gradient(135deg,#F4C7D3,#DCCFF2,#7A1F3D)"], ["lila", "Lila y marino", "linear-gradient(135deg,#DCCFF2,#C9D6EE,#1F2A44)"],
  ["cafe", "Beige y café", "linear-gradient(135deg,#E9D5BC,#F4DCD6,#6B4A35)"], ["marino", "Marino y perla", "linear-gradient(135deg,#F4F6FA,#C9D6EE,#1F2A44)"], ["borgona", "Borgoña", "linear-gradient(135deg,#E8B4C3,#E9D5BC,#5E1530)"]];
async function cargarAjustes() {
  const r = await B.api("/api/yo"); S.yo = r.usuario; const a = S.yo.ajustes;
  $("#muestras").innerHTML = PALETAS.map(([k, n, g]) => `<div class="muestra ${document.documentElement.dataset.paleta === k ? "on" : ""}" data-p="${k}"><div class="pinta" style="background:${g}"></div>${n}</div>`).join("");
  $$(".muestra").forEach(m => m.onclick = async () => { B.tema(m.dataset.p); await B.api("/api/ajustes", {method: "POST", body: {paleta: m.dataset.p}}); cargarAjustes(); });
  $("#t-oscuro").classList.toggle("on", document.documentElement.dataset.modo === "oscuro");
  $("#tamano").value = a.tamano || 1; $("#bloqueo-min").value = a.bloqueo_min || 10;
  const ini = await B.api("/api/inicio");
  $("#aj-mencion").innerHTML = ini.menciones.map(m => `<option value="${m.id}" ${m.id === S.yo.mencion ? "selected" : ""}>${B.html(m.nombre)}</option>`).join("");
  $("#aj-nombre").value = S.yo.nombre; $("#aj-m1").value = a.mascota_personal?.nombre || "Canela"; $("#aj-m2").value = a.mascota_academica?.nombre || "Nacho";
  $("#t-avisos").classList.toggle("on", a.avisos !== false); $("#t-alarma").classList.toggle("on", a.alarma_manana !== false);
  const hoy = await B.api("/api/hoy");
  $("#aj-desp").value = a.despertar || "05:30"; $("#aj-despf").value = a.despertar_finde || "06:00"; $("#aj-dorm").value = a.dormir || hoy.dormir;
  $("#aj-agua").value = a.agua_meta_vasos || hoy.agua_meta; $("#aj-est").value = a.estudio_meta_min || hoy.estudio_meta; $("#aj-max").value = a.max_avisos_dia || 6;
}
$("#t-oscuro").onclick = () => $("#b-modo").click();
$("#tamano").oninput = e => document.documentElement.style.setProperty("--escala", e.target.value);
$("#tamano").onchange = e => B.api("/api/ajustes", {method: "POST", body: {tamano: +e.target.value}});
$("#bloqueo-min").onchange = async e => { await B.api("/api/ajustes", {method: "POST", body: {bloqueo_min: +e.target.value}}); S.yo.ajustes.bloqueo_min = +e.target.value; };
$("#t-avisos").onclick = async () => { const on = !$("#t-avisos").classList.contains("on"); $("#t-avisos").classList.toggle("on", on); await B.api("/api/ajustes", {method: "POST", body: {avisos: on}}); };
$("#t-alarma").onclick = async () => { const on = !$("#t-alarma").classList.contains("on"); $("#t-alarma").classList.toggle("on", on); await B.api("/api/ajustes", {method: "POST", body: {alarma_manana: on}}); };
$("#aj-guardar").onclick = async () => { await B.api("/api/ajustes", {method: "POST", body: {despertar: $("#aj-desp").value, despertar_finde: $("#aj-despf").value, dormir: $("#aj-dorm").value,
  agua_meta_vasos: +$("#aj-agua").value, estudio_meta_min: +$("#aj-est").value, max_avisos_dia: +$("#aj-max").value}}); B.aviso("Guardado", "Tu semana se reorganizó con las nuevas metas."); };
$("#aj-perfil").onclick = async () => { await B.api("/api/ajustes", {method: "POST", body: {nombre: $("#aj-nombre").value, mencion: $("#aj-mencion").value,
  mascota_personal: {nombre: $("#aj-m1").value, raza: "cocker"}, mascota_academica: {nombre: $("#aj-m2").value, raza: "caniche"}}}); B.aviso("Guardado", "Perfil actualizado."); iniciar(); };
$("#c-guardar").onclick = async () => { const r = await B.api("/api/clave", {method: "POST", body: {actual: $("#c-actual").value, nueva: $("#c-nueva").value}});
  $("#c-error").textContent = r.ok ? "" : r.error; if (r.ok) { B.aviso("Listo", "Contraseña cambiada."); $("#c-actual").value = $("#c-nueva").value = ""; } };

/* inicio */
async function iniciar() {
  const r = await B.api("/api/yo"); if (!r.ok) return;
  S.yo = r.usuario; const a = S.yo.ajustes;
  B.tema(a.paleta || "rosa", a.modo || "claro"); pintaModo();
  document.documentElement.style.setProperty("--escala", a.tamano || 1);
  S.mPer = B.mascota("#masc-personal", "cocker", a.mascota_personal?.nombre || "Canela");
  S.mAca = B.mascota("#masc-acad", "caniche", a.mascota_academica?.nombre || "Nacho");
  const v = (location.hash || "#hoy").slice(1);
  ir(v === "bienvenida" ? "estudio" : (["hoy", "semana", "estudio", "finanzas", "animo", "progreso", "lab", "ajustes"].includes(v) ? v : "hoy"));
  if (v === "bienvenida") setTimeout(() => S.mAca.decir("Sube tu record en PDF para marcar tus materias."), 1200);
  latido();
}
document.addEventListener("tema", () => { if (S.yo) setTimeout(() => ir(S.vista), 50); });
iniciar();
