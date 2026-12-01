/* Bloom · demostraciones en vivo de cada fase del pipeline.
   Cada demo arma una lista de pasos con datos reales de la corrida y un reproductor los recorre:
   reproducir, pausar, paso a paso, velocidad y barra para saltar. Nada se inventa: lo que no se
   calcula aqui mismo se lee de los CSV y JSON que dejo cada fase. */
(() => {
const D = window.DEMO = {};
const $ = s => document.querySelector(s);
const csv = async (n, f) => (await B.api(`/api/proceso/csv/${n}/${f}`)).filas;
const json = async (n, f) => fetch(`/api/proceso/datos/${n}/${f}`).then(r => r.json());
const f2 = (x, d = 2) => (+x).toLocaleString("es-BO", {maximumFractionDigits: d, minimumFractionDigits: 0});
const COLA = {qlearning: "#7A1F3D", sarsa: "#1F2A44", esarsa: "#9B86C9", dynaq: "#C9A96E", reglas: "#B9A89E", reglas_ts: "#8FA7C6", aleatorio: "#D98BA3", silencio: "#8FB39A"};
const NOM = {qlearning: "Q-learning", sarsa: "SARSA", esarsa: "Expected SARSA", dynaq: "Dyna-Q", reglas: "Reglas fijas", reglas_ts: "Reglas con bandido", aleatorio: "Azar", silencio: "Silencio"};
const CAT = {universidad: "#7A1F3D", pasantia: "#1F2A44", trabajo: "#8B6B4E", ingles: "#9B86C9", cachorros: "#D98BA3", cuidado: "#C9A96E", transporte: "#8FA7C6",
  comida: "#8FB39A", iglesia: "#A0789A", evento: "#E07A5F", estudio: "#B04A6E", repaso: "#E07A5F", gym: "#2E4A7A", hogar: "#A57E5C", preparacion: "#C9A96E", ocio: "#9B86C9", salud: "#2E4A7A"};
const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
const DIASU = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO"];
const mn = h => { const [a, b] = String(h).split(":"); return +a * 60 + +(b || 0); };
const rnd = s => () => { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296; };
const g = (id, op, reemplazo) => { const el = document.getElementById(id); if (!el) return null; let c = echarts.getInstanceByDom(el);
  if (!c) { c = echarts.init(el); B.graficos[id] = c; c.setOption(Object.assign({color: B.colores(), textStyle: {fontFamily: "DM Sans", color: B.css("--texto")}, animationDurationUpdate: 450}, op)); }
  else c.setOption(op, reemplazo ? {replaceMerge: ["series", "xAxis", "yAxis", "title", "legend"]} : undefined); return c; };
const ejes = () => B.ejes();

/* ---------------- semana horizontal (fase 1 y 11) ---------------- */
function semanaH(cont, bloques, {h0 = 5, h1 = 23, nuevo = null, extra = ""} = {}) {
  const W = h1 - h0;
  let h = `<div class="sh"><div></div><div class="sh-horas">${Array.from({length: W + 1}, (_, i) => `<span style="left:${i / W * 100}%">${h0 + i}</span>`).join("")}</div>`;
  for (let d = 0; d < 7; d++) {
    h += `<div class="sh-dia">${DIAS[d].slice(0, 3)}</div><div class="sh-fila">` + bloques.filter(b => b.dia === d).map(b => {
      const l = (mn(b.ini) - h0 * 60) / (W * 60) * 100, w = Math.max(.6, (mn(b.fin) - mn(b.ini)) / (W * 60) * 100);
      return `<div class="sh-b ${b === nuevo ? "nuevo" : ""} ${b.tipo === "paralelo" ? "par" : ""} ${b.clase || ""}" style="left:${l}%;width:${w}%;background:${b.color || CAT[b.categoria] || "#aaa"}" title="${B.html(b.titulo)} ${b.ini} a ${b.fin}">${w > 5 ? B.html(b.titulo) : ""}</div>`;
    }).join("") + `</div>`;
  }
  cont.innerHTML = h + `</div>${extra}`;
  if (nuevo) B.entra(cont.querySelector(".sh-b.nuevo"), {scale: .3, opacity: 0, duration: .45, ease: "back.out(2.4)"});
}

/* ---------------- grilla clasica de horario: horas a la izquierda ---------------- */
D.grilla = (cont, sesiones, {fijos = [], h0 = 7, h1 = 22, choque = null, alto = 26, dias = DIASU, colorDe = null, clic = null} = {}) => {
  const paleta = ["#7A1F3D", "#1F2A44", "#5B4C9A", "#8B6B4E", "#2E6B5E", "#B04A6E", "#2E4A7A", "#A0789A"];
  const siglas = [...new Set(sesiones.map(s => s.sigla))];
  const col = s => colorDe ? colorDe(s) : paleta[siglas.indexOf(s.sigla) % paleta.length];
  let h = `<div class="gh" style="grid-template-columns:54px repeat(${dias.length},1fr)"><div></div>${dias.map(d => `<div class="gh-cab">${d[0] + d.slice(1).toLowerCase().replace("miercoles", "miércoles").replace("sabado", "sábado")}</div>`).join("")}`;
  h += `<div class="gh-horas" style="height:${(h1 - h0) * alto * 2}px">${Array.from({length: h1 - h0}, (_, i) => `<div style="top:${i * alto * 2}px">${String(h0 + i).padStart(2, "0")}:00</div>`).join("")}</div>`;
  dias.forEach(d => {
    h += `<div class="gh-col" style="height:${(h1 - h0) * alto * 2}px;background-size:100% ${alto * 2}px">`;
    fijos.filter(f => f.dias.includes(d)).forEach(f => { const t = (mn(f.ini) - h0 * 60) / 60 * alto * 2, a = (mn(f.fin) - mn(f.ini)) / 60 * alto * 2;
      h += `<div class="gh-fijo" style="top:${t}px;height:${a}px" title="${B.html(f.nombre)} ${f.ini} a ${f.fin}"><span>${B.html(f.nombre.split(",")[0])}</span></div>`; });
    sesiones.filter(s => s.dia === d).forEach((s, k) => { const t = (mn(s.ini) - h0 * 60) / 60 * alto * 2, a = (mn(s.fin) - mn(s.ini)) / 60 * alto * 2 - 3;
      h += `<div class="gh-clase ${s.nuevo ? "nuevo" : ""} ${choque && choque(s) ? "choca" : ""}" data-s="${s.sigla}" data-p="${s.paralelo}" style="top:${t}px;height:${a}px;background:${col(s)}">
        <div class="gh-sig">${s.sigla} <span class="gh-par">${s.paralelo}</span></div>${a > 40 ? `<div class="gh-mat">${B.html(s.materia || "")}</div>` : ""}
        ${a > 58 ? `<div class="gh-aula">${B.ico ? "" : ""}${B.html(s.aula || "aula por confirmar")}</div>` : ""}${s.extra ? `<div class="gh-extra">sesión extra</div>` : ""}
        <div class="gh-hora">${s.ini}–${s.fin}</div></div>`; });
    h += `</div>`;
  });
  cont.innerHTML = h + `</div>`;
  if (clic) cont.querySelectorAll(".gh-clase").forEach(e => e.onclick = () => clic(e.dataset.s, e.dataset.p));
  const nv = cont.querySelectorAll(".gh-clase.nuevo"); if (nv.length) B.entra(nv, {scale: .4, opacity: 0, duration: .5, ease: "back.out(2)"});
};

/* ---------------- lectura del PDF (fase 2 y subida en el area academica) ---------------- */
const TIPOC = {titulo: "#C9A96E", encabezado: "#B9B0A8", semestre: "#8FA7C6", materia: "#7A1F3D", paralelo: "#5B4C9A", horario: "#2E6B5E", aula: "#8B6B4E", ignorado: "#ccc"};
const TIPON = {titulo: "Título", encabezado: "Encabezado", semestre: "Semestre", materia: "Materia", paralelo: "Paralelo y docente", horario: "Sesión extra", aula: "Aula en dos renglones", ignorado: "Ignorado"};
D.lecturaPreparar = (cont, tr) => {
  const pg = tr.paginas[0], R = tr.renglones.filter(r => r.pagina === 0);
  const fondo = Math.min(pg.alto, Math.max(...R.map(r => r.bottom)) + 24), xa = Math.max(0, Math.min(...R.map(r => r.x0)) - 12), xb = Math.min(pg.ancho, Math.max(...R.map(r => r.x1)) + 12), ancho = xb - xa;
  cont.innerHTML = `<div class="lec"><div class="lec-pdf"><div class="lec-hoja" style="aspect-ratio:${ancho}/${fondo}"><img src="${pg.png}" style="width:${pg.ancho / ancho * 100}%;margin-left:${-xa / ancho * 100}%;max-width:none">
      ${R.map((r, k) => `<div class="lec-caja" data-k="${k}" style="left:${(r.x0 - xa) / ancho * 100 - .4}%;top:${(r.top - 2) / fondo * 100}%;width:${(r.x1 - r.x0) / ancho * 100 + .8}%;height:${(r.bottom - r.top + 4) / fondo * 100}%"></div>`).join("")}
      <div class="lec-rayo"></div></div></div>
    <div class="lec-lado"><div class="etiqueta">Texto crudo del renglón</div><div class="lec-crudo"></div><div class="lec-tipo"></div>
      <div class="etiqueta" style="margin-top:12px">Lo que entiende Bloom</div><div class="lec-reg"></div></div></div>`;
  return {n: R.length, R, fondo, pg};
};
D.lecturaPintar = (cont, st, i) => {
  const {R, fondo} = st, r = R[i];
  cont.querySelectorAll(".lec-caja").forEach((c, k) => { c.className = "lec-caja" + (k < i ? " leida" : k === i ? " actual" : "");
    c.style.borderColor = k <= i ? TIPOC[R[k].tipo] : "transparent"; c.style.background = k === i ? TIPOC[r.tipo] + "33" : k < i ? TIPOC[R[k].tipo] + "14" : "transparent"; });
  const rayo = cont.querySelector(".lec-rayo"); gsap.to(rayo, {top: ((r.top + r.bottom) / 2 / fondo * 100) + "%", duration: .45, ease: "power2.out"});
  const cr = cont.querySelector(".lec-crudo"); cr.textContent = "";
  const txt = r.texto; let k = 0; clearInterval(cr._t); cr._t = setInterval(() => { k += Math.max(1, Math.ceil(txt.length / 30)); cr.textContent = txt.slice(0, k); if (k >= txt.length) clearInterval(cr._t); }, 18);
  const det = [...new Set((r.detalle || "").split("; "))].join("; ");
  cont.querySelector(".lec-tipo").innerHTML = `<span class="chip on" style="background:${TIPOC[r.tipo]};border-color:${TIPOC[r.tipo]};color:#fff">${TIPON[r.tipo]}</span> <span class="mini">${B.html(det)}</span>`;
  // registro estructurado hasta este renglon
  const mats = []; let m = null, p = null;
  R.slice(0, i + 1).forEach(x => {
    if (x.tipo === "materia") { const [sig, ...nom] = x.detalle.split(" "); m = {sig, nom: nom.join(" "), pars: []}; mats.push(m); }
    else if (x.tipo === "paralelo" && m) { p = {t: [...new Set(x.detalle.replace(m.sig + " ", "").split("; "))].join("; "), ses: []}; m.pars.push(p); }
    else if ((x.tipo === "horario" || x.tipo === "aula") && p) p.ses.push(x.detalle.replace(/^otra sesion de \S+ \S+: /, "+ "));
  });
  cont.querySelector(".lec-reg").innerHTML = mats.map((mm, a) => `<div class="lec-mat ${a === mats.length - 1 ? "ult" : ""}"><b>${mm.sig}</b> ${B.html(mm.nom)}${mm.pars.map(pp => `<div class="lec-par">${B.html(pp.t)}${pp.ses.map(s => `<div class="mini suave">${B.html(s)}</div>`).join("")}</div>`).join("")}</div>`).join("") || "<span class='mini suave'>Aún no hay materias.</span>";
  const reg = cont.querySelector(".lec-reg"); reg.scrollTop = reg.scrollHeight;
  const nm = mats.length, np = mats.reduce((a, x) => a + x.pars.length, 0);
  return {nm, np};
};

/* ---------------- reproductor ---------------- */
let actual = null;
D.parar = () => { if (actual) { clearTimeout(actual.t); actual.vivo = false; } actual = null; };
D.montar = async (cont, n, alTerminar) => {
  D.parar();
  const def = FASES[n];
  if (!def) { cont.innerHTML = "<p class='suave'>Esta fase no tiene demostración.</p>"; return; }
  cont.innerHTML = `<div class="demo">
    <div class="demo-cab"><div><div class="etiqueta">Demostración en vivo · fase ${String(n).padStart(2, "0")}</div><h3 style="margin:.2rem 0">${def.titulo}</h3><p class="mini suave" style="margin:0">${def.sub}</p></div>
      <div class="fila"><span class="chip ${D.tour ? "on" : ""}" id="d-tour" title="Al terminar pasa sola a la fase siguiente">Recorrer todas las fases</span></div></div>
    <div class="demo-cuerpo"><div class="demo-escena" id="d-escena"><div class="cargando">Preparando datos reales de la corrida...</div></div>
      <div class="demo-lado"><div class="demo-ahora"><div class="etiqueta">Paso <span id="d-num">1</span></div><div id="d-narra"></div></div>
        <div class="demo-kpis" id="d-kpis"></div>
        <div class="demo-codigo"><div class="etiqueta">${def.archivo || "Python"}</div><pre id="d-cod">${def.codigo.map((l, i) => `<div class="ln" data-l="${i}">${B.html(l) || " "}</div>`).join("")}</pre></div></div></div>
    <div class="demo-barra"><button class="icono-btn" id="d-ini" title="Reiniciar">⏮</button><button class="icono-btn" id="d-ant" title="Paso anterior">◀</button>
      <button class="btn d-play" id="d-play">▶ Reproducir</button><button class="icono-btn" id="d-sig" title="Paso siguiente">▶</button>
      <input type="range" id="d-rango" min="0" max="0" value="0"><span class="mini suave" id="d-cuenta"></span>
      <select id="d-vel" class="peq-sel" title="Velocidad"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option><option value="4">4×</option></select></div></div>`;
  $("#d-tour").onclick = () => { D.tour = !D.tour; $("#d-tour").classList.toggle("on", D.tour); };
  const esc = $("#d-escena");
  let st;
  try { st = await def.preparar(esc); } catch (e) { esc.innerHTML = `<p class="alerta">No se pudo preparar la demo: ${B.html(e.message)}</p>`; return; }
  const R = actual = {i: 0, n: st.n, vivo: false, t: null};
  $("#d-rango").max = st.n - 1;
  const ir = (i, auto) => {
    R.i = Math.max(0, Math.min(st.n - 1, i));
    let out;
    try { out = st.pintar(R.i, auto) || {}; } catch (e) { console.error(e); out = {narra: "Error en este paso: " + e.message}; }
    $("#d-num").textContent = `${R.i + 1} de ${st.n}`; $("#d-rango").value = R.i; $("#d-cuenta").textContent = `${R.i + 1} / ${st.n}`;
    $("#d-narra").innerHTML = out.narra || "";
    $("#d-kpis").innerHTML = (out.kpis || []).map(([a, b, c]) => `<div class="dk"><div class="etiqueta">${a}</div><div class="dv" ${c ? `style="color:${c}"` : ""}>${b}</div></div>`).join("");
    const ls = [].concat(out.linea ?? []);
    document.querySelectorAll("#d-cod .ln").forEach(l => l.classList.toggle("on", ls.includes(+l.dataset.l)));
    const on = document.querySelector("#d-cod .ln.on"); if (on) on.parentElement.scrollTop = on.offsetTop - 60;
  };
  const tic = () => {
    if (!R.vivo || actual !== R) return;
    if (R.i >= st.n - 1) { R.vivo = false; $("#d-play").innerHTML = "↺ Otra vez"; if (D.tour && alTerminar) R.t = setTimeout(() => actual === R && alTerminar(), 1800); return; }
    ir(R.i + 1, true);
    R.t = setTimeout(tic, (st.ms ? st.ms(R.i) : def.ms || 900) / +$("#d-vel").value);
  };
  const play = v => { R.vivo = v; $("#d-play").innerHTML = v ? "⏸ Pausar" : "▶ Reproducir"; clearTimeout(R.t); if (v) { if (R.i >= st.n - 1) ir(0); R.t = setTimeout(tic, 500); } };
  $("#d-play").onclick = () => play(!R.vivo);
  $("#d-ini").onclick = () => { play(false); ir(0); };
  $("#d-ant").onclick = () => { play(false); ir(R.i - 1); };
  $("#d-sig").onclick = () => { play(false); ir(R.i + 1); };
  $("#d-rango").oninput = e => { play(false); ir(+e.target.value); };
  ir(0);
  if (D.tour) play(true);
  D.teclas = e => { if (actual !== R || ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) return;
    if (e.code === "Space" && document.querySelector(".demo")?.getBoundingClientRect().top < innerHeight) { e.preventDefault(); play(!R.vivo); }
    if (e.key === "ArrowRight" && !document.querySelector(".lightbox.on")) $("#d-sig").click(); if (e.key === "ArrowLeft" && !document.querySelector(".lightbox.on")) $("#d-ant").click(); };
};
addEventListener("keydown", e => D.teclas && D.teclas(e));

/* ================= las doce fases ================= */
const FASES = {};

FASES[1] = {titulo: "La semana real se arma bloque por bloque", sub: "Se leen los bloques fijos del perfil y se calcula cuánta capacidad libre queda en cada hora.", archivo: "fase_01_perfil_y_rutina.py", ms: 380,
  codigo: ["perfil = cargar_perfil(con_pasantia=True)", "for dia in DIAS:", "    for b in perfil['semana'][dia]:", "        bloques.append(dict(dia=dia, ini=b['ini'], fin=b['fin'],", "                            titulo=b['act'], categoria=b['categoria']))", "        if b['tipo'] == 'ocupado': ocupadas += horas(b)", "caps = capacidades(perfil)   # 2 libre, 1 micro, 0 ocupado", "guardar_csv(capacidad, 'capacidad_horaria.csv')"],
  async preparar(esc) {
    const fil = (await csv(1, "bloques_fijos.csv")).filter(b => b.escenario === "con_pasantia").map(b => ({...b, dia: +b.dia}));
    fil.sort((a, b) => a.dia - b.dia || mn(a.ini) - mn(b.ini));
    const cap = (await csv(1, "capacidad_horaria.csv")).filter(c => c.escenario === "con_pasantia");
    esc.innerHTML = `<div id="d1"></div><div class="mini suave" id="d1b" style="margin-top:10px"></div>`;
    return {n: fil.length + 1, pintar(i) {
      if (i === fil.length) {
        const dn = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"];
        const libres = dn.map(d => cap.filter(c => c.dia === d && +c.capacidad === 2).length);
        semanaH($("#d1"), fil.map(b => ({...b, clase: "tenue"})), {extra: ""});
        const filas = document.querySelectorAll("#d1 .sh-fila");
        dn.forEach((d, k) => cap.filter(c => c.dia === d && +c.capacidad > 0).forEach(c => filas[k].insertAdjacentHTML("beforeend",
          `<div class="sh-cap c${c.capacidad}" style="left:${(+c.hora - 5) / 18 * 100}%;width:${100 / 18}%"></div>`)));
        B.entra("#d1 .sh-cap", {opacity: 0, scale: .5, stagger: {amount: .8}, duration: .4});
        $("#d1b").innerHTML = `<span class="cap-ley c2"></span> hora libre completa <span class="cap-ley c1"></span> micro ventana`;
        return {narra: `Con la semana armada se mide la <b>capacidad por hora</b>: verde es una hora libre completa y dorado una micro ventana. De lunes a jueves quedan ${libres.slice(0, 4).join(", ")} horas libres completas. Ahí tendrá que encajar todo lo flexible.`,
          kpis: [["Horas libres por día", libres.join(" · ")], ["Más libre", DIAS[libres.indexOf(Math.max(...libres))]], ["Más cargado", DIAS[libres.indexOf(Math.min(...libres))]]], linea: [6, 7]};
      }
      const ya = fil.slice(0, i + 1), b = fil[i];
      semanaH($("#d1"), ya, {nuevo: ya[i]});
      const h = x => (mn(x.fin) - mn(x.ini)) / 60;
      const ocup = ya.filter(x => x.tipo === "ocupado").reduce((a, x) => a + h(x), 0), rut = ya.filter(x => x.tipo === "rutina").reduce((a, x) => a + h(x), 0);
      return {narra: `<b>${DIAS[b.dia]} ${b.ini} a ${b.fin}</b> · ${B.html(b.titulo)}<br><span class="mini suave">Categoría ${b.categoria}, tipo ${b.tipo}${b.negociable === "False" ? ", no negociable" : ""}.${b.tipo === "paralelo" ? " Va en paralelo: el inglés se escucha mientras se trabaja o viaja." : ""}</span>`,
        kpis: [["Bloques leídos", ya.length], ["Horas ocupadas", f2(ocup, 1)], ["Horas de rutina", f2(rut, 1)]], linea: b.tipo === "ocupado" ? [2, 5] : [2, 3, 4]};
    }};
  }};

FASES[2] = {titulo: "Así lee Bloom el PDF de horarios", sub: "Cada renglón se lee en el orden en que fue dibujado, se separan las capas superpuestas y se clasifica.", archivo: "bloom/academico/horarios.py", ms: 1300,
  codigo: ["for fila in agrupar_filas(segmentos(pagina)):", "    izq, hs = separar(texto)        # horarios con expresión regular", "    if RE_SEMESTRE.match(unido): semestre = ...", "    elif RE_MATERIA.match(unido):   # DAT-135 - CALCULO III", "        mat = dict(sigla, nombre, paralelos=[])", "    elif RE_PARALELO.match(unido):  # A  OSCAR BOBARIN FLORES", "        par = dict(paralelo, docente, horarios=[])", "    elif hs: par['horarios'] += hs  # sesión en otro renglón", "    elif sin horario: aula += unido # aula partida", "validar(datos)   # 2 sesiones de 2 h es lo común"],
  async preparar(esc) {
    const tr = await B.api("/api/proceso/demo/2"); if (!tr.ok) throw new Error(tr.error || "sin PDF");
    const st = D.lecturaPreparar(esc, tr);
    const L = {titulo: [0], encabezado: [0], semestre: [2], materia: [3, 4], paralelo: [5, 6], horario: [1, 7], aula: [8], ignorado: [0]};
    return {n: st.n, pintar(i) {
      const r = st.R[i], {nm, np} = D.lecturaPintar(esc, st, i);
      const expl = {titulo: "Título del documento: dice de qué gestión es la oferta.", encabezado: "Encabezado de la universidad o de la tabla. Se descarta.", semestre: "Marca de semestre. Las materias que siguen se guardan con este semestre.",
        materia: "Sigla y nombre de la materia. Abre un registro nuevo.", paralelo: "Letra del paralelo con su docente y su horario.", horario: "Una sesión más del mismo paralelo. En el PDF este texto se dibuja encima de la fila siguiente, por eso se lee por capas.",
        aula: "El nombre del aula no cupo en un renglón y sigue en el de abajo.", ignorado: "Texto sin materia abierta. Se ignora."}[r.tipo];
      return {narra: `${expl}${i === st.n - 1 ? `<br><b>Lectura terminada.</b> Cada paralelo guarda dónde está en el PDF para poder mostrarlo como evidencia.` : ""}`,
        kpis: [["Renglones", `${i + 1} / ${st.n}`], ["Materias", nm], ["Paralelos", np]], linea: i === st.n - 1 ? [9] : L[r.tipo]};
    }};
  }};

FASES[3] = {titulo: "Búsqueda de combinaciones sin choques", sub: "Se prueban todas las formas de tomar las materias, se descartan los choques y se puntúa cada horario válido.", archivo: "bloom/academico/combinador.py", ms: 650,
  codigo: ["for combo in itertools.product(*paralelos):", "    for materia, paralelo in combo:", "        for sesion in paralelo['horarios']:", "            if choca(sesion, colocadas): descartar", "            colocadas.append(sesion)", "    horas_choque = solape(clases, pasantia_y_trabajo)", "    puntaje = -4*horas_choque - 2*dias_u - 3*viernes", "              - 2*horas_muertas + 6*docente_preferido", "ranking.sort(key=puntaje)"],
  async preparar(esc) {
    const tr = await B.api("/api/proceso/demo/3");
    const info = {}; tr.materias.forEach(m => m.paralelos.forEach(p => { info[m.sigla + p.paralelo] = {materia: m.nombre, docente: p.docente, horarios: p.horarios}; }));
    const pasos = []; tr.pasos.forEach((p, a) => p.eventos.forEach((e, b) => pasos.push([a, b])));
    esc.innerHTML = `<div class="d3"><div id="d3g"></div><div><div class="etiqueta">Ranking en construcción</div><div id="d3r" class="d3r"></div></div></div>`;
    const fijos = tr.fijos.filter(f => f.categoria !== "ingles");
    return {n: pasos.length, pintar(i) {
      const [a, b] = pasos[i], P = tr.pasos[a], ev = P.eventos.slice(0, b + 1), e = P.eventos[b];
      const ses = ev.filter(x => x.paso === "coloca").map((x, k, arr) => ({sigla: x.sigla, paralelo: x.paralelo, dia: x.dia, ini: x.ini, fin: x.fin, materia: info[x.sigla + x.paralelo]?.materia,
        aula: (info[x.sigla + x.paralelo]?.horarios.find(h => h.dias.includes(x.dia) && h.ini === x.ini) || {}).aula, nuevo: k === arr.length - 1 && e.paso === "coloca"}));
      if (e.paso === "choque") ses.push({sigla: e.b.split(" ")[0], paralelo: e.b.split(" ")[1], dia: e.dia, ini: e.ini, fin: e.fin, materia: "choca", nuevo: true, x: 1});
      const ch = s => fijos.some(f => f.dias.includes(s.dia) && mn(s.ini) < mn(f.fin) && mn(f.ini) < mn(s.fin));
      D.grilla($("#d3g"), ses, {fijos, h0: 7, h1: 21, alto: 13, choque: s => s.x || (e.paso === "valida" && ch(s))});
      const hechos = tr.pasos.slice(0, a + (e.paso === "valida" || e.paso === "choque" ? 1 : 0));
      const val = hechos.filter(x => x.puntaje != null).sort((x, y) => y.puntaje - x.puntaje);
      $("#d3r").innerHTML = hechos.map((x, k) => ({x, k})).sort((u, v) => (v.x.puntaje ?? -999) - (u.x.puntaje ?? -999)).map(({x, k}) => `<div class="d3c ${x.puntaje == null ? "mal" : ""} ${k === a ? "ult" : ""}">
        <span>${Object.entries(x.eleccion).map(([s, p]) => `${s} <b>${p}</b>`).join(" · ")}</span><b>${x.puntaje == null ? "choque" : x.puntaje_100}</b></div>`).join("");
      const elec = Object.entries(P.eleccion).map(([s, p]) => `${s} ${p}`).join(", ");
      let narra = "", linea = [1, 2, 4];
      if (e.paso === "coloca") narra = `Combinación ${a + 1}: <b>${elec}</b>.<br>Se coloca <b>${e.sigla} ${e.paralelo}</b> el ${e.dia.toLowerCase()} de ${e.ini} a ${e.fin}. No choca con lo que ya estaba.`;
      else if (e.paso === "choque") { narra = `<b>Choque</b>: ${e.b} cae encima de ${e.a} el ${e.dia.toLowerCase()} de ${e.ini} a ${e.fin}. La combinación se descarta sin seguir revisando.`; linea = [3]; }
      else if (e.paso === "choque_fijo") { narra = `<b>Choque con un compromiso que no se negocia</b>: ${e.a} contra ${e.b}. Se descarta.`; linea = [3]; }
      else { const d = P.desglose || {}; narra = `Combinación válida. Puntaje <b>${P.puntaje_100} de 100</b>.<br><span class="mini">${Object.entries(d).map(([k, v]) => `${k.replaceAll("_", " ")} ${v > 0 ? "+" : ""}${v}`).join(" · ")}</span><br><span class="mini suave">Las franjas grises son pasantía y trabajo. Las clases que caen encima restan puntos pero no se prohíben.</span>`; linea = [5, 6, 7]; }
      if (i === pasos.length - 1) { narra += `<br><b>Gana ${Object.entries(val[0].eleccion).map(([s, p]) => `${s} ${p}`).join(", ")}</b> con ${val[0].puntaje_100} puntos.`; linea = [8]; }
      return {narra, kpis: [["Probadas", `${a + 1} / ${tr.pasos.length}`], ["Válidas", val.length], ["Mejor", val[0] ? val[0].puntaje_100 + " / 100" : "aún no"]], linea};
    }};
  }};

FASES[4] = {titulo: "El mapa de prerrequisitos se recorre como un grafo", sub: "Se pinta lo aprobado, se revisa qué materias tienen todos sus prerrequisitos y se busca la cadena más larga.", archivo: "bloom/academico/malla.py", ms: 900,
  codigo: ["for m in malla:", "    if m in aprobadas: estado = 'aprobada'", "    elif m in en_curso: estado = 'cursando'", "    elif all(p in aprobadas for p in m.prerequisitos):", "        estado = 'disponible'", "    else: estado = 'bloqueada'", "profundidad = cadena_mas_larga(m)   # DFS con memoria", "recomendadas = ordenar(disponibles, por=profundidad)", "ruta = semestres_minimos(por_semestre=6)"],
  async preparar(esc) {
    const M = await csv(4, "estado_malla.csv"), ruta = await csv(4, "ruta_minima.csv"), rec = await csv(4, "recomendacion.csv");
    const pre = {}; M.forEach(m => (m.desbloquea || "").split(" ").filter(Boolean).forEach(t => (pre[t] ||= []).push(m.sigla)));
    const hecho = new Set(M.filter(m => m.estado === "aprobada" || m.estado === "en_curso").map(m => m.sigla));
    M.forEach(m => { if (m.estado === "bloqueada") { const f = (pre[m.sigla] || []).filter(x => !hecho.has(x)); m.est2 = f.length ? "bloqueada" : "disponible"; m.faltan = f.join(", "); } else m.est2 = m.estado; });
    M.forEach(m => m.sem = isNaN(parseInt(m.semestre)) ? 99 : parseInt(m.semestre));
    const sems = [...new Set(M.map(m => m.sem))].sort((a, b) => a - b);
    const W = 1000, colW = W / sems.length, pos = {};
    sems.forEach((s, c) => M.filter(m => m.sem === s).forEach((m, k) => { pos[m.sigla] = [c * colW + colW / 2, 40 + k * 44]; }));
    const H = Math.max(...Object.values(pos).map(p => p[1])) + 40;
    const aristas = []; M.forEach(m => (m.desbloquea || "").split(" ").filter(Boolean).forEach(t => pos[t] && aristas.push([m.sigla, t])));
    esc.innerHTML = `<svg id="d4" viewBox="0 0 ${W} ${H}" style="width:100%;max-height:520px">${sems.map((s, c) => `<text x="${c * colW + colW / 2}" y="16" text-anchor="middle" class="d4s">${s === 99 ? "Electivas" : "Sem " + s}</text>`).join("")}
      ${aristas.map(([a, b]) => `<path class="d4e" data-a="${a}" data-b="${b}" d="M${pos[a][0] + 38} ${pos[a][1]} C ${pos[a][0] + 70} ${pos[a][1]}, ${pos[b][0] - 70} ${pos[b][1]}, ${pos[b][0] - 38} ${pos[b][1]}"/>`).join("")}
      ${M.map(m => `<g class="d4n" data-s="${m.sigla}"><rect x="${pos[m.sigla][0] - 38}" y="${pos[m.sigla][1] - 15}" width="76" height="30" rx="12"/><text x="${pos[m.sigla][0]}" y="${pos[m.sigla][1] + 4}" text-anchor="middle">${m.sigla}</text><title>${B.html(m.nombre)}</title></g>`).join("")}</svg>`;
    const pasos = [{t: "base"}];
    sems.forEach(s => { if (M.some(m => m.sem === s && m.estado === "aprobada")) pasos.push({t: "apr", s}); });
    pasos.push({t: "cur"});
    sems.forEach(s => { if (M.some(m => m.sem === s && ["disponible", "bloqueada"].includes(m.est2))) pasos.push({t: "eval", s}); });
    pasos.push({t: "prof"}, {t: "rec"}); ruta.forEach((r, k) => pasos.push({t: "ruta", k}));
    const largo = (() => { const pr = Object.fromEntries(M.map(m => [m.sigla, +m.profundidad])); let a = M.filter(m => m.est2 === "disponible").sort((x, y) => +y.profundidad - +x.profundidad)[0]?.sigla; const cad = [];
      while (a) { cad.push(a); const sig = (M.find(m => m.sigla === a)?.desbloquea || "").split(" ").filter(x => pr[x] != null).sort((x, y) => pr[y] - pr[x])[0]; a = sig; } return cad; })();
    return {n: pasos.length, pintar(i) {
      const ok = {}; let narra = "", linea = 0, kp = {};
      pasos.slice(0, i + 1).forEach(p => {
        if (p.t === "apr") M.filter(m => m.sem === p.s && m.estado === "aprobada").forEach(m => ok[m.sigla] = "apr");
        if (p.t === "cur") M.filter(m => m.estado === "en_curso").forEach(m => ok[m.sigla] = "cur");
        if (p.t === "eval") M.filter(m => m.sem === p.s && ["disponible", "bloqueada"].includes(m.est2)).forEach(m => ok[m.sigla] = m.est2 === "disponible" ? "dis" : "blo");
      });
      const p = pasos[i];
      const ip = pasos.findIndex(x => x.t === "prof"), ir = pasos.findIndex(x => x.t === "rec"), rutaYa = new Set(pasos.slice(0, i + 1).filter(x => x.t === "ruta").flatMap(x => ruta[x.k].materias.split(" ")));
      document.querySelectorAll("#d4 .d4n").forEach(n => { const sg = n.dataset.s; n.setAttribute("class", "d4n " + (ok[sg] || "") + (i >= ip && largo.includes(sg) ? " cadena" : "") + (i >= ir && rec.slice(0, 6).some(r => r.sigla === sg) ? " reco" : "") + (rutaYa.has(sg) ? " ruta" : "")); });
      document.querySelectorAll("#d4 .d4e").forEach(e => e.setAttribute("class", "d4e" + (ok[e.dataset.a] === "apr" && ["dis", "cur"].includes(ok[e.dataset.b]) ? " activa" : "")));
      if (p.t === "base") { narra = `La malla de la mención tiene <b>${M.length}</b> materias y <b>${aristas.length}</b> relaciones de prerrequisito. Cada flecha dice qué materia abre a cuál.`; linea = 0; }
      if (p.t === "apr") { narra = `${p.s === 99 ? "Electivas" : "Semestre " + p.s}: se marcan en verde las materias aprobadas según el récord.`; linea = 1; }
      if (p.t === "cur") { narra = "En dorado las que cursa este semestre. Para planificar se puede suponer que las aprueba."; linea = 2; }
      if (p.t === "eval") { const ms = M.filter(m => m.sem === p.s && ["disponible", "bloqueada"].includes(m.est2));
        narra = `${p.s === 99 ? "Electivas" : "Semestre " + p.s}: se revisa si cada materia tiene todos sus prerrequisitos, suponiendo aprobadas las que cursa. ${ms.filter(m => m.est2 === "disponible").map(m => m.sigla).join(", ") || "Ninguna"} queda disponible.${ms.some(m => m.est2 === "bloqueada") ? ` Bloqueadas: ${ms.filter(m => m.est2 === "bloqueada").map(m => `${m.sigla} falta ${m.faltan}`).slice(0, 3).join("; ")}.` : ""}`; linea = [3, 4, 5]; }
      if (p.t === "prof") {
        narra = `La <b>profundidad</b> es la cadena más larga de materias que una materia abre. La más larga: ${largo.join(" → ")}. Atrasar el primer eslabón atrasa el egreso.`; linea = 6; }
      if (p.t === "rec") {
        narra = `Recomendadas para el próximo semestre, primero las que abren cadenas más largas: <b>${rec.slice(0, 6).map(r => r.sigla).join(", ")}</b>.`; linea = 7; }
      if (p.t === "ruta") { const r = ruta[p.k];
        narra = `Ruta mínima, semestre futuro ${r.semestre_futuro}: ${r.materias.split(" ").join(", ")}.${p.k === ruta.length - 1 ? ` Con 6 materias por semestre termina en <b>${ruta.length}</b> semestres.` : ""}`; linea = 8; }
      const c = k => Object.values(ok).filter(v => v === k).length;
      return {narra, kpis: [["Aprobadas", c("apr")], ["Disponibles", c("dis")], ["Bloqueadas", c("blo")]], linea};
    }};
  }};

FASES[5] = {titulo: "K-means encuentra los tipos de día", sub: "500 días simulados, 6 rasgos estandarizados. Se ve cada iteración de Lloyd: asignar y mover centroides.", archivo: "bloom/mineria/clustering.py", ms: 1000,
  codigo: ["Z = (X - media) / desv            # 6 rasgos estandarizados", "C = kmeans_plus_plus(Z, k=6)", "while True:", "    grupo = argmin(distancia(Z, C))  # asignar", "    C = [Z[grupo == j].mean() for j]  # actualizar", "    if nadie_cambio: break", "inercia = sum(distancia_min**2)", "silueta, davies_bouldin = metricas(Z, grupo)"],
  async preparar(esc) {
    const d = await B.api("/api/proceso/demo/5"), mk = await csv(5, "metricas_k.csv");
    const jr = rnd(5), Z = d.Z, P = d.pc.map(p => [p[0] + (jr() - .5) * .25, p[1] + (jr() - .5) * .25]), n = Z.length, k = 6, r = rnd(11), dist = (a, b) => a.reduce((s, x, j) => s + (x - b[j]) ** 2, 0);
    // k-means++ determinista
    let C = [Z[Math.floor(r() * n)]];
    while (C.length < k) { const dd = Z.map(z => Math.min(...C.map(c => dist(z, c)))), tot = dd.reduce((a, b) => a + b, 0); let u = r() * tot, j = 0; while ((u -= dd[j]) > 0) j++; C.push(Z[j]); }
    const est = [{C: C.map(c => [...c]), g: null, ini: true}]; let gr = null;
    for (let it = 0; it < 20; it++) {
      const ng = Z.map(z => { let b = 0, bd = 1e9; C.forEach((c, j) => { const x = dist(z, c); if (x < bd) { bd = x; b = j; } }); return b; });
      const cambio = gr ? ng.filter((x, i) => x !== gr[i]).length : n; gr = ng;
      const iner = Z.reduce((s, z, i) => s + dist(z, C[gr[i]]), 0);
      est.push({C: C.map(c => [...c]), g: gr, fase: "asignar", cambio, iner, it: it + 1});
      C = C.map((c, j) => { const m = Z.filter((_, i) => gr[i] === j); return m.length ? c.map((_, q) => m.reduce((s, z) => s + z[q], 0) / m.length) : c; });
      est.push({C: C.map(c => [...c]), g: gr, fase: "mover", cambio, iner: Z.reduce((s, z, i) => s + dist(z, C[gr[i]]), 0), it: it + 1});
      if (!cambio) break;
    }
    est.push({fin: true, C, g: gr});
    const col = ["#7A1F3D", "#1F2A44", "#C9A96E", "#9B86C9", "#2E6B5E", "#D98BA3"];
    esc.innerHTML = `<div class="d5"><div id="d5a" style="height:380px"></div><div><div id="d5b" style="height:180px"></div><div id="d5c" style="height:190px"></div></div></div>`;
    const proy = (C, gg) => C.map((c, j) => { const m = P.filter((_, i) => gg && gg[i] === j); if (!m.length) { const i0 = Z.findIndex(z => z.every((x, q) => Math.abs(x - c[q]) < 1e-9)); return i0 >= 0 ? P[i0] : [0, 0]; }
      return [m.reduce((s, p) => s + p[0], 0) / m.length, m.reduce((s, p) => s + p[1], 0) / m.length]; });
    let prevC = null;
    return {n: est.length, pintar(i) {
      const e = est[i], gg = e.g;
      const cen = e.fase === "mover" || e.fin ? proy(e.C, gg) : (prevC && i > 1 ? prevC : proy(e.C, est[Math.max(0, i - 1)].g));
      if (e.fase === "mover" || e.fin) prevC = cen;
      g("d5a", {grid: {left: 40, right: 10, top: 20, bottom: 30}, xAxis: {name: "PC1", ...ejes(), scale: true}, yAxis: {name: "PC2", ...ejes(), scale: true}, tooltip: {},
        series: [{type: "scatter", symbolSize: 7, data: P.map((p, q) => ({value: p, itemStyle: {color: gg ? col[gg[q]] : "#B9B0A8", opacity: .7}})), animationDurationUpdate: 500},
          {type: "scatter", symbol: "diamond", symbolSize: 26, z: 5, data: cen.map((c, j) => ({value: c, itemStyle: {color: col[j], borderColor: "#fff", borderWidth: 2}})), animationDurationUpdate: 700}]});
      const hist = est.slice(1, i + 1).filter(x => x.iner);
      g("d5b", {grid: {left: 50, right: 10, top: 26, bottom: 24}, title: {text: "Inercia", textStyle: {fontSize: 12, color: B.css("--suave")}}, xAxis: {type: "category", data: hist.map((x, q) => q + 1), ...ejes()}, yAxis: {type: "value", scale: true, ...ejes()},
        series: [{type: "line", smooth: true, data: hist.map(x => +x.iner.toFixed(1)), lineStyle: {width: 3, color: "#7A1F3D"}, areaStyle: {opacity: .1}}]});
      if (e.fin) {
        const nombres = ["Domingo", "Laboral cargado", "Sábado de tareas", "Laboral con hueco", "Cargado con examen", "Domingo con examen"];
        const tam = col.map((_, j) => gg.filter(x => x === j).length);
        g("d5c", {grid: {left: 40, right: 10, top: 26, bottom: 24}, title: {text: "Codo: inercia y silueta por k", textStyle: {fontSize: 12, color: B.css("--suave")}}, xAxis: {type: "category", data: mk.map(x => x.k), ...ejes()},
          yAxis: [{type: "value", ...ejes(), scale: true}, {type: "value", ...ejes(), scale: true, splitLine: {show: false}}],
          series: [{type: "line", data: mk.map(x => +(+x.inercia).toFixed(0)), lineStyle: {color: "#1F2A44"}, markPoint: {data: [{coord: ["6", +mk.find(x => x.k === "6")?.inercia]}], symbolSize: 40, itemStyle: {color: "#7A1F3D"}, label: {formatter: "k=6"}}},
            {type: "bar", yAxisIndex: 1, data: mk.map(x => +(+x.silueta).toFixed(3)), itemStyle: {color: "#C9A96E", opacity: .55, borderRadius: 6}}]});
        return {narra: `Convergió. Los 6 grupos son los <b>tipos de día</b> que entran al estado del coach. Tamaños: ${tam.join(", ")} días. La silueta y el codo respaldan k = 6 frente a valores vecinos.`,
          kpis: [["k", 6], ["Iteraciones", est[est.length - 2].it], ["Inercia final", f2(est[est.length - 2].iner, 0)]], linea: [6, 7]};
      }
      echarts.getInstanceByDom($("#d5c"))?.clear();
      if (e.ini) return {narra: "Inicio con <b>k-means++</b>: el primer centroide es un día al azar y los demás se eligen lejos de los ya elegidos. Los puntos están proyectados en las dos primeras componentes principales, con un leve desplazamiento para que se vean los días repetidos.", kpis: [["k", 6], ["Puntos", n], ["Varianza en el plano", f2((d.var[0] + d.var[1]) * 100, 0) + " %"]], linea: [0, 1]};
      return {narra: e.fase === "asignar" ? `Iteración ${e.it}: cada día se asigna al centroide más cercano. <b>${e.cambio}</b> días cambiaron de grupo.` : `Iteración ${e.it}: cada centroide se mueve al promedio de sus días. La inercia baja a ${f2(e.iner, 0)}.`,
        kpis: [["Iteración", e.it], ["Cambios", e.cambio], ["Inercia", f2(e.iner, 0)]], linea: e.fase === "asignar" ? [3] : [4, 5]};
    }};
  }};

FASES[6] = {titulo: "Bellman en vivo y aprendizaje TD contra el valor exacto", sub: "Un MDP pequeño de un día: 256 estados, avisar o callar. Primero se resuelve exacto, después Q-learning y SARSA aprenden sin conocer el modelo.", archivo: "fase_06_mdp_y_bellman.py", ms: 700,
  codigo: ["# iteración de valor", "for it in range(200):", "    V[s] = max(sum(p*(r + γ*V[s2]) for p,r,s2 in T(s,a)) for a)", "    if residuo < 1e-9: break", "# aprendizaje por muestreo, sin conocer T", "r, s2 = paso(s, a)", "Q[s][a] += α*(r + γ*max(Q[s2]) - Q[s][a])   # Q-learning", "Q[s][a] += α*(r + γ*Q[s2][a2] - Q[s][a])    # SARSA", "rmse = sqrt(mean((max(Q) - V*)**2))"],
  async preparar(esc) {
    const T = await csv(6, "modelo_transicion.csv"), GA = .95, H = Array.from({length: 16}, (_, i) => 6 + i), NH = 16, NB = 4, NK = 4;
    const Pm = {}; T.forEach(t => Pm[`${H.indexOf(+t.hora)},${t.avisos_previos}`] = [+t.p_cumple, +t.p_mas_tarde]);
    const RA = -.05, RE = 1, RM = -1, RI = -.3, RD = 2;
    const idx = (i, nb, k) => (i * NB + nb) * NK + k, S = [];
    for (let i = 0; i < NH; i++) for (let nb = 0; nb < NB; nb++) for (let k = 0; k < NK; k++) S.push([i, nb, k]);
    const tr = (i, nb, k, a) => { const sig = (nb2, k2) => i + 1 === NH ? null : idx(i + 1, nb2, k2), fr = k2 => i + 1 === NH ? (k2 >= 3 ? RD : 0) : 0;
      if (!a) return [[1, fr(k), sig(nb, k)]]; const [pc, pt] = Pm[`${i},${Math.min(nb, NB - 1)}`], nb2 = Math.min(nb + 1, NB - 1), k2 = Math.min(k + 1, NK - 1);
      return [[pc, RA + (k < 3 ? RE : 0) + fr(k2), sig(nb2, k2)], [(1 - pc) * pt, RA + RM + fr(k), sig(nb2, k)], [(1 - pc) * (1 - pt), RA + RI + fr(k), sig(nb2, k)]]; };
    const TT = S.map(([i, nb, k]) => [tr(i, nb, k, 0), tr(i, nb, k, 1)]);
    const q = (V, s, a) => TT[s][a].reduce((x, [p, r, s2]) => x + p * (r + (s2 != null ? GA * V[s2] : 0)), 0);
    const vi = []; let V = S.map(() => 0);
    for (let it = 0; it < 40; it++) { const nv = S.map((_, s) => Math.max(q(V, s, 0), q(V, s, 1))); const res = Math.max(...nv.map((x, s) => Math.abs(x - V[s]))); V = nv; vi.push({V: [...V], res, it: it + 1}); if (res < 1e-9) break; }
    const Vs = V, pi = S.map((_, s) => +(q(Vs, s, 1) > q(Vs, s, 0)));
    // aprendizaje TD en vivo, mismo esquema que la fase
    const td = (met, seed) => { const r = rnd(seed), Q = S.map(() => [0, 0]), N = {}, curva = [];
      const el = s => r() < .2 ? Math.floor(r() * 2) : +(Q[s][1] > Q[s][0]);
      const paso = (s, a) => { let u = r(), ac = 0; for (const [p, rr, s2] of TT[s][a]) { ac += p; if (u <= ac) return [rr, s2]; } const l = TT[s][a].at(-1); return [l[1], l[2]]; };
      for (let ep = 0; ep <= 6000; ep++) {
        let s = 0, a = el(s);
        while (s != null) { const [rr, s2] = paso(s, a); const key = s * 2 + a; N[key] = (N[key] || 0) + 1; const lr = Math.max(.02, .5 / N[key] ** .6);
          let a2 = s2 != null ? el(s2) : null; const obj = s2 == null ? rr : met === "sarsa" ? rr + GA * Q[s2][a2] : rr + GA * Math.max(...Q[s2]);
          Q[s][a] += lr * (obj - Q[s][a]); s = s2; a = a2; }
        if (ep % 200 === 0) { const vis = S.map((_, s) => (N[s * 2] || 0) + (N[s * 2 + 1] || 0) >= 30 ? s : -1).filter(x => x >= 0);
          const rm = Math.sqrt(vis.reduce((x, s) => x + (Math.max(...Q[s]) - Vs[s]) ** 2, 0) / Math.max(1, vis.length));
          const acu = vis.filter(s => +(Q[s][1] > Q[s][0]) === pi[s]).length / Math.max(1, vis.length);
          curva.push({ep, rm, acu, Q: Q.map(x => [...x])}); } }
      return curva; };
    const QL = td("qlearning", 3), SA = td("sarsa", 3);
    esc.innerHTML = `<div class="d6"><div><div class="etiqueta">V*(hora, bloques logrados) con 0 avisos previos</div><div id="d6a" style="height:270px"></div></div><div><div class="etiqueta" id="d6t">Residuo de Bellman</div><div id="d6b" style="height:270px"></div></div></div>
      <div class="formula mini" id="d6f" style="margin-top:8px"></div>`;
    const heat = (Vv, polf) => { const dat = []; for (let i = 0; i < NH; i++) for (let k = 0; k < NK; k++) dat.push([i, k, +Vv[idx(i, 0, k)].toFixed(2)]);
      g("d6a", {grid: {left: 60, right: 14, top: 10, bottom: 40}, tooltip: {formatter: p => `${H[p.data[0]]}:00, logrados ${p.data[1]}<br>V = ${p.data[2]}<br>${polf(idx(p.data[0], 0, p.data[1])) ? "avisar" : "silencio"}`},
        xAxis: {type: "category", data: H.map(h => h + "h"), ...ejes()}, yAxis: {type: "category", data: ["0", "1", "2", "3 o más"], name: "logrados", ...ejes()},
        visualMap: {show: false, min: 0, max: Math.max(2, ...Vs.filter((_, s) => S[s][1] === 0)), inRange: {color: ["#F6F0F2", "#E8B4C3", "#B04A6E", "#5E1530"]}},
        series: [{type: "heatmap", data: dat, label: {show: true, fontSize: 9, formatter: p => (polf(idx(p.data[0], 0, p.data[1])) ? "●" : "")}, itemStyle: {borderColor: "#fff", borderWidth: 1}}]}); };
    const nVI = vi.length, nTD = QL.length;
    return {n: nVI + nTD, pintar(i) {
      if (i < nVI) { const e = vi[i];
        heat(e.V, s => +(q(e.V, s, 1) > q(e.V, s, 0)));
        $("#d6t").textContent = "Residuo de Bellman por barrido (escala log)";
        g("d6b", {grid: {left: 54, right: 14, top: 10, bottom: 30}, xAxis: {type: "category", data: vi.slice(0, i + 1).map(x => x.it), ...ejes()}, yAxis: {type: "log", ...ejes()},
          series: [{type: "line", data: vi.slice(0, i + 1).map(x => Math.max(x.res, 1e-12)), lineStyle: {width: 3, color: "#7A1F3D"}, symbolSize: 6}, {type: "line", data: [], name: "SARSA"}]});
        const s0 = idx(10, 0, 1), [q0, q1] = [q(e.V, s0, 0), q(e.V, s0, 1)];
        $("#d6f").innerHTML = `Ejemplo 16:00 con 1 bloque logrado: Q(silencio) = ${f2(q0, 3)} · Q(avisar) = ${f2(q1, 3)} → V = max = <b>${f2(Math.max(q0, q1), 3)}</b>`;
        return {narra: `Barrido ${e.it} de iteración de valor. Cada celda se actualiza con la ecuación de Bellman de optimalidad. ${e.res < 1e-9 ? "<b>El residuo llegó a cero: V* exacto.</b> Los puntos marcan dónde conviene avisar." : `El valor se propaga desde la noche hacia la mañana.`}`,
          kpis: [["Barrido", e.it], ["Residuo", e.res.toExponential(1)], ["V*(inicio)", f2(e.V[0], 3)]], linea: [1, 2, 3]};
      }
      const k = i - nVI, a = QL[k], b = SA[k];
      heat(a.Q.map(x => Math.max(...x)), s => +(a.Q[s][1] > a.Q[s][0]));
      $("#d6t").textContent = "Error frente a V* mientras aprenden";
      g("d6b", {grid: {left: 54, right: 14, top: 26, bottom: 30}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, xAxis: {type: "category", data: QL.slice(0, k + 1).map(x => x.ep), ...ejes()}, yAxis: {type: "value", ...ejes()},
        series: [{name: "Q-learning", type: "line", smooth: true, data: QL.slice(0, k + 1).map(x => +x.rm.toFixed(3)), lineStyle: {width: 3, color: COLA.qlearning}, itemStyle: {color: COLA.qlearning}},
          {name: "SARSA", type: "line", smooth: true, data: SA.slice(0, k + 1).map(x => +x.rm.toFixed(3)), lineStyle: {width: 3, color: COLA.sarsa}, itemStyle: {color: COLA.sarsa}}]});
      $("#d6f").innerHTML = `Q-learning apunta a max Q(s'), SARSA a Q(s', a') con la acción que de verdad tomará. Con ε = 0.2, SARSA aprende el valor de la política que explora y por eso queda algo por debajo de V*.`;
      return {narra: `Episodio ${a.ep}. Ahora el mapa muestra lo que <b>aprendió Q-learning</b> jugando, sin conocer las probabilidades. Coincide con la política óptima en ${f2(a.acu * 100, 0)} % de los estados visitados.`,
        kpis: [["Episodios", a.ep], ["Error Q-learning", f2(a.rm, 3), COLA.qlearning], ["Error SARSA", f2(b.rm, 3), B.css("--texto")]], linea: [5, 6, 7, 8]};
    }};
  }};

FASES[7] = {titulo: "Cuatro algoritmos aprenden 40 000 semanas", sub: "Curvas reales de la corrida. A la derecha, la semana que vivió el agente en ese momento del entrenamiento.", archivo: "bloom/rl/agentes.py", ms: 450,
  codigo: ["for ep in range(40_000):", "    persona = muestrear_usuario(rng)   # parámetros ocultos", "    eps = max(0.05, 1 - ep / (0.6 * n_ep))", "    a = epsilon_greedy(Q[s], permitidas, eps)", "    r, s2 = env.paso(a)               # recompensa o castigo", "    Q[s,a] += α * (objetivo - Q[s,a]) # según el algoritmo", "    registrar(retorno, mas_tarde, td_abs)"],
  async preparar(esc) {
    const cur = await csv(7, "curvas_resumen.csv"), rep = await json(7, "repeticion_entrenamiento.json");
    const algs = ["qlearning", "sarsa", "esarsa", "dynaq"], por = Object.fromEntries(algs.map(a => [a, cur.filter(c => c.algoritmo === a)])), eps = por.qlearning.map(x => +x.episodio);
    esc.innerHTML = `<div id="d7a" style="height:250px"></div><div class="d7"><div><div class="etiqueta">ε y Más tarde por semana</div><div id="d7b" style="height:170px"></div></div>
      <div><div class="etiqueta" id="d7t">Semana del agente</div><div id="d7c" class="semana-vivo mini-sv"></div></div></div>`;
    const sv = traza => { const Hh = Array.from({length: 18}, (_, i) => 5 + i); let h = `<div></div>${Hh.map(x => `<div class="e">${x}</div>`).join("")}`;
      for (let d = 0; d < 7; d++) { h += `<div class="e">${DIAS[d].slice(0, 2)}</div>`; Hh.forEach(x => { const p = traza.find(t => t.d === d && t.h === x && t.a > 0);
        h += `<div class="c ${p ? (p.resultado === "cumplido" ? "r" : p.resultado === "mas_tarde" ? "m" : "i") : ""}" title="${p ? p.accion + " " + p.resultado : ""}"></div>`; }); }
      $("#d7c").innerHTML = h; };
    return {n: eps.length, pintar(i) {
      const xs = eps.slice(0, i + 1);
      g("d7a", {grid: {left: 44, right: 14, top: 30, bottom: 28}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: xs, ...ejes()}, yAxis: {type: "value", scale: true, ...ejes()},
        series: algs.map(a => ({name: NOM[a], type: "line", smooth: true, symbol: "none", data: por[a].slice(0, i + 1).map(x => +(+x.retorno).toFixed(2)), lineStyle: {width: a === "qlearning" ? 4 : 2.5, color: COLA[a]}, itemStyle: {color: COLA[a]}}))});
      g("d7b", {grid: {left: 36, right: 36, top: 10, bottom: 24}, xAxis: {type: "category", data: xs, ...ejes()}, yAxis: [{type: "value", max: 1, ...ejes()}, {type: "value", ...ejes(), splitLine: {show: false}}],
        series: [{type: "line", data: por.qlearning.slice(0, i + 1).map(x => +(+x.eps).toFixed(3)), symbol: "none", areaStyle: {opacity: .15, color: "#C9A96E"}, lineStyle: {color: "#C9A96E"}},
          {type: "line", yAxisIndex: 1, data: por.qlearning.slice(0, i + 1).map(x => +(+x.mas_tarde).toFixed(2)), symbol: "none", lineStyle: {color: "#C0506A", width: 2.5}}]});
      const ep = eps[i], fotos = rep.qlearning.filter(f => f.ep <= ep), f = fotos[fotos.length - 1] || rep.qlearning[0];
      sv(f.traza); $("#d7t").textContent = `Semana del agente Q-learning en el episodio ${f.ep} · verde cumplido, rosa Más tarde, dorado ignorado`;
      const ult = Object.fromEntries(algs.map(a => [a, +por[a][i].retorno])), lider = algs.reduce((a, b) => ult[a] > ult[b] ? a : b);
      const r0 = +por.qlearning[0].retorno, mt = +por.qlearning[i].mas_tarde;
      return {narra: i === 0 ? `Al inicio ε = 1: el agente explora al azar. Retorno ${f2(r0, 1)} y ${f2(mt, 1)} Más tarde por semana.` : i === eps.length - 1
        ? `Fin. Los cuatro convergen cerca. El agente aprendió a avisar menos y mejor: Más tarde bajó de ${f2(+por.qlearning[0].mas_tarde, 1)} a ${f2(mt, 1)} por semana. La comparación justa se hace en la fase 8 con personas nuevas.`
        : `Episodio ${ep}. ε baja a ${f2(+por.qlearning[i].eps, 2)} y el agente explota más lo aprendido. Va adelante <b>${NOM[lider]}</b> con ${f2(ult[lider], 1)}.`,
        kpis: [["Episodio", ep.toLocaleString("es-BO")], ["ε", f2(+por.qlearning[i].eps, 2)], ["Q-learning", f2(ult.qlearning, 1), COLA.qlearning], ["Más tarde", f2(mt, 1), "#C0506A"]], linea: i < 5 ? [0, 1, 2, 3] : [4, 5, 6]};
    }};
  }};

const wilcoxon = d => { const x = d.filter(v => Math.abs(v) > 1e-12), n = x.length; if (n < 6) return 1;
  const r = x.map(v => Math.abs(v)).map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]); const rk = Array(n); let i = 0;
  while (i < n) { let j = i; while (j + 1 < n && r[j + 1][0] === r[i][0]) j++; for (let k = i; k <= j; k++) rk[r[k][1]] = (i + j) / 2 + 1; i = j + 1; }
  const W = x.reduce((s, v, k) => s + (v > 0 ? rk[k] : 0), 0), mu = n * (n + 1) / 4, sd = Math.sqrt(n * (n + 1) * (2 * n + 1) / 24), z = Math.abs(W - mu) / sd;
  const t = 1 / (1 + .2316419 * z), pdf = Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI);
  return Math.min(1, 2 * pdf * t * (.31938153 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))); };
