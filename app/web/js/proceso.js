/* Bloom · vista de proceso para la defensa. Lee los manifest de cada fase y muestra todo en vivo, sin internet. */
B.efectos();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const P = {fases: [], fase: 1, imgs: [], lb: 0, alg: "qlearning"};
const NOMBRE = {qlearning: "Q-learning", sarsa: "SARSA", esarsa: "Expected SARSA", dynaq: "Dyna-Q", reglas: "Reglas fijas", reglas_ts: "Reglas con bandido",
  aleatorio: "Azar", silencio: "Silencio", primero_libre: "Primer hueco libre", codiciosa: "Heurística codiciosa", aleatoria: "Azar"};

/* barra: modo, paleta y progreso de lectura */
const PALS = [["rosa", "Rosa perla"], ["lila", "Lila y marino"], ["cafe", "Beige y café"], ["marino", "Marino"], ["borgona", "Borgoña"]];
$("#paleta").innerHTML = PALS.map(([k, n]) => `<option value="${k}">${n}</option>`).join(""); $("#paleta").value = document.documentElement.dataset.paleta;
$("#paleta").onchange = e => { B.tema(e.target.value); redibujar(); };
const pm = () => $("#modo").innerHTML = B.ico(document.documentElement.dataset.modo === "oscuro" ? "sol" : "luna", 18); pm();
$("#modo").onclick = () => { B.tema(null, document.documentElement.dataset.modo === "oscuro" ? "claro" : "oscuro"); pm(); redibujar(); };
addEventListener("scroll", () => {
  const h = document.documentElement; $("#progreso-lectura").style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight) * 100) + "%";
  let act = ""; $$(".seccion, .hero").forEach(s => { if (s.getBoundingClientRect().top < 140) act = s.id; });
  $$(".enlaces a").forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + act));
}, {passive: true});
const aparecer = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { gsap.to(e.target, {y: 0, opacity: 1, duration: .9, ease: "power3.out"}); aparecer.unobserve(e.target); } }), {threshold: 0.01});
const animarEntrada = () => $$(".seccion .tarjeta, .cab-seccion").forEach(el => { if (!el.dataset.ap) { el.dataset.ap = 1; gsap.set(el, {y: 40, opacity: 0}); aparecer.observe(el); } });

const metr = (f, n) => (P.fases.find(x => x.numero === f)?.metricas || []).find(m => m.nombre === n)?.valor;

/* ---------- inicio ---------- */
async function cargar() {
  const r = await B.api("/api/proceso");
  P.fases = r.fases; P.reg = r.registro;
  const g = P.reg.coach || {}, pl = P.reg.planificador || {};
  const kp = [["Coach ganador", g.nombre || "Q-learning", "regla de selección fijada antes de ver resultados"],
    ["Mejora frente a reglas fijas", "+" + (+metr(8, "mejora_vs_reglas")).toLocaleString("es-BO", {maximumFractionDigits: 1}) + " pts", `por semana, p = ${(+metr(8, "p_vs_reglas")).toExponential(1)}`],
    ["Personas que mejoran", (metr(8, "pct_personas_mejor") ?? "") + " %", "de 300 personas simuladas nunca vistas"],
    ["Imágenes y fases", r.fases.reduce((a, f) => a + f.imagenes.length, 0), `${r.fases.length} fases con bitácora`]];
  $("#hero-kpis").innerHTML = kp.map(([a, b, c]) => `<div class="tarjeta alzar"><div class="etiqueta">${a}</div><div class="numero">${b}</div><div class="mini suave">${c}</div></div>`).join("");
  B.entra(".hero-txt > *", {y: 30, opacity: 0, stagger: .1, duration: .9, ease: "power3.out"});
  B.entra("#hero-kpis .tarjeta", {y: 40, opacity: 0, scale: .95, stagger: .1, duration: .9, delay: .3, ease: "back.out(1.4)"});
  ciclo(); lineaTiempo(); await verFase(1); fotos(); await resultados(); await conclusiones(); bitacora(); plan();
  B.inclinar(); animarEntrada();
}

/* ---------- ciclo de RL ---------- */
const COMP = {
  agente: ["Agente", "Quien decide. Observa el estado y elige una acción según su política.", "Dos agentes tabulares: el coach, que decide cada hora si avisar y de qué, y el planificador, que coloca cada tarea flexible en un día y una franja."],
  entorno: ["Entorno", "Todo lo que responde a las acciones del agente y le devuelve un nuevo estado y una recompensa.", "Una semana simulada con la rutina real de la U, la pasantía y el trabajo, y una persona simulada con parámetros ocultos: hora de mayor energía, tono preferido y cansancio ante los avisos."],
  estado: ["Estado s", "La información que el agente usa para decidir.", "Coach: tipo de día por K-means, franja horaria, agua, estudio, tareas, ánimo, avisos del día y dos rasgos de la persona; 61 236 estados con 6 tipos de día, de los que el entrenamiento visitó unos 19 000. Planificador: tipo de tarea, cuántas van, franja anterior, separación y escasez de huecos; 2352 estados."],
  accion: ["Acción a", "Lo que el agente puede hacer en cada estado.", "Coach: silencio, agua, estudio, tarea o dormir; el tono lo elige un bandido de Thompson aparte. Planificador: 42 acciones, 7 días por 6 franjas. Las reglas duras se aplican con máscara."],
  recompensa: ["Recompensa r", "La señal numérica que dice qué tan buena fue la acción.", "Cumplir estudio +1, tarea +1, agua +0.3, dormir a tiempo +3. Más tarde −1, ignorado −0.3, cada aviso −0.05. En el planificador, el valor de la tarea si se cumple y castigos por terminar tarde o gym en días seguidos."],
  politica: ["Política π", "La regla que asigna una acción a cada estado.", "ε codiciosa durante el entrenamiento, con ε que baja de 1 a 0.05. En uso, la acción de mayor Q entre las permitidas con 5 % de exploración."],
  valor: ["Función de valor", "Cuánta recompensa futura espera el agente desde un estado o un par estado acción.", "Tabla Q de 61 236 × 5 para el coach y de 2352 × 42 para el planificador. V(s) = max Q(s,a). La fase 9 abre estas tablas y las explica."],
};
function ciclo() {
  const pri = B.css("--pri"), pri2 = B.css("--pri2"), ac = B.css("--acento"), ac2 = B.css("--acento2"), tx = B.css("--texto"), sup = B.css("--sup-solida");
  const nodo = (k, x, y, w, h, c, t, sub, claro) => { const tc = claro ? "#2A1420" : tx; return `<g class="nodo" data-k="${k}" style="transform-origin:${x + w / 2}px ${y + h / 2}px"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="26" fill="${c}" stroke="${claro ? "#2A1420" : pri2}" stroke-opacity="${claro ? ".18" : ".3"}"/>
    <text x="${x + w / 2}" y="${y + h / 2 - 4}" text-anchor="middle" font-family="Playfair" font-size="${claro ? 24 : 20}" font-weight="${claro ? 700 : 400}" fill="${tc}">${t}</text><text x="${x + w / 2}" y="${y + h / 2 + 18}" text-anchor="middle" font-family="DM Sans" font-size="${claro ? 12 : 11}" fill="${tc}" opacity="${claro ? ".85" : ".75"}">${sub}</text></g>`; };
  $("#ciclo").innerHTML = `<defs><marker id="pf" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="${pri2}"/></marker></defs>
    <path id="c1" d="M200 95 C 300 20, 380 30, 420 120" stroke="${pri2}" stroke-width="2.5" fill="none" marker-end="url(#pf)" stroke-dasharray="6 6"/>
    <path id="c2" d="M410 270 C 360 370, 220 370, 160 280" stroke="${pri2}" stroke-width="2.5" fill="none" marker-end="url(#pf)" stroke-dasharray="6 6"/>
    <path d="M410 250 C 330 300, 240 300, 170 255" stroke="${B.css("--oro")}" stroke-width="2.5" fill="none" marker-end="url(#pf)" stroke-dasharray="6 6"/>
    ${nodo("agente", 40, 110, 170, 150, "#F6CFDA", "Agente", "coach y planificador", 1)}${nodo("entorno", 350, 110, 170, 150, "#DCD3F2", "Entorno", "semana y persona", 1)}
    ${nodo("accion", 230, 18, 110, 50, sup, "Acción", "avisar o colocar")}${nodo("estado", 225, 330, 120, 50, sup, "Estado", "s ∈ S")}
    ${nodo("recompensa", 214, 262, 144, 46, sup, "Recompensa", "r")}
    ${nodo("politica", 30, 300, 130, 50, sup, "Política", "π(s)")}${nodo("valor", 400, 300, 140, 50, sup, "Valor Q", "tabla")}
    <circle r="7" fill="${pri}"><animateMotion dur="2.6s" repeatCount="indefinite"><mpath href="#c1"/></animateMotion></circle>
    <circle r="7" fill="${pri}"><animateMotion dur="2.6s" begin="1.3s" repeatCount="indefinite"><mpath href="#c2"/></animateMotion></circle>`;
  $$("#ciclo .nodo").forEach(n => n.onclick = () => detalleRL(n.dataset.k));
  detalleRL(P.rl || "agente");
}
function detalleRL(k) {
  P.rl = k; const [t, teo, bl] = COMP[k];
  $("#rl-detalle").innerHTML = `<div class="etiqueta">Componente</div><h2>${t}</h2><p><b class="acento" style="font-size:1.15rem;color:var(--titulo)">En teoría.</b> ${teo}</p>
    <p><b class="acento" style="font-size:1.15rem;color:var(--titulo)">En Bloom.</b> ${bl}</p><div class="fila" style="margin-top:10px">${Object.keys(COMP).map(x => `<span class="chip ${x === k ? "on" : ""}" data-rl="${x}">${COMP[x][0]}</span>`).join("")}</div>`;
  $$("[data-rl]").forEach(c => c.onclick = () => detalleRL(c.dataset.rl));
  B.entra("#rl-detalle > *", {y: 10, opacity: 0, stagger: .05, duration: .4});
}

/* ---------- linea de tiempo y fases ---------- */
function lineaTiempo() {
  $("#linea").innerHTML = P.fases.map(f => `<button class="hito" data-f="${f.numero}"><span class="punto">${String(f.numero).padStart(2, "0")}</span><span class="nom">${B.html(f.nombre)}</span></button>`).join("");
  $$(".hito").forEach(h => h.onclick = () => verFase(+h.dataset.f));
}
async function verFase(n) {
  P.fase = n; const f = P.fases.find(x => x.numero === n); if (!f) return;
  $$(".hito").forEach(h => h.classList.toggle("on", +h.dataset.f === n));
  const vivo = {6: "#vivo", 7: "#vivo", 8: "#resultados", 11: "#plan", 12: "#bitacora"}[n];
  $("#fase-panel").innerHTML = `
    <div class="fase-cab"><div><div class="etiqueta">Fase ${String(n).padStart(2, "0")} · ${f.script}</div><h2>${B.html(f.nombre)}</h2><p>${B.html(f.objetivo)}</p>
      ${f.teoria ? `<p class="suave"><span class="acento" style="color:var(--titulo);font-size:1.1rem">Teoría.</span> ${B.html(f.teoria)}</p>` : ""}</div>
      <div><div class="etiqueta">Modelos y técnicas</div><div class="fila" style="margin-top:8px">${f.modelos.map(m => `<span class="chip">${B.html(m)}</span>`).join("") || "<span class='mini suave'>Procesamiento de datos</span>"}</div>
      <div class="mini suave" style="margin-top:12px">${f.imagenes.length} imágenes · ${f.duracion_s} s · corrida ${f.corrida}</div>
      ${vivo ? `<a class="btn peq" style="margin-top:12px" href="${vivo}">${B.ico("reproducir", 14)} Fase en vivo</a>` : ""}</div></div>
    <div class="flujo"><div class="caja"><b>Entrada</b>${f.entradas.map(B.html).join("<br>")}</div><div class="flecha">${B.ico("proceso", 22)}</div>
      <div class="caja"><b>Proceso</b>${B.html(f.resumen)}</div><div class="flecha">${B.ico("proceso", 22)}</div><div class="caja"><b>Salida</b>${f.salidas.map(B.html).join("<br>")}</div></div>
    <div class="subtabs"><span class="chip on" data-t="demo">Demostración en vivo</span><span class="chip" data-t="img">Imágenes numeradas</span><span class="chip" data-t="met">Métricas</span><span class="chip" data-t="cod">Script principal</span><span class="chip" data-t="hal">Hallazgos</span></div>
    <div id="fase-cont"></div>`;
  const tabs = {demo: () => DEMO.montar($("#fase-cont"), n, () => { if (n < 12) { verFase(n + 1).then(() => $("#fase-panel").scrollIntoView({behavior: "smooth", block: "start"})); } else DEMO.tour = false; }), img: () => galeria(f), met: () => metricas(f), cod: () => codigo(n), hal: () => { $("#fase-cont").innerHTML = `<ul style="line-height:1.8">${f.hallazgos.map(h => `<li>${B.html(h)}</li>`).join("")}</ul>`; }};
  $$("[data-t]").forEach(c => c.onclick = () => { DEMO.parar(); $$("[data-t]").forEach(x => x.classList.toggle("on", x === c)); tabs[c.dataset.t](); });
  tabs.demo();
  B.entra("#fase-panel > *", {y: 16, opacity: 0, stagger: .06, duration: .5});
}
function galeria(f) {
  P.imgs = f.imagenes.map(i => ({...i, src: `/salidas/fase_${String(f.numero).padStart(2, "0")}/img/${i.archivo}`}));
  $("#fase-cont").innerHTML = `<div class="galeria">${P.imgs.map((i, k) => `<div class="mini-img ${i.principal ? "principal" : ""}" data-k="${k}"><span class="cod">${i.codigo}</span><img src="${i.src}" alt="">
    <div class="pie-img"><b>${B.html(i.titulo)}</b><div class="suave" style="margin-top:4px">${B.html(i.explicacion.slice(0, 110))}${i.explicacion.length > 110 ? "..." : ""}</div></div></div>`).join("")}</div>`;
  $$(".mini-img").forEach(m => m.onclick = () => abrirLB(+m.dataset.k));
  B.entra(".mini-img", {y: 20, opacity: 0, stagger: {amount: .4}, duration: .45});
}
function metricas(f) {
  $("#fase-cont").innerHTML = f.metricas.length ? `<div class="metricas-fase">${f.metricas.map(m => `<div class="m"><div class="etiqueta">${B.html(m.nombre.replaceAll("_", " "))}</div>
    <div class="v">${typeof m.valor === "number" ? (Math.abs(m.valor) < 0.001 && m.valor !== 0 ? m.valor.toExponential(2) : +m.valor.toFixed(3)) : B.html(m.valor)} ${m.unidad || ""}</div><div class="mini suave">${B.html(m.interpretacion)}</div></div>`).join("")}</div>` : "<p class='suave'>Esta fase prepara datos para las siguientes.</p>";
}
async function codigo(n) {
  $("#fase-cont").innerHTML = "<p class='suave'>Cargando el script...</p>";
  const r = await B.api("/api/proceso/script/" + n);
  $("#fase-cont").innerHTML = `<div class="mini suave" style="margin-bottom:8px">${r.nombre} · ${r.lineas} líneas</div><div class="codigo-cont">${r.html}</div>`;
}
const abrirLB = k => { P.lb = (k + P.imgs.length) % P.imgs.length; const i = P.imgs[P.lb];
  $("#lb-img").src = i.src; $("#lb-txt").innerHTML = `<b>${i.codigo} · ${B.html(i.titulo)}</b>${B.html(i.explicacion)}`; $("#lightbox").classList.add("on"); B.entra("#lb-img", {scale: .94, opacity: 0, duration: .4}); };