D.wilcoxon = wilcoxon;
D.evalDatos = async () => { if (!D._ev) D._ev = await csv(8, "evaluacion_por_persona.csv"); return D._ev; };
D.pares = (ev, a, b) => {
  // Igual que la fase 8. Entre algoritmos con 3 semillas: promedio de las semillas por persona.
  // Contra una referencia de una sola semilla: la mejor semilla del algoritmo, persona por persona.
  const sem = pol => [...new Set(ev.filter(r => r.politica === pol).map(r => r.semilla))];
  const media = (pol, s) => { const l = ev.filter(r => r.politica === pol && r.semilla === s).map(r => +r.retorno); return l.length ? l.reduce((x, y) => x + y, 0) / l.length : -1e9; };
  const tabla = (pol, ss) => { const T = {}; ev.forEach(r => { if (r.politica === pol && ss.includes(r.semilla)) (T[r.persona] ||= []).push(+r.retorno); });
    return Object.fromEntries(Object.entries(T).map(([k, l]) => [k, l.reduce((x, y) => x + y, 0) / l.length])); };
  const sa = sem(a), sb = sem(b);
  let A, Bv;
  if (sa.length > 1 && sb.length > 1) { A = tabla(a, sa); Bv = tabla(b, sb); }
  else { const best = l => (pol => [...l].sort((x, y) => media(pol, y) - media(pol, x))[0]);
    A = tabla(a, sa.length > 1 ? [best(sa)(a)] : sa); Bv = tabla(b, sb.length > 1 ? [best(sb)(b)] : sb); }
  return Object.keys(A).filter(k => k in Bv).sort((x, y) => +x - +y).map(k => [Bv[k], A[k]]); };