$("#lb-cerrar").innerHTML = B.ico("x", 22); $("#lb-ant").innerHTML = "‹"; $("#lb-sig").innerHTML = "›";
$("#lb-cerrar").onclick = () => $("#lightbox").classList.remove("on");
$("#lightbox").onclick = e => { if (e.target.id === "lightbox") $("#lb-cerrar").click(); };
$("#tour-fases").onclick = () => { DEMO.tour = true; verFase(1).then(() => $("#fase-panel").scrollIntoView({behavior: "smooth", block: "start"})); };
$("#lb-ant").onclick = () => abrirLB(P.lb - 1); $("#lb-sig").onclick = () => abrirLB(P.lb + 1);
addEventListener("keydown", e => { if (!$("#lightbox").classList.contains("on")) return; if (e.key === "Escape") $("#lb-cerrar").click(); if (e.key === "ArrowRight") abrirLB(P.lb + 1); if (e.key === "ArrowLeft") abrirLB(P.lb - 1); });

/* ---------- entrenamiento en vivo ---------- */
let fuente = null;
$("#v-iniciar").onclick = () => {
  if (fuente) { fuente.close(); fuente = null; $("#v-iniciar").textContent = "Iniciar entrenamiento"; return; }
  const datos = {qlearning: [], sarsa: []}, crudo = {qlearning: [], sarsa: []}, xs = [];
  const extra = {x: [], td: {qlearning: [], sarsa: []}, est: {qlearning: [], sarsa: []}, mt: {qlearning: [], sarsa: []}, mtc: {qlearning: [], sarsa: []}, rc: {x: [], p: [], c: []}};
  const g = B.grafico("g-vivo", {grid: {left: 44, right: 20, top: 40, bottom: 34}, legend: {textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(),
    xAxis: {type: "category", data: xs, ...B.ejes()}, yAxis: {type: "value", scale: true, ...B.ejes()},
    series: [{name: "Q-learning", type: "line", smooth: true, symbol: "none", data: datos.qlearning, lineStyle: {width: 3, color: "#7A1F3D"}, itemStyle: {color: "#7A1F3D"}, areaStyle: {opacity: .08, color: "#7A1F3D"}},
      {name: "SARSA", type: "line", smooth: true, symbol: "none", data: datos.sarsa, lineStyle: {width: 3, color: "#1F2A44"}, itemStyle: {color: "#1F2A44"}, areaStyle: {opacity: .08, color: "#1F2A44"}}]});
  $("#v-iniciar").textContent = "Detener";
  $("#v-estado").textContent = "Entrenando en esta computadora...";
  fuente = new EventSource("/api/proceso/entrenar?episodios=" + $("#v-ep").value);
  fuente.onmessage = ev => {
    const d = JSON.parse(ev.data);
    if (d.fin) { fuente.close(); fuente = null; $("#v-iniciar").textContent = "Entrenar otra vez"; $("#v-estado").textContent = "Entrenamiento terminado. Compáralo con las curvas de 40 000 semanas de la fase 7."; return; }
    crudo.qlearning.push(d.qlearning.retorno); crudo.sarsa.push(d.sarsa.retorno);
    const suav = l => +(l.slice(-6).reduce((a, b) => a + b, 0) / Math.min(6, l.length)).toFixed(2);
    xs.push(d.episodio); datos.qlearning.push(suav(crudo.qlearning)); datos.sarsa.push(suav(crudo.sarsa));
    g.setOption({xAxis: {data: xs}, series: [{data: datos.qlearning}, {data: datos.sarsa}]});
    $("#v-n").textContent = d.episodio; $("#v-eps").textContent = "ε " + d.eps.toFixed(2);
    if (d.qlearning.prueba != null) $("#v-prueba").innerHTML = `<div class="fila entre"><span>Q-learning</span><b>${d.qlearning.prueba.toFixed(1)}</b></div><div class="fila entre"><span>SARSA</span><b>${d.sarsa.prueba.toFixed(1)}</b></div>`;
    if (d.traza) semanaVivo(d.traza, `semana ${d.episodio}, con ε = ${d.eps.toFixed(2)}`);
    extra.x.push(d.episodio); ["qlearning", "sarsa"].forEach(a => { extra.td[a].push(+d[a].td.toFixed(3)); extra.est[a].push(d[a].visitados); extra.mtc[a].push(d[a].mas_tarde); const w = extra.mtc[a].slice(-8); extra.mt[a].push(+(w.reduce((x, y) => x + y, 0) / w.length).toFixed(2)); });
    const lin = (id, k, nom) => B.grafico(id, {grid: {left: 46, right: 12, top: 26, bottom: 26}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), animation: false,
      xAxis: {type: "category", data: extra.x, ...B.ejes()}, yAxis: {type: "value", scale: true, name: nom, ...B.ejes()},
      series: [["qlearning", "Q-learning", "#7A1F3D"], ["sarsa", "SARSA", "#1F2A44"]].map(([a, n, c]) => ({name: n, type: "line", smooth: true, symbol: "none", data: extra[k][a], lineStyle: {width: 2.5, color: c}, itemStyle: {color: c}}))});
    lin("g-vivo-td", "td"); lin("g-vivo-est", "est"); lin("g-vivo-mt", "mt");
    if (d.acciones) {
      B.grafico("g-vivo-acc", {grid: {left: 70, right: 30, top: 10, bottom: 26}, xAxis: {type: "value", ...B.ejes()}, yAxis: {type: "category", data: ["silencio", "agua", "estudio", "tarea", "dormir"], ...B.ejes()},
        series: [{type: "bar", data: d.acciones.map((v, i) => ({value: v, itemStyle: {color: ["#B9B0A8", "#8FA7C6", "#7A1F3D", "#C9A96E", "#1F2A44"][i], borderRadius: 8}})), label: {show: true, position: "right", color: B.css("--suave")}}]});
      extra.rc.x.push(d.episodio); extra.rc.p.push(d.premios); extra.rc.c.push(d.castigos);
      B.grafico("g-vivo-rc", {grid: {left: 46, right: 12, top: 26, bottom: 26}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), animation: false, xAxis: {type: "category", data: extra.rc.x, ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
        series: [{name: "Recompensas", type: "bar", stack: "r", data: extra.rc.p, itemStyle: {color: "#7FA88B"}}, {name: "Castigos", type: "bar", stack: "r", data: extra.rc.c, itemStyle: {color: "#C0506A"}}]});
    }
  };
  fuente.onerror = () => { $("#v-estado").textContent = "Se cortó la conexión con el servidor local."; };
};
function semanaVivo(traza, info) {
  const H = Array.from({length: 18}, (_, i) => 5 + i);
  let h = `<div></div>${H.map(x => `<div class="e">${x}h</div>`).join("")}`;
  for (let d = 0; d < 7; d++) {
    h += `<div class="e">${B.DIAS_TXT[d].slice(0, 3)}</div>`;
    H.forEach(x => { const p = traza.find(t => t.d === d && t.h === x && t.a > 0);
      const c = p ? (p.resultado === "cumplido" ? "r" : p.resultado === "mas_tarde" ? "m" : "i") : "";
      h += `<div class="c ${c}" title="${p ? `${p.accion} · ${p.tono} · ${p.resultado} · r ${p.r}` : ""}">${p ? p.accion.slice(0, 3) : ""}</div>`; });
  }
  $("#v-semana").innerHTML = h;
  const a = traza.filter(t => t.a > 0), rr = a.filter(t => t.resultado === "cumplido").length;
  $("#v-traza-info").textContent = `${info} · ${a.length} avisos, ${rr} cumplidos, ${a.filter(t => t.resultado === "mas_tarde").length} Más tarde`;
  B.entra("#v-semana .c.r, #v-semana .c.m, #v-semana .c.i", {scale: 0, stagger: {amount: .3}, duration: .25});
}
async function fotos() {
  const r = await fetch("/api/proceso/datos/7/repeticion_entrenamiento.json").then(x => x.json());
  P.rep = r;
  const pinta = () => {
    const l = P.rep[P.alg]; $("#foto-rango").max = l.length - 1;
    const k = +$("#foto-rango").value, f = l[Math.min(k, l.length - 1)];
    $("#foto").src = `/salidas/fase_07/fotos_entrenamiento/${P.alg}/ep_${String(f.ep).padStart(5, "0")}.png`;
    const a = f.traza.filter(t => t.a > 0);
    $("#foto-info").innerHTML = `<div class="numero" style="font-size:1.8rem">Semana ${f.ep}</div><div>ε ${(+f.eps).toFixed(2)}</div><div>Retorno ${(+f.retorno).toFixed(1)}</div>
      <div style="margin-top:8px">${a.length} avisos</div><div style="color:#7FA88B">${a.filter(t => t.resultado === "cumplido").length} cumplidos</div><div style="color:#C0506A">${a.filter(t => t.resultado === "mas_tarde").length} Más tarde</div>
      <a class="btn sec peq" style="margin-top:12px" href="/salidas/fase_07/fotos_entrenamiento/${P.alg}/entrenamiento.gif" target="_blank">Ver GIF</a>`;
    semanaVivo(f.traza, `foto de la semana ${f.ep} de ${NOMBRE[P.alg]}`);
  };
  $("#foto-rango").oninput = pinta;
  $$("[data-alg]").forEach(c => c.onclick = () => { P.alg = c.dataset.alg; $$("[data-alg]").forEach(x => x.classList.toggle("on", x === c)); pinta(); });
  $("#foto-rango").value = 0; pinta();
}