FASES[8] = {titulo: "300 personas nuevas, una por una", sub: "Cada punto es una persona simulada que el agente nunca vio. Se ve cómo la diferencia, su intervalo y el valor p se estabilizan.", archivo: "fase_08_evaluacion_coach.py", ms: 600,
  codigo: ["for persona in prueba:            # 300, nunca vistas", "    r_q = evaluar(Q_learning, persona)", "    r_b = evaluar(rival, persona)", "    dif.append(r_q - r_b)", "p = wilcoxon(dif).pvalue          # pareada", "ic = bootstrap(dif, 2000, 95%)", "d = cohen(dif)", "ganador = mejor retorno; si p > 0.05, menos Más tarde"],
  async preparar(esc) {
    const ev = await D.evalDatos(); let rival = D.rival8 || "reglas";
    esc.innerHTML = `<div class="fila" style="margin-bottom:8px"><span class="mini suave">Rival:</span>${["reglas", "sarsa", "esarsa", "dynaq", "aleatorio"].map(r => `<span class="chip ${r === rival ? "on" : ""}" data-r8="${r}">${NOM[r]}</span>`).join("")}</div>
      <div class="d8"><div id="d8a" style="height:330px"></div><div><div id="d8b" style="height:165px"></div><div id="d8c" style="height:165px"></div></div></div>`;
    let pares = D.pares(ev, "qlearning", rival), cache = {};
    document.querySelectorAll("[data-r8]").forEach(c => c.onclick = () => { D.rival8 = rival = c.dataset.r8; pares = D.pares(ev, "qlearning", rival); cache = {};
      document.querySelectorAll("[data-r8]").forEach(x => x.classList.toggle("on", x === c)); actual && document.getElementById("d-rango").dispatchEvent(new Event("input")); });
    const paso = 10, N = Math.ceil(300 / paso);
    const stats = m => { if (cache[m]) return cache[m]; const d = pares.slice(0, m).map(([b, a]) => a - b), mu = d.reduce((s, x) => s + x, 0) / d.length, r = rnd(m * 7 + 1), bs = [];
      for (let k = 0; k < 400; k++) { let s = 0; for (let j = 0; j < d.length; j++) s += d[Math.floor(r() * d.length)]; bs.push(s / d.length); } bs.sort((a, b) => a - b);
      return cache[m] = {mu, lo: bs[10], hi: bs[389], p: wilcoxon(d), mej: d.filter(x => x > 0).length / d.length}; };
    return {n: N, pintar(i) {
      const m = Math.min(300, (i + 1) * paso), pts = pares.slice(0, m), all = pares.flat(), lo = Math.min(...all), hi = Math.max(...all);
      g("d8a", {grid: {left: 44, right: 14, top: 26, bottom: 40}, title: {text: `Cada punto: una persona · arriba de la diagonal gana Q-learning`, textStyle: {fontSize: 12, color: B.css("--suave")}},
        xAxis: {type: "value", name: NOM[rival], nameLocation: "center", nameGap: 26, min: Math.floor(lo), max: Math.ceil(hi), ...ejes()}, yAxis: {type: "value", name: "Q-learning", nameLocation: "center", nameGap: 32, min: Math.floor(lo), max: Math.ceil(hi), ...ejes()},
        series: [{type: "scatter", symbolSize: 7, data: pts.map(([b, a], k) => ({value: [b, a], itemStyle: {color: a > b ? COLA.qlearning : "#8FA7C6", opacity: k >= m - paso ? 1 : .55}}))},
          {type: "line", data: [[lo, lo], [hi, hi]], symbol: "none", lineStyle: {type: "dashed", color: B.css("--suave")}}]});
      const ks = Array.from({length: i + 1}, (_, k) => Math.min(300, (k + 1) * paso)), S = ks.map(stats);
      g("d8b", {grid: {left: 44, right: 14, top: 24, bottom: 22}, title: {text: "Diferencia media e IC 95 % bootstrap", textStyle: {fontSize: 12, color: B.css("--suave")}}, xAxis: {type: "category", data: ks, ...ejes()}, yAxis: {type: "value", scale: true, ...ejes()},
        series: [{type: "line", data: S.map(s => +s.lo.toFixed(2)), lineStyle: {opacity: 0}, symbol: "none", stack: "b"}, {type: "line", data: S.map(s => +(s.hi - s.lo).toFixed(2)), lineStyle: {opacity: 0}, symbol: "none", stack: "b", areaStyle: {color: "#E8B4C3", opacity: .5}},
          {type: "line", data: S.map(s => +s.mu.toFixed(2)), lineStyle: {width: 3, color: COLA.qlearning}, symbol: "none", markLine: {silent: true, symbol: "none", data: [{yAxis: 0}], lineStyle: {color: B.css("--suave")}}}]});
      g("d8c", {grid: {left: 44, right: 14, top: 24, bottom: 22}, title: {text: "Valor p de Wilcoxon (log)", textStyle: {fontSize: 12, color: B.css("--suave")}}, xAxis: {type: "category", data: ks, ...ejes()}, yAxis: {type: "log", min: 1e-20, max: 1, ...ejes(), axisLabel: {color: B.css("--suave"), formatter: v => v >= .01 ? v : "1e" + Math.round(Math.log10(v))}},
        series: [{type: "line", data: S.map(s => Math.max(1e-20, s.p)), lineStyle: {width: 3, color: "#1F2A44"}, symbol: "none", markLine: {silent: true, symbol: "none", data: [{yAxis: .05}], label: {formatter: "0.05"}, lineStyle: {color: "#C0506A"}}}]});
      const s = S[S.length - 1], sig = s.p < .05;
      return {narra: `${m} personas. Q-learning saca en promedio <b>${s.mu >= 0 ? "+" : ""}${f2(s.mu, 2)}</b> puntos frente a ${NOM[rival]}. ${m < 300 ? (sig ? "Ya es significativo." : "Todavía no se puede afirmar diferencia.") : sig ? `Con las 300 la diferencia es significativa: el intervalo ${s.lo > 0 ? "no toca el cero" : "es estrecho"}.` : "Con las 300 no hay diferencia significativa: el intervalo cruza el cero. Ahí desempata la regla fijada antes: menos Más tarde."}`,
        kpis: [["Personas", m], ["Diferencia", f2(s.mu, 2)], ["IC 95 %", `${f2(s.lo, 1)} a ${f2(s.hi, 1)}`], ["p", s.p < 1e-4 ? s.p.toExponential(1) : f2(s.p, 3), sig ? "#2E6B5E" : "#C0506A"], ["Mejoran", f2(s.mej * 100, 0) + " %"]], linea: m < 300 ? [0, 1, 2, 3] : [4, 5, 6, 7]};
    }};
  }};