/* ---------- planificacion en vivo ---------- */
const CATP = {universidad: "#7A1F3D", pasantia: "#1F2A44", trabajo: "#8B6B4E", ingles: "#9B86C9", cachorros: "#D98BA3", cuidado: "#C9A96E", transporte: "#8FA7C6", comida: "#8FB39A",
  iglesia: "#A0789A", evento: "#E07A5F", estudio: "#B04A6E", repaso: "#E07A5F", gym: "#2E4A7A", hogar: "#A57E5C", preparacion: "#C9A96E", ocio: "#9B86C9"};
$$("[data-op]").forEach(c => c.onclick = () => c.classList.toggle("on"));
$("#plan-ir").onclick = () => plan();
async function plan() {
  const ops = new Set($$("[data-op].on").map(c => c.dataset.op)), ev = [], ex = [];
  if (ops.has("evento")) ev.push({dia: 1, ini: "16:00", fin: "20:00", titulo: "Evento"});
  if (ops.has("sabado")) ev.push({dia: 5, ini: "09:00", fin: "13:00", titulo: "Compromiso"});
  if (ops.has("examen")) ex.push([3, "Deep Learning"]);
  const r = await B.api(`/api/proceso/planificar?eventos=${encodeURIComponent(JSON.stringify(ev))}&examenes=${encodeURIComponent(JSON.stringify(ex))}&pasantia=${ops.has("pasantia") ? 0 : 1}`);
  const p = r.plan, PXp = 30, H0 = 5, H1 = 23;
  let h = `<div></div>${B.DIAS_TXT.map(d => `<div class="dia-cab">${d}</div>`).join("")}<div style="position:relative;height:${(H1 - H0) * PXp}px">${Array.from({length: H1 - H0}, (_, i) => `<div class="hora" style="position:absolute;top:${i * PXp}px;right:0">${H0 + i}:00</div>`).join("")}</div>`;
  for (let d = 0; d < 7; d++) {
    h += `<div class="dia-col" style="height:${(H1 - H0) * PXp}px">` + p.fijos.filter(b => b.dia === d).map(b => blq(b, b.categoria || b.tipo, false, PXp, H0)).join("") +
      p.bloques.filter(b => b.dia === d).map(b => blq(b, b.tipo, true, PXp, H0)).join("") + `</div>`;
  }
  $("#plan-semana").innerHTML = h;
  B.entra("#plan-semana .bloque:not(.agente)", {opacity: 0, duration: .4});
  const ag = $$("#plan-semana .bloque.agente"); ag.sort((a, b) => +a.dataset.o - +b.dataset.o);
  B.entra(ag, {y: -40, opacity: 0, duration: .5, stagger: {amount: 1.4}, ease: "back.out(1.7)", delay: .2});
  $("#plan-ley").innerHTML = Object.entries({Universidad: "universidad", Pasantía: "pasantia", Trabajo: "trabajo", Estudio: "estudio", Gym: "gym", Hogar: "hogar", Repaso: "repaso", Eventos: "evento"})
    .map(([n, k]) => `<span><i style="background:${CATP[k]}"></i>${n}</span>`).join("") + `<span><i style="outline:2px dashed var(--suave)"></i>Colocado por el agente</span>`;
  $("#plan-pasos").innerHTML = p.bloques.map((b, i) => `<div><b>${i + 1}.</b> ${B.html(b.titulo)} → ${B.DIAS_TXT[b.dia]} ${b.ini}, ${b.franja}. Q = ${b.q}${b.alternativas[1] ? `, segunda opción ${b.alternativas[1].dia} ${b.alternativas[1].franja} con Q = ${b.alternativas[1].q}` : ""}</div>`).join("");
  $("#plan-res").innerHTML = `<div class="r2"><div><div class="etiqueta">Bloques colocados</div><div class="numero">${p.bloques.length}</div></div><div><div class="etiqueta">Estudio planificado</div><div class="numero">${p.estudio_min}</div><div class="mini suave">de ${p.meta_estudio} min</div></div></div>
    ${p.sin_lugar.length ? `<div class="alerta" style="margin-top:12px">Sin lugar: ${p.sin_lugar.join(", ")}</div>` : `<p class="suave">Todas las tareas encontraron lugar.</p>`}
    <p class="mini suave">Si un bloque de estudio no entra en su día, se compensa el fin de semana. Los repasos aparecen solo si hay examen.</p>`;
}
const blq = (b, cat, ag, PXp, H0) => { const t = (B.min(b.ini) - H0 * 60) / 60 * PXp, hh = Math.max(12, (B.min(b.fin) - B.min(b.ini)) / 60 * PXp - 2);
  return `<div class="bloque ${ag ? "agente" : ""} ${b.tipo === "paralelo" ? "paralelo" : ""}" data-o="${b.dia * 100 + B.min(b.ini) / 10}" style="top:${t}px;height:${hh}px;background:${CATP[cat] || "#999"}" title="${B.html(b.titulo)} ${b.ini} a ${b.fin}"><b>${B.html(b.titulo)}</b></div>`; };