FASES[9] = {titulo: "Abrir la tabla Q: qué decide el agente y por qué", sub: "Los 18 945 estados visitados, agrupados por tipo de día y franja. Al final, un estado concreto con sus cinco valores Q.", archivo: "fase_09_politica_y_valor.py", ms: 1000,
  codigo: ["V = Q.max(axis=1); pi = Q.argmax(axis=1)", "for estado in visitados:", "    tipo, franja, ... = decodificar(estado)", "    tabla[tipo, franja][pi[estado]] += visitas", "# un estado concreto", "Q[s] = [silencio, agua, estudio, tarea, dormir]", "accion = argmax(Q[s] en permitidas)"],
  async preparar(esc) {
    const V = await csv(9, "valor_por_estado.csv"), ex = await csv(9, "explicaciones.csv");
    const AC = ["silencio", "agua", "estudio", "tarea", "dormir"], ACC = {silencio: "#B9B0A8", agua: "#8FA7C6", estudio: "#7A1F3D", tarea: "#C9A96E", dormir: "#1F2A44"};
    const FR = ["5 a 8", "8 a 12", "12 a 15", "15 a 19", "19 a 21", "21", "22"], TP = ["Domingo", "Laboral cargado", "Sábado de tareas", "Laboral con hueco", "Cargado con examen", "Domingo con examen"];
    const tab = {}; V.forEach(r => { const k = `${r.tipo_dia},${r.franja}`; (tab[k] ||= {n: 0, v: 0, a: {}}); tab[k].n += +r.visitas; tab[k].v += +r.V * +r.visitas; tab[k].a[r.accion] = (tab[k].a[r.accion] || 0) + +r.visitas; });
    esc.innerHTML = `<div class="d9"><div id="d9a" style="height:330px"></div><div id="d9b" style="height:330px"></div></div>`;
    return {n: 8, pintar(i) {
      if (i < 7) {
        const dat = []; for (let t = 0; t < 6; t++) for (let f = 0; f <= i; f++) { const c = tab[`${t},${f}`]; if (!c) continue; const top = Object.entries(c.a).sort((a, b) => b[1] - a[1])[0];
          dat.push({value: [f, t, AC.indexOf(top[0])], itemStyle: {color: ACC[top[0]], opacity: .35 + .65 * top[1] / c.n}, label: {show: true, formatter: top[0], color: "#fff", fontSize: 10}}); }
        g("d9a", {grid: {left: 150, right: 10, top: 20, bottom: 30}, tooltip: {formatter: p => { const c = tab[`${p.data.value[1]},${p.data.value[0]}`]; return `${TP[p.data.value[1]]}, ${FR[p.data.value[0]]}<br>` + Object.entries(c.a).map(([a, n]) => `${a}: ${f2(n / c.n * 100, 0)} %`).join("<br>"); }},
          xAxis: {type: "category", data: FR, ...ejes()}, yAxis: {type: "category", data: TP, ...ejes()}, series: [{type: "heatmap", data: dat, itemStyle: {borderColor: "#fff", borderWidth: 2}}]});
        const fr = FR.slice(0, i + 1).map((_, f) => { const tot = [0, 1, 2, 3, 4, 5].reduce((s, t) => s + (tab[`${t},${f}`]?.n || 0), 0); return AC.map(a => [0, 1, 2, 3, 4, 5].reduce((s, t) => s + (tab[`${t},${f}`]?.a[a] || 0), 0) / tot * 100); });
        g("d9b", {grid: {left: 44, right: 10, top: 30, bottom: 30}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: FR.slice(0, i + 1), ...ejes()}, yAxis: {type: "value", max: 100, ...ejes()},
          series: AC.map((a, k) => ({name: a, type: "bar", stack: "x", data: fr.map(x => +x[k].toFixed(1)), itemStyle: {color: ACC[a]}}))}, true);
        const c = [0, 1, 2, 3, 4, 5].map(t => tab[`${t},${i}`]).filter(Boolean), tot = c.reduce((s, x) => s + x.n, 0);
        const top = AC.map(a => [a, c.reduce((s, x) => s + (x.a[a] || 0), 0)]).sort((a, b) => b[1] - a[1])[0];
        return {narra: `Franja <b>${FR[i]}</b>: en los estados visitados la acción preferida suele ser <b>${top[0]}</b> (${f2(top[1] / tot * 100, 0)} % de las visitas). ${i === 6 ? "De noche manda dormir; en horas de clase el silencio lo impone la máscara." : ""}`,
          kpis: [["Franja", FR[i]], ["Visitas", tot.toLocaleString("es-BO")], ["V medio", f2(c.reduce((s, x) => s + x.v, 0) / tot, 2)]], linea: [1, 2, 3]};
      }
      const q = ex.map(e => ({a: e.accion, q: e.Q === "" ? null : +e.Q})), mx = Math.max(...q.filter(x => x.q != null).map(x => x.q)), el = q.find(x => x.q === mx);
      g("d9b", {grid: {left: 70, right: 30, top: 30, bottom: 30}, legend: {show: false}, title: {text: `Estado ${ex[0].estado}: los cinco valores Q`, textStyle: {fontSize: 12, color: B.css("--suave")}},
        xAxis: {type: "value", ...ejes()}, yAxis: {type: "category", data: q.map(x => x.a), ...ejes()},
        series: [{type: "bar", data: q.map(x => ({value: x.q ?? 0, itemStyle: {color: x.q == null ? "#ddd" : x === el ? "#7A1F3D" : "#E8B4C3", borderRadius: 8}})), label: {show: true, position: "right", formatter: p => q[p.dataIndex].q == null ? "bloqueada" : f2(p.value, 3)}}]}, true);
      return {narra: `Un estado concreto. Las cinco acciones tienen su valor Q. <b>${el.a}</b> gana por ${f2(mx - Math.max(...q.filter(x => x.q != null && x !== el).map(x => x.q)), 3)} sobre la segunda. ${q.some(x => x.q == null) ? "Las acciones bloqueadas por las reglas no compiten." : ""}`,
        kpis: [["Elegida", el.a], ["Q", f2(mx, 3)], ["Estados visitados", V.length.toLocaleString("es-BO")]], linea: [5, 6]};
    }};
  }};

const betaPdf = (x, a, b) => { const lg = z => { const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, .1208650973866179e-2, -.5395239384953e-5]; let y = z, t = z + 5.5; t -= (z + .5) * Math.log(t); let s = 1.000000000190015; c.forEach(k => s += k / ++y); return -t + Math.log(2.5066282746310005 * s / z); };
  return Math.exp((a - 1) * Math.log(x) + (b - 1) * Math.log(1 - x) - (lg(a) + lg(b) - lg(a + b))); };
FASES[10] = {titulo: "Adaptación a una persona nueva y el bandido del tono", sub: "Primero: semanas de uso real de una persona nunca vista. Después: cómo el bandido de Thompson descubre qué tono funciona.", archivo: "fase_10_robustez_y_adaptacion.py", ms: 450,
  codigo: ["# adaptación en línea", "for semana in range(40):", "    Q = actualizar_con_respuestas_reales(Q, persona)", "# bandido de Thompson para el tono", "muestra = {t: beta(a[t], b[t]).sample() for t in tonos}", "tono = argmax(muestra)", "if cumplido: a[tono] += 1", "else:        b[tono] += 1"],
  async preparar(esc) {
    const ad = await csv(10, "adaptacion.csv"), bd = await csv(10, "bandido.csv"), vs = [...new Set(ad.map(x => x.variante))], sem = [...new Set(ad.map(x => +x.semana))];
    const cc = ["#7A1F3D", "#1F2A44", "#C9A96E", "#B9A89E"];
    esc.innerHTML = `<div class="d9"><div id="d10a" style="height:320px"></div><div id="d10b" style="height:320px"></div></div>`;
    const nA = sem.length, nB = bd.length;
    return {n: nA + nB, pintar(i) {
      const k = Math.min(i, nA - 1), suav = l => l.map((_, j) => { const w = l.slice(Math.max(0, j - 3), j + 1); return +(w.reduce((a, b) => a + b, 0) / w.length).toFixed(2); });
      g("d10a", {grid: {left: 44, right: 10, top: 40, bottom: 28}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(), xAxis: {type: "category", data: sem.slice(0, k + 1), name: "semana", ...ejes()}, yAxis: {type: "value", scale: true, ...ejes()},
        series: vs.map((v, j) => ({name: v, type: "line", smooth: true, symbol: "none", data: suav(ad.filter(x => x.variante === v).slice(0, k + 1).map(x => +x.retorno)), lineStyle: {width: 3, color: cc[j]}, itemStyle: {color: cc[j]}}))});
      const j0 = Math.max(0, i - nA), b0 = bd[j0], T0 = ["suave", "animado", "firme"], tc0 = ["#8FA7C6", "#7A1F3D", "#C9A96E"], xs0 = Array.from({length: 99}, (_, q) => (q + 1) / 100);
      if (i < nA && i === 0) g("d10b", {grid: {left: 40, right: 10, top: 40, bottom: 28}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, title: {text: "Creencia inicial del bandido sobre cada tono", top: 22, textStyle: {fontSize: 11, color: B.css("--suave")}},
        xAxis: {type: "category", data: xs0.map(x => x.toFixed(2)), ...ejes(), axisLabel: {interval: 19, color: B.css("--suave")}}, yAxis: {type: "value", ...ejes()},
        series: T0.map((t, q) => ({name: t, type: "line", smooth: true, symbol: "none", areaStyle: {opacity: .18, color: tc0[q]}, lineStyle: {width: 3, color: tc0[q]}, data: xs0.map(x => +betaPdf(x, +b0["a_" + t], +b0["b_" + t]).toFixed(3))}))});
      if (i < nA) { const fin = v => +ad.filter(x => x.variante === v)[k].retorno;
        return {narra: `Semana ${sem[k]} de uso. El agente <b>preentrenado</b> arranca arriba desde el primer día; el que empieza <b>desde cero</b> tarda en aprender. Por eso Bloom llega entrenado en simulación y se afina con el uso.`,
          kpis: [["Semana", sem[k]], ["Preentrenado", f2(fin(vs[0]), 1), cc[0]], ["Desde cero", f2(fin(vs[2]), 1), cc[2]]], linea: [1, 2]}; }
      const j = i - nA, b = bd[j], T = ["suave", "animado", "firme"], tc = ["#8FA7C6", "#7A1F3D", "#C9A96E"], xs = Array.from({length: 99}, (_, q) => (q + 1) / 100);
      g("d10b", {grid: {left: 40, right: 10, top: 40, bottom: 28}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, title: {text: `Creencia sobre cada tono, semana ${b.semana}`, top: 22, textStyle: {fontSize: 11, color: B.css("--suave")}},
        xAxis: {type: "category", data: xs.map(x => x.toFixed(2)), name: "prob. de cumplir", ...ejes(), axisLabel: {interval: 19, color: B.css("--suave")}}, yAxis: {type: "value", ...ejes()},
        series: T.map((t, q) => ({name: t, type: "line", smooth: true, symbol: "none", areaStyle: {opacity: .18, color: tc[q]}, lineStyle: {width: 3, color: tc[q]}, data: xs.map(x => +betaPdf(x, +b["a_" + t], +b["b_" + t]).toFixed(3))}))});
      const med = T.map(t => +b["a_" + t] / (+b["a_" + t] + +b["b_" + t])), best = T[med.indexOf(Math.max(...med))];
      return {narra: `Semana ${b.semana}. Cada curva es una distribución Beta: cuanto más alta y angosta, más seguro está el bandido. Hoy cree que el tono <b>${best}</b> es el que más se cumple (${f2(Math.max(...med) * 100, 0)} %).`,
        kpis: T.map((t, q) => [t, f2(med[q] * 100, 0) + " %", tc[q]]), linea: [4, 5, 6, 7]};
    }};
  }};