/* ---------- resultados ---------- */
async function resultados() {
  const [res, pr, pl] = await Promise.all([B.api("/api/proceso/csv/8/resumen_politicas.csv"), B.api("/api/proceso/csv/8/pruebas.csv"), B.api("/api/proceso/csv/11/comparacion.csv")]);
  P.res = res.filas; P.pr = pr.filas; P.pl = pl.filas;
  const g = P.reg.coach || {}, p = P.reg.planificador || {};
  $("#ganador").innerHTML = `<div class="medalla">${B.html(g.nombre || "")}</div><div><div class="etiqueta">Por qué ganó</div><h2>${B.html(g.nombre)} es el coach de Bloom</h2>
    <p>Ganó porque ${B.html(g.motivo || "")}. Retorno semanal en prueba ${(+g.retorno_prueba).toFixed(2)} con ${(+g.mas_tarde).toFixed(2)} Más tarde por semana. La regla de selección se fijó antes de ver los resultados: primero el retorno y, si la diferencia no es significativa, el que molesta menos.</p>
    <p class="suave">${B.html(p.nombre || "")} también ganó en el planificador: ${B.html(p.motivo || "")}. Ambos modelos quedan registrados con su huella ${g.sha1} y ${p.sha1}.</p></div>`;
  redibujar();
  $("#pruebas").innerHTML = `<table class="tabla"><tr><th>Comparación</th><th>Prueba</th><th>p</th><th>Mejora</th><th>d de Cohen</th></tr>${P.pr.map(x => `<tr><td>${x.comparacion.split(" vs ").map(k => NOMBRE[k] || k).join(" vs ")}</td><td>${x.prueba}</td>
    <td>${(+x.p_valor) < 0.001 ? (+x.p_valor).toExponential(1) : (+x.p_valor).toFixed(3)}</td><td>${(+x.mejora_media).toFixed(2)}</td><td>${x.d_cohen ? (+x.d_cohen).toFixed(2) : ""}</td></tr>`).join("")}</table>`;
}
function redibujar() {
  if (P.res) {
    const r = P.res, col = x => ({qlearning: "#7A1F3D", sarsa: "#1F2A44", esarsa: "#9B86C9", dynaq: "#C9A96E"}[x] || "#B9B0A8");
    B.grafico("g-res-ret", {grid: {left: 120, right: 30, top: 10, bottom: 30}, tooltip: {trigger: "item"}, xAxis: {type: "value", scale: true, ...B.ejes()},
      yAxis: {type: "category", inverse: true, data: r.map(x => NOMBRE[x.politica]), ...B.ejes()},
      series: [{type: "bar", data: r.map(x => ({value: +(+x.retorno).toFixed(2), itemStyle: {color: col(x.politica), borderRadius: 10}})), label: {show: true, position: "right", color: B.css("--suave")}},
        {type: "custom", renderItem: (pa, api) => { const y = api.coord([0, api.value(0)])[1], a = api.coord([api.value(1), 0])[0], b = api.coord([api.value(2), 0])[0];
          return {type: "line", shape: {x1: a, y1: y, x2: b, y2: y}, style: {stroke: B.css("--texto"), lineWidth: 2}}; }, data: r.map((x, i) => [i, +x.ic_bajo, +x.ic_alto]), z: 5}]});
    B.grafico("g-res-mt", {grid: {left: 50, right: 20, top: 30, bottom: 50}, tooltip: {trigger: "item", formatter: p => `${p.data[3]}<br>retorno ${p.data[1]}<br>Más tarde ${p.data[0]}`},
      xAxis: {type: "value", name: "Más tarde por semana", nameLocation: "center", nameGap: 30, ...B.ejes()}, yAxis: {type: "value", name: "retorno", scale: true, ...B.ejes()},
      series: [{type: "scatter", symbolSize: d => 18 + d[2] / 25, data: r.map(x => [+(+x.mas_tarde).toFixed(2), +(+x.retorno).toFixed(2), +x.minutos_estudio, NOMBRE[x.politica]]),
        itemStyle: {color: p => col(r[p.dataIndex].politica), opacity: .85}, label: {show: true, formatter: p => p.data[3], position: "top", color: B.css("--suave"), fontSize: 11}}]});
  }
  if (P.pl) B.grafico("g-res-plan", {grid: {left: 50, right: 20, top: 30, bottom: 60}, tooltip: B.tooltip(), xAxis: {type: "category", data: P.pl.map(x => NOMBRE[x.politica]), axisLabel: {rotate: 20, color: B.css("--suave")}},
    yAxis: {type: "value", scale: true, ...B.ejes()}, series: [{type: "bar", data: P.pl.map(x => ({value: +(+x.retorno).toFixed(2), itemStyle: {borderRadius: [10, 10, 2, 2], color: ["qlearning", "sarsa", "esarsa"].includes(x.politica) ? B.css("--pri2") : "#C9B8A8"}})),
      label: {show: true, position: "top", color: B.css("--suave")}}]});
  ciclo();
}