FASES[11] = {titulo: "El planificador aprende a colocar la semana", sub: "Fotos del entrenamiento de 25 000 semanas. Verde: la tarea se cumplió. Rosa: se colocó en un mal momento y no se cumplió.", archivo: "bloom/rl/planificador.py", ms: 1200,
  codigo: ["for tarea in flexibles:            # estudio, gym, hogar", "    s = estado(tarea, colocadas, escasez)", "    a = epsilon_greedy(Q[s], huecos_permitidos)  # 42 acciones", "    dia, franja = a // 6, a % 6", "    r = valor * cumple(dia, franja) - castigos", "    Q[s,a] += α*(r + γ*max(Q[s2]) - Q[s,a])"],
  async preparar(esc) {
    const p = await json(11, "repeticion_planificador.json"), F = p.fotos.qlearning;
    esc.innerHTML = `<div id="d11a"></div><div id="d11b" style="height:160px;margin-top:8px"></div>`;
    return {n: F.length, pintar(i) {
      const f = F[i], bl = p.fijos.map(b => ({...b, clase: "tenue"})).concat(f.traza.map(t => ({dia: t.dia, ini: t.ini, fin: t.fin, titulo: t.tarea, categoria: t.tipo, color: t.cumplio ? "#2E6B5E" : "#D9708C", clase: "ag"})));
      semanaH($("#d11a"), bl);
      g("d11b", {grid: {left: 44, right: 10, top: 20, bottom: 24}, xAxis: {type: "category", data: F.slice(0, i + 1).map(x => x.ep), ...ejes()}, yAxis: {type: "value", ...ejes()},
        series: [{type: "line", smooth: true, data: F.slice(0, i + 1).map(x => +x.m.retorno.toFixed(1)), lineStyle: {width: 3, color: "#7A1F3D"}, areaStyle: {opacity: .12}}, {type: "bar", data: F.slice(0, i + 1).map(x => x.m.sin_lugar), itemStyle: {color: "#C9A96E", opacity: .6}}]});
      const m = f.m;
      return {narra: i === 0 ? "Episodio 0, ε = 1: las tareas caen casi al azar, muchas a horas en que no se cumplen." : `Episodio ${f.ep}. ${m.cumplidas} de ${m.colocadas} tareas cumplidas y ${m.sin_lugar} sin lugar. ${i === F.length - 1 ? "Comparado con el inicio, más tareas caen donde la persona simulada sí cumple. Las rosas que quedan, sobre todo de noche entre semana, son el costo de una semana muy llena." : ""}`,
        kpis: [["Episodio", f.ep.toLocaleString("es-BO")], ["Retorno", f2(m.retorno, 1)], ["Cumplidas", `${m.cumplidas} / ${m.colocadas}`], ["Prob. media", f2(m.prob_media * 100, 0) + " %"]], linea: i === 0 ? [2] : [1, 2, 3, 4, 5]};
    }};
  }};