/* ---------- conclusiones ---------- */
function tdTexto() {
  const g = (P.reg.coach || {}).algoritmo || "qlearning", ev = DEMO._ev || [];
  const partes = ["sarsa", "esarsa", "dynaq", "qlearning"].filter(x => x !== g).map(o => { const d = DEMO.pares(ev, g, o).map(([y, x]) => x - y); if (!d.length) return "";
    const p = DEMO.wilcoxon(d), mu = d.reduce((s, v) => s + v, 0) / d.length;
    return `frente a ${NOMBRE[o]} ${mu >= 0 ? "saca" : "pierde"} ${Math.abs(mu).toFixed(2)} puntos y ${p <= 0.05 ? "sí" : "no"} es significativo, p = ${p < .001 ? p.toExponential(1) : p.toFixed(3)}`; }).filter(Boolean);
  return `${NOMBRE[g]} gana: ${partes.join("; ")}. La prueba de Welch entre semillas de la fase 8 llega a la misma conclusión. Cuando no hay diferencia significativa, la regla fijada de antemano desempata por menos molestia.`;
}
async function conclusiones() {
  const g = P.reg.coach || {}, R = Object.fromEntries((P.res || []).map(x => [x.politica, x]));
  const ad = await B.api("/api/proceso/csv/10/adaptacion.csv"), ev = await DEMO.evalDatos();
  const fx = n => P.fases.find(f => f.numero === n);
  const img = (n, k = 0) => { const f = fx(n); const i = f && (f.imagenes.find(x => x.principal) || f.imagenes[k]); return i ? {n, i} : null; };
  const maxAv = Math.max(...ev.map(r => +r.avisos_dia));
  const c = [["El aprendizaje supera a las reglas", `${g.nombre} logra ${(+metr(8, "mejora_vs_reglas")).toLocaleString("es-BO", {maximumFractionDigits: 1})} puntos más por semana que una app de recordatorios fijos y mejora a ${metr(8, "pct_personas_mejor")} % de las personas nuevas, con casi la mitad de Más tarde.`, "c-reglas", 8],
    ["Los métodos TD quedan cerca", tdTexto(), "c-td", 8],
    ["Lo personal se aprende en uso", "El preentrenamiento en simulación permite usar los agentes desde el primer día. La actualización en vivo los ajusta: el bandido aprende el tono y la tabla Q los horarios.", "c-adap", 10],
    ["Las reglas duras van en la máscara", `Clases, horas ocupadas y el máximo de avisos no se aprenden: se imponen. En las 4 800 semanas evaluadas el máximo fue ${maxAv.toLocaleString("es-BO", {maximumFractionDigits: 1})} avisos por día, nunca más de 6.`, "c-masc", 9],
    ["La minería alimenta al refuerzo", "K-means define el tipo de día que entra al estado. El sentimiento ajusta el ánimo. Isolation Forest y Holt leen el historial. El refuerzo decide y la minería describe.", null, 5],
    ["Límites honestos", "Las personas de entrenamiento y evaluación son simuladas, igual que el historial de la fase 12. La validación real empieza con el uso diario, que guarda cada respuesta para reentrenar.", null, 12]];
  $("#concl").innerHTML = c.map(([t, x, id, f], i) => { const im = id ? null : img(f);
    return `<div class="tarjeta alzar concl" data-f="${f}"><div class="fila entre"><div class="numero" style="font-size:1.6rem;opacity:.35">${String(i + 1).padStart(2, "0")}</div><span class="chip">Fase ${String(f).padStart(2, "0")}</span></div><h3>${t}</h3><p class="mini">${x}</p>
      ${id ? `<div class="graf" id="${id}" style="height:170px"></div>` : im ? `<img class="concl-img" src="/salidas/fase_${String(f).padStart(2, "0")}/img/${im.i.archivo}" alt="">` : ""}</div>`; }).join("");
  $$(".concl").forEach(el => el.onclick = e => { if (e.target.closest(".graf")) return; const f = fx(+el.dataset.f); if (!f) return;
    P.imgs = f.imagenes.map(i => ({...i, src: `/salidas/fase_${String(f.numero).padStart(2, "0")}/img/${i.archivo}`})); abrirLB(Math.max(0, f.imagenes.findIndex(i => i.principal))); });
  const col = x => ({qlearning: "#7A1F3D", sarsa: "#1F2A44", esarsa: "#9B86C9", dynaq: "#C9A96E"}[x] || "#B9B0A8");
  if (R.qlearning && R.reglas) B.grafico("c-reglas", {grid: {left: 40, right: 10, top: 24, bottom: 22}, legend: {top: 0, textStyle: {color: B.css("--suave"), fontSize: 10}},
    xAxis: {type: "category", data: ["Retorno", "Más tarde ×5"], ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [["qlearning", "#7A1F3D"], ["reglas", "#B9A89E"]].map(([k, cc]) => ({name: NOMBRE[k], type: "bar", data: [+(+R[k].retorno).toFixed(1), +(+R[k].mas_tarde * 5).toFixed(1)], itemStyle: {color: cc, borderRadius: 8}, label: {show: true, position: "top", fontSize: 10, color: B.css("--suave")}}))});
  const rl = ["qlearning", "sarsa", "esarsa", "dynaq"].filter(k => R[k]);
  B.grafico("c-td", {grid: {left: 40, right: 10, top: 10, bottom: 34}, xAxis: {type: "category", data: rl.map(k => NOMBRE[k]), axisLabel: {fontSize: 9, color: B.css("--suave"), interval: 0, rotate: 12}}, yAxis: {type: "value", scale: true, ...B.ejes()},
    series: [{type: "bar", data: rl.map(k => ({value: +(+R[k].retorno).toFixed(2), itemStyle: {color: col(k), borderRadius: 8}})), label: {show: true, position: "top", fontSize: 10, color: B.css("--suave")}},
      {type: "custom", renderItem: (pa, api) => { const x = api.coord([api.value(0), 0])[0], a = api.coord([0, api.value(1)])[1], b = api.coord([0, api.value(2)])[1];
        return {type: "group", children: [{type: "line", shape: {x1: x, y1: a, x2: x, y2: b}, style: {stroke: B.css("--texto"), lineWidth: 2}}]}; }, data: rl.map((k, i) => [i, +R[k].ic_bajo, +R[k].ic_alto]), z: 5}]});
  const vs = [...new Set(ad.filas.map(x => x.variante))];
  B.grafico("c-adap", {grid: {left: 34, right: 10, top: 24, bottom: 22}, legend: {top: 0, textStyle: {color: B.css("--suave"), fontSize: 9}, itemWidth: 12}, xAxis: {type: "category", data: [...new Set(ad.filas.map(x => x.semana))], ...B.ejes()}, yAxis: {type: "value", scale: true, ...B.ejes()},
    series: vs.map((v, i) => ({name: v.replace(" preentrenado", " pre").replace(" desde cero", " cero"), type: "line", smooth: true, symbol: "none", data: ad.filas.filter(x => x.variante === v).map(x => +(+x.retorno).toFixed(1)), lineStyle: {width: 2, color: ["#7A1F3D", "#1F2A44", "#C9A96E", "#B9A89E"][i]}, itemStyle: {color: ["#7A1F3D", "#1F2A44", "#C9A96E", "#B9A89E"][i]}}))});
  const hist = {}; ev.forEach(r => { const k = Math.floor(+r.avisos_dia); hist[k] = (hist[k] || 0) + 1; });
  B.grafico("c-masc", {grid: {left: 40, right: 10, top: 10, bottom: 34}, xAxis: {type: "category", data: [0, 1, 2, 3, 4, 5, 6, 7], name: "avisos por día", nameLocation: "center", nameGap: 22, ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{type: "bar", data: [0, 1, 2, 3, 4, 5, 6, 7].map(k => ({value: hist[k] || 0, itemStyle: {color: k > 6 ? "#C0506A" : "#7FA88B", borderRadius: 6}})), markLine: {silent: true, symbol: "none", data: [{xAxis: 6.5}], label: {formatter: "límite"}, lineStyle: {color: "#C0506A", type: "dashed"}}}]});
  $("#hallazgos").innerHTML = P.fases.map(f => `<div><b>${f.codigo} ${B.html(f.nombre)}</b><ul class="mini" style="margin:6px 0 0;padding-left:18px">${f.hallazgos.map(h => `<li>${B.html(h)}</li>`).join("")}</ul></div>`).join("");
  porQue(0); matriz(ev);
}
function porQue(k) {
  $$("[data-pq]").forEach(c => { c.classList.toggle("on", +c.dataset.pq === k); c.onclick = () => porQue(+c.dataset.pq); });
  const r = (P.res || []).filter(x => ["qlearning", "sarsa", "esarsa", "dynaq"].includes(x.politica)), col = x => ({qlearning: "#7A1F3D", sarsa: "#1F2A44", esarsa: "#9B86C9", dynaq: "#C9A96E"}[x]);
  const g = (P.reg.coach || {}).algoritmo || "qlearning", ev = DEMO._ev || [];
  if (k === 0) {
    const o = [...r].sort((a, b) => +b.retorno - +a.retorno);
    B.grafico("g-porque", {grid: {left: 120, right: 40, top: 10, bottom: 30}, xAxis: {type: "value", scale: true, ...B.ejes()}, yAxis: {type: "category", inverse: true, data: o.map(x => NOMBRE[x.politica]), ...B.ejes()},
      series: [{type: "bar", data: o.map(x => ({value: +(+x.retorno).toFixed(2), itemStyle: {color: col(x.politica), borderRadius: 10}})), label: {show: true, position: "right", color: B.css("--suave")}}]});
    $("#porque-txt").innerHTML = `<h3>Primero, el retorno</h3><p>Es la suma de recompensas y castigos de una semana, promediada sobre 300 personas que el agente nunca vio. <b>${NOMBRE[o[0].politica]}</b> queda arriba, pero las diferencias entre los cuatro son de décimas. Con eso solo no basta.</p>`;
  } else if (k === 1) {
    const filas = r.filter(x => x.politica !== g).map(x => { const pr = DEMO.pares(ev, g, x.politica), d = pr.map(([b, a]) => a - b); return {pol: x.politica, p: DEMO.wilcoxon(d), mu: d.reduce((s, v) => s + v, 0) / d.length}; });
    B.grafico("g-porque", {grid: {left: 120, right: 50, top: 10, bottom: 40}, xAxis: {type: "log", min: 1e-6, max: 1, name: "valor p", nameLocation: "center", nameGap: 26, ...B.ejes()}, yAxis: {type: "category", data: filas.map(f => `${NOMBRE[g]} vs ${NOMBRE[f.pol]}`), axisLabel: {fontSize: 10, color: B.css("--suave")}},
      series: [{type: "bar", data: filas.map(f => ({value: Math.max(1e-6, f.p), itemStyle: {color: f.p < .05 ? "#2E6B5E" : "#C0506A", borderRadius: 8}})), label: {show: true, position: "right", formatter: p => filas[p.dataIndex].p < 1e-3 ? filas[p.dataIndex].p.toExponential(1) : filas[p.dataIndex].p.toFixed(3)},
        markLine: {silent: true, symbol: "none", data: [{xAxis: .05}], label: {formatter: "0.05"}, lineStyle: {color: B.css("--suave"), type: "dashed"}}}]});
    $("#porque-txt").innerHTML = `<h3>Después, ¿la diferencia es real?</h3><p>Wilcoxon pareado: misma persona, dos políticas. Verde es significativo, borgoña no. ${filas.map(f => `Frente a ${NOMBRE[f.pol]}: ${f.mu >= 0 ? "+" : ""}${f.mu.toFixed(2)} puntos, ${f.p < .05 ? "<b>sí</b> significativo" : "<b>no</b> significativo"}.`).join(" ")}</p>`;
  } else {
    B.grafico("g-porque", {grid: {left: 50, right: 20, top: 20, bottom: 40}, xAxis: {type: "value", name: "Más tarde por semana", nameLocation: "center", nameGap: 26, scale: true, ...B.ejes()}, yAxis: {type: "value", name: "retorno", scale: true, ...B.ejes()},
      series: [{type: "scatter", symbolSize: 30, data: r.map(x => [+(+x.mas_tarde).toFixed(2), +(+x.retorno).toFixed(2), NOMBRE[x.politica]]), itemStyle: {color: p => col(r[p.dataIndex].politica), opacity: .9},
        label: {show: true, position: "top", formatter: p => p.data[2], color: B.css("--suave")}}]});
    $("#porque-txt").innerHTML = `<h3>Si empatan, gana el que molesta menos</h3><p>La regla se escribió antes de ver resultados: cuando la diferencia de retorno no es significativa, se elige la política con menos Más tarde, porque es el castigo que más cansa a la persona. Abajo a la izquierda es mejor: menos molestia con buen retorno. Por eso <b>${NOMBRE[g]}</b> es el coach de Bloom.</p>`;
  }
  B.entra("#porque-txt > *", {y: 12, opacity: 0, stagger: .08, duration: .4});
}
function matriz(ev) {
  const pol = ["qlearning", "sarsa", "esarsa", "dynaq", "reglas", "reglas_ts", "aleatorio"].filter(p => ev.some(r => r.politica === p));
  const dat = [];
  pol.forEach((a, i) => pol.forEach((b, j) => { if (i === j) return; const d = DEMO.pares(ev, a, b).map(([y, x]) => x - y); const p = DEMO.wilcoxon(d), mu = d.reduce((s, v) => s + v, 0) / d.length;
    dat.push({value: [j, i, p < .05 ? (mu > 0 ? 2 : 0) : 1], p, mu}); }));
  const ch = B.grafico("g-matriz", {grid: {left: 120, right: 10, top: 10, bottom: 70}, tooltip: {formatter: q => `${NOMBRE[pol[q.value[1]]]} vs ${NOMBRE[pol[q.value[0]]]}<br>diferencia ${q.data.mu.toFixed(2)}<br>p = ${q.data.p < 1e-3 ? q.data.p.toExponential(1) : q.data.p.toFixed(3)}`},
    xAxis: {type: "category", data: pol.map(p => NOMBRE[p]), axisLabel: {rotate: 30, fontSize: 10, color: B.css("--suave")}}, yAxis: {type: "category", data: pol.map(p => NOMBRE[p]), axisLabel: {fontSize: 10, color: B.css("--suave")}},
    visualMap: {show: false, min: 0, max: 2, inRange: {color: ["#E8B4C3", "#EFE7E9", "#7FA88B"]}},
    series: [{type: "heatmap", data: dat, label: {show: true, fontSize: 9, formatter: q => q.data.p < 1e-3 ? "<0.001" : q.data.p.toFixed(2)}, itemStyle: {borderColor: "#fff", borderWidth: 2}}]});
  ch.off("click"); ch.on("click", q => { $("#cmp-a").value = pol[q.value[1]]; $("#cmp-b").value = pol[q.value[0]]; comparar(ev); });
  const ops = pol.map(p => `<option value="${p}">${NOMBRE[p]}</option>`).join("");
  $("#cmp-a").innerHTML = ops; $("#cmp-b").innerHTML = ops; $("#cmp-a").value = "qlearning"; $("#cmp-b").value = "esarsa";
  $("#cmp-a").onchange = $("#cmp-b").onchange = () => comparar(ev); comparar(ev);
}
function comparar(ev) {
  const a = $("#cmp-a").value, b = $("#cmp-b").value; if (a === b) return;
  const d = DEMO.pares(ev, a, b).map(([y, x]) => x - y), n = d.length, mu = d.reduce((s, v) => s + v, 0) / n, sd = Math.sqrt(d.reduce((s, v) => s + (v - mu) ** 2, 0) / (n - 1)), p = DEMO.wilcoxon(d);
  $("#cmp-kpis").innerHTML = [["Diferencia media", (mu >= 0 ? "+" : "") + mu.toFixed(2)], ["d de Cohen", (mu / sd).toFixed(2)], ["p Wilcoxon", p < 1e-3 ? p.toExponential(1) : p.toFixed(3)], ["Gana " + NOMBRE[a], Math.round(d.filter(x => x > 0).length / n * 100) + " %"]]
    .map(([x, y]) => `<div class="dk"><div class="etiqueta">${x}</div><div class="dv">${y}</div></div>`).join("");
  const lo = Math.floor(Math.min(...d)), hi = Math.ceil(Math.max(...d)), w = Math.max(1, Math.ceil((hi - lo) / 24)), bins = [];
  for (let x = lo; x < hi; x += w) bins.push([x, d.filter(v => v >= x && v < x + w).length]);
  B.grafico("g-cmp", {grid: {left: 40, right: 10, top: 20, bottom: 40}, title: {text: `${NOMBRE[a]} menos ${NOMBRE[b]}, por persona`, textStyle: {fontSize: 12, color: B.css("--suave")}},
    xAxis: {type: "category", data: bins.map(x => x[0]), name: "diferencia de retorno", nameLocation: "center", nameGap: 26, ...B.ejes()}, yAxis: {type: "value", ...B.ejes()},
    series: [{type: "bar", data: bins.map(([x, c]) => ({value: c, itemStyle: {color: x + w / 2 >= 0 ? "#7A1F3D" : "#8FA7C6", borderRadius: [6, 6, 0, 0]}}))}]});
}

/* ---------- bitacora ---------- */
async function bitacora() {
  const r = await B.api("/api/proceso/bitacora"); P.bit = r.filas;
  const tipos = [...new Set(P.bit.map(x => x.tipo))];
  $("#bit-kpis").innerHTML = [["Filas", P.bit.length], ["Métricas", P.bit.filter(x => x.tipo === "metrica").length], ["Imágenes", P.bit.filter(x => x.tipo === "imagen").length], ["Archivos", P.bit.filter(x => x.tipo === "salida").length]]
    .map(([a, b]) => `<div class="tarjeta alzar"><div class="etiqueta">${a}</div><div class="numero">${b}</div></div>`).join("");
  $("#bit-fase").innerHTML = `<option value="">Todas las fases</option>` + [...new Set(P.bit.map(x => x.fase))].map(f => `<option>${f}</option>`).join("");
  $("#bit-tipos").innerHTML = tipos.map(t => `<span class="chip on" data-bt="${t}">${t}</span>`).join("");
  $$("[data-bt]").forEach(c => c.onclick = () => { c.classList.toggle("on"); pintarBit(); });
  $("#bit-buscar").oninput = pintarBit; $("#bit-fase").onchange = pintarBit; pintarBit();
}
function pintarBit() {
  const q = $("#bit-buscar").value.toLowerCase(), f = $("#bit-fase").value, ts = new Set($$("[data-bt].on").map(c => c.dataset.bt));
  const fil = P.bit.filter(x => (!f || x.fase === f) && ts.has(x.tipo) && (!q || Object.values(x).join(" ").toLowerCase().includes(q)));
  $("#bit-tabla").innerHTML = `<tr><th>Fase</th><th>Tipo</th><th>Acción</th><th>Detalle</th><th>Métrica</th><th>Valor</th><th>s</th></tr>` +
    fil.slice(0, 400).map(x => `<tr><td><b>${x.fase}</b></td><td><span class="tipo-chip tipo-${x.tipo}">${x.tipo}</span></td><td>${B.html(x.accion)}</td><td class="mini suave">${B.html(x.detalle || x.interpretacion)}</td>
      <td class="mini">${B.html(x.metrica)}</td><td>${B.html(x.valor)}</td><td class="mini suave">${x.segundos}</td></tr>`).join("");
}
cargar();