FASES[12] = {titulo: "Minería del historial y modelo en uso", sub: "Día a día: puntos, Isolation Forest marcando días atípicos y Holt pronosticando la semana siguiente. Al final, el análisis de sentimiento.", archivo: "bloom/mineria/analitica.py", ms: 500,
  codigo: ["iso = IsolationForest(contamination=0.08).fit(dias)", "atipico = iso.predict(dias) == -1", "holt = Holt(puntos, alpha=0.5, beta=0.3)", "pronostico = holt.forecast(7)", "s = sentimiento(texto)  # léxico, negaciones e intensificadores", "registrar_modelo(sha1, version)"],
  async preparar(esc) {
    const an = await csv(12, "anomalias.csv"), se = await csv(12, "sentimiento_prueba.csv"), paso = 4, nD = Math.ceil(an.length / paso), nS = Math.ceil(se.length / 4);
    esc.innerHTML = `<div id="d12a" style="height:300px"></div><div id="d12b" class="d12s"></div>`;
    const holt = (y, h = 7, a = .5, b = .3) => { let l = y[0], t = (y[1] ?? y[0]) - y[0]; y.forEach(v => { const l0 = l; l = a * v + (1 - a) * (l + t); t = b * (l - l0) + (1 - b) * t; }); return Array.from({length: h}, (_, k) => +(l + (k + 1) * t).toFixed(1)); };
    return {n: nD + 1 + nS, pintar(i) {
      const m = Math.min(an.length, (i + 1) * paso), d = an.slice(0, m), fx = d.map(x => x.fecha.slice(5)), pr = i >= nD ? holt(an.map(x => +x.puntos)) : [];
      g("d12a", {grid: {left: 40, right: 40, top: 30, bottom: 30}, legend: {top: 0, textStyle: {color: B.css("--suave")}}, tooltip: B.tooltip(),
        xAxis: {type: "category", data: fx.concat(pr.map((_, k) => "+" + (k + 1))), ...ejes()}, yAxis: [{type: "value", ...ejes()}, {type: "value", max: 1, ...ejes(), splitLine: {show: false}}],
        series: [{name: "Puntos", type: "line", smooth: true, symbol: "none", data: d.map(x => +x.puntos), lineStyle: {width: 2.5, color: "#7A1F3D"}},
          {name: "Atípico detectado", type: "scatter", symbolSize: 13, data: d.map((x, k) => x.anomalia_pred === "1" ? [k, +x.puntos] : null).filter(Boolean), itemStyle: {color: "#C0506A"}},
          {name: "Atípico real", type: "scatter", symbol: "emptyCircle", symbolSize: 20, data: d.map((x, k) => x.anomalia_real === "1" ? [k, +x.puntos] : null).filter(Boolean), itemStyle: {color: "#1F2A44"}},
          {name: "Puntaje de anomalía", type: "bar", yAxisIndex: 1, data: d.map(x => +(+x.puntaje_anomalia).toFixed(3)), itemStyle: {color: "#C9A96E", opacity: .35}},
          {name: "Pronóstico Holt", type: "line", data: Array(an.length - 1).fill(null).concat([+an.at(-1).puntos], pr), lineStyle: {type: "dashed", width: 3, color: "#5B4C9A"}, symbol: "circle"}]});
      const tp = d.filter(x => x.anomalia_pred === "1" && x.anomalia_real === "1").length, pp = d.filter(x => x.anomalia_pred === "1").length, rr = d.filter(x => x.anomalia_real === "1").length;
      if (i < nD) { $("#d12b").innerHTML = ""; return {narra: `Día ${m} del historial simulado. Isolation Forest aísla los días que se separan rápido del resto con cortes al azar: puntaje alto es raro. Los círculos vacíos son los días que la simulación marcó como atípicos.`,
        kpis: [["Días", m], ["Detectados", pp], ["Aciertos", `${tp} de ${rr}`]], linea: [0, 1]}; }
      if (i === nD) { $("#d12b").innerHTML = ""; return {narra: `Holt suaviza nivel y tendencia y proyecta los próximos 7 días (línea punteada). En la app esto alimenta el pronóstico de Progreso.`, kpis: [["Próximos 7 días", pr.map(x => f2(x, 0)).join(" · ")]], linea: [2, 3]}; }
      const j = i - nD - 1, vis = se.slice(0, (j + 1) * 4), ac = vis.filter(x => x.real === x.pred).length;
      $("#d12b").innerHTML = vis.slice(-12).map((x, k, arr) => `<div class="d12f ${k >= arr.length - 4 ? "nuevo" : ""} ${x.real === x.pred ? "ok" : "mal"}"><span>"${B.html(x.texto)}"</span><b style="color:${+x.puntaje > .15 ? "#2E6B5E" : +x.puntaje < -.15 ? "#C0506A" : "#8B6B4E"}">${f2(+x.puntaje, 2)}</b><span class="mini">${x.real === x.pred ? "acierta" : "falla"}</span></div>`).join("");
      B.entra("#d12b .nuevo", {x: 30, opacity: 0, stagger: .08, duration: .4});
      return {narra: "Sentimiento por léxico: suma pesos de palabras, invierte con negaciones como <i>no</i> o <i>nada</i> y amplifica con <i>muy</i>. Se compara con la etiqueta escrita a mano.", kpis: [["Frases", vis.length], ["Aciertos", `${ac} (${f2(ac / vis.length * 100, 0)} %)`]], linea: [4, 5]};
    }};
  }};
D.FASES = FASES;
})();
