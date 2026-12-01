/* Bloom: utilidades comunes de interfaz. Sin dependencias externas ni internet. */
const B = window.B = {};

B.token = () => sessionStorage.getItem("bloom_token");
B.api = async (ruta, opciones = {}) => {
  const o = {headers: {"X-Token": B.token() || ""}, ...opciones};
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch(ruta, o);
  if (r.status === 401 && ruta !== "/api/login" && ruta !== "/api/desbloquear") {
    const j = await r.json().catch(() => ({}));
    if (j.error === "sesion") { sessionStorage.removeItem("bloom_token"); location.href = "/"; }
    return j;
  }
  return r.json();
};

B.tema = (paleta, modo) => {
  const h = document.documentElement;
  if (paleta) h.dataset.paleta = paleta;
  if (modo) h.dataset.modo = modo;
  localStorage.setItem("bloom_tema", JSON.stringify({paleta: h.dataset.paleta, modo: h.dataset.modo}));
  document.dispatchEvent(new CustomEvent("tema"));
};
(() => { try { const t = JSON.parse(localStorage.getItem("bloom_tema") || "{}"); B.tema(t.paleta || "rosa", t.modo || "claro"); } catch (e) { B.tema("rosa", "claro"); } })();
B.css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

/* Animación de entrada segura: siempre termina visible aunque se repita a mitad de camino. */
B.entra = (sel, vars = {}) => {
  if (!window.gsap) return;
  const t = gsap.utils.toArray(sel); if (!t.length) return;
  gsap.killTweensOf(t);
  const desde = {}, fin = {opacity: 1, x: 0, y: 0, scale: 1, rotate: 0, clearProps: "opacity,transform"};
  for (const [k, v] of Object.entries(vars)) { if (["x", "y", "scale", "opacity", "rotate"].includes(k)) desde[k] = v; else if (k !== "clearProps") fin[k] = v; }
  return gsap.fromTo(t, desde, fin);
};

/* luz que sigue al cursor y brillo dentro de las tarjetas */
B.efectos = () => {
  if (!document.querySelector(".fondo-vivo")) document.body.insertAdjacentHTML("afterbegin", '<div class="fondo-vivo"></div><div id="luz"></div><canvas id="burbujas"></canvas>');
  const luz = document.getElementById("luz");
  let lx = innerWidth / 2, ly = innerHeight / 3, tx = lx, ty = ly;
  addEventListener("pointermove", e => {
    tx = e.clientX; ty = e.clientY;
    const t = e.target.closest && e.target.closest(".tarjeta");
    if (t) { const r = t.getBoundingClientRect(); t.style.setProperty("--mx", (e.clientX - r.left) + "px"); t.style.setProperty("--my", (e.clientY - r.top) + "px"); }
  }, {passive: true});
  (function anima() { lx += (tx - lx) * .08; ly += (ty - ly) * .08; luz.style.transform = `translate(${lx - 310}px,${ly - 310}px)`; requestAnimationFrame(anima); })();
  B.burbujas();
  document.addEventListener("pointerdown", e => {
    const b = e.target.closest(".btn"); if (!b) return;
    const r = b.getBoundingClientRect(), s = document.createElement("span"), d = Math.max(r.width, r.height);
    s.className = "onda"; s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    b.appendChild(s); setTimeout(() => s.remove(), 650);
  });
};

/* burbujas suaves que se apartan del mouse */
B.burbujas = () => {
  const c = document.getElementById("burbujas"), x = c.getContext("2d");
  let W, H, m = {x: -999, y: -999};
  const bs = [];
  const tam = () => { W = c.width = innerWidth * devicePixelRatio; H = c.height = innerHeight * devicePixelRatio; c.style.width = innerWidth + "px"; c.style.height = innerHeight + "px"; };
  tam(); addEventListener("resize", tam);
  addEventListener("pointermove", e => { m = {x: e.clientX * devicePixelRatio, y: e.clientY * devicePixelRatio}; }, {passive: true});
  for (let i = 0; i < 26; i++) bs.push({x: Math.random() * W, y: Math.random() * H, r: (8 + Math.random() * 42) * devicePixelRatio, vx: (Math.random() - .5) * .25, vy: -.15 - Math.random() * .35, f: Math.random() * 6});
  (function paso() {
    x.clearRect(0, 0, W, H);
    const col = B.css("--acento") || "#F4C7D3", col2 = B.css("--acento2") || "#DCCFF2";
    const osc = document.documentElement.dataset.modo === "oscuro";
    bs.forEach((b, i) => {
      const dx = b.x - m.x, dy = b.y - m.y, d = Math.hypot(dx, dy), lim = 160 * devicePixelRatio;
      if (d < lim) { b.vx += dx / d * .35; b.vy += dy / d * .35; }
      b.vx *= .97; b.vy = b.vy * .97 - .012; b.f += .01;
      b.x += b.vx + Math.sin(b.f) * .2; b.y += b.vy;
      if (b.y < -b.r * 2) { b.y = H + b.r; b.x = Math.random() * W; }
      if (b.x < -b.r) b.x = W + b.r; if (b.x > W + b.r) b.x = -b.r;
      const g = x.createRadialGradient(b.x - b.r * .35, b.y - b.r * .35, b.r * .1, b.x, b.y, b.r);
      g.addColorStop(0, osc ? "rgba(255,255,255,.18)" : "rgba(255,255,255,.95)");
      g.addColorStop(.6, (i % 2 ? col : col2) + (osc ? "33" : "88"));
      g.addColorStop(1, (i % 2 ? col : col2) + "00");
      x.beginPath(); x.arc(b.x, b.y, b.r, 0, 7); x.fillStyle = g; x.fill();
      x.lineWidth = devicePixelRatio; x.strokeStyle = osc ? "rgba(255,255,255,.08)" : "rgba(255,255,255,.6)"; x.stroke();
    });
    requestAnimationFrame(paso);
  })();
};

/* inclinacion 3D de tarjetas al pasar el mouse */
B.inclinar = (sel = ".tarjeta.alzar") => {
  document.querySelectorAll(sel).forEach(t => {
    if (t.dataset.incl) return; t.dataset.incl = 1;
    t.addEventListener("pointermove", e => {
      const r = t.getBoundingClientRect(), px = (e.clientX - r.left) / r.width - .5, py = (e.clientY - r.top) / r.height - .5;
      t.style.transform = `perspective(900px) rotateY(${px * 6}deg) rotateX(${-py * 6}deg) translateY(-3px)`;
    });
    t.addEventListener("pointerleave", () => { t.style.transform = ""; });
  });
};

B.aviso = (titulo, texto, acciones = [], ms = 6000) => {
  let cont = document.getElementById("avisos");
  if (!cont) { cont = document.createElement("div"); cont.id = "avisos"; document.body.appendChild(cont); }
  const d = document.createElement("div"); d.className = "aviso";
  d.innerHTML = `<b>${titulo}</b><div class="mini suave" style="margin-top:4px">${texto}</div>`;
  if (acciones.length) {
    const a = document.createElement("div"); a.className = "acciones";
    acciones.forEach(([et, fn, sec]) => { const b = document.createElement("button"); b.className = "btn peq" + (sec ? " sec" : ""); b.textContent = et; b.onclick = () => { fn(); cerrar(); }; a.appendChild(b); });
    d.appendChild(a);
  }
  cont.appendChild(d);
  const cerrar = () => { if (window.gsap) gsap.to(d, {x: 60, opacity: 0, duration: .35, onComplete: () => d.remove()}); else d.remove(); };
  if (window.gsap) gsap.fromTo(d, {x: 80, opacity: 0}, {x: 0, opacity: 1, duration: .6, ease: "back.out(1.6)"});
  if (ms) setTimeout(cerrar, ms);
  return cerrar;
};

B.sonar = archivo => { if (!archivo) return; const a = new Audio("/audio/" + archivo); a.volume = .9; a.play().catch(() => {}); };

/* tema para ECharts a partir de la paleta activa */
B.colores = () => [B.css("--pri"), B.css("--pri2"), B.css("--oro"), "#9B86C9", "#8FA7C6", "#D98BA3", "#8FB39A", "#8B6B4E"];
B.ejes = () => ({axisLine: {lineStyle: {color: B.css("--borde")}}, axisLabel: {color: B.css("--suave"), fontFamily: "DM Sans"},
  splitLine: {lineStyle: {color: B.css("--borde"), type: "dashed"}}});
B.tooltip = () => ({trigger: "axis", backgroundColor: B.css("--sup-solida"), borderColor: B.css("--borde"), textStyle: {color: B.css("--texto"), fontFamily: "DM Sans"},
  extraCssText: "border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.15)"});
B.graficos = {};
B.grafico = (id, opcion) => {
  const el = document.getElementById(id); if (!el || !window.echarts) return;
  let g = echarts.getInstanceByDom(el) || echarts.init(el, null, {renderer: "canvas"});
  g.setOption(Object.assign({color: B.colores(), textStyle: {fontFamily: "DM Sans", color: B.css("--texto")}, animationDuration: 900, animationEasing: "cubicOut"}, opcion), true);
  B.graficos[id] = g; return g;
};
addEventListener("resize", () => Object.values(B.graficos).forEach(g => g.resize()));

B.html = (s) => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
B.fechaLarga = f => new Date(f + "T12:00").toLocaleDateString("es-BO", {weekday: "long", day: "numeric", month: "long"});
B.DIAS = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"];
B.DIAS_TXT = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
B.min = h => { const [a, b] = h.split(":").map(Number); return a * 60 + b; };

/* iconos de linea propios, sin emojis */
B.ico = (n, t = 20) => {
  const p = {
    hoy: '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
    semana: '<rect x="3" y="4.5" width="18" height="16" rx="4"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><circle cx="8.5" cy="14.5" r="1"/><circle cx="12" cy="14.5" r="1"/><circle cx="15.5" cy="14.5" r="1"/>',
    estudio: '<path d="M2.5 8.5 12 4l9.5 4.5L12 13 2.5 8.5Z"/><path d="M6.5 10.5v4.5c0 1.6 2.5 3 5.5 3s5.5-1.4 5.5-3v-4.5"/><path d="M21.5 8.5v5"/>',
    finanzas: '<rect x="2.5" y="6" width="19" height="13" rx="3.5"/><path d="M2.5 10.5h19"/><circle cx="16.5" cy="15" r="1.6"/>',
    animo: '<path d="M12 20.5s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.6a4.3 4.3 0 0 1 7.5 2.9c0 5.4-7.5 10-7.5 10Z"/>',
    progreso: '<path d="M3.5 20.5h17"/><path d="M5.5 16.5l4-5 3.5 3 5.5-7"/><circle cx="18.5" cy="7.5" r="1.4"/>',
    lab: '<path d="M9.5 3h5M10.5 3v5.5L5 18.5a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3L13.5 8.5V3"/><path d="M7.5 14.5h9"/>',
    ajustes: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/>',
    agua: '<path d="M12 3s6 6.4 6 11a6 6 0 0 1-12 0c0-4.6 6-11 6-11Z"/><path d="M9 14.5a3 3 0 0 0 3 3"/>',
    luna: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"/>',
    candado: '<rect x="4.5" y="10.5" width="15" height="10.5" rx="3"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    mas: '<path d="M12 5v14M5 12h14"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    campana: '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15l1.5-2Z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    proceso: '<circle cx="5.5" cy="12" r="2.5"/><circle cx="18.5" cy="5.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/><path d="M8 11l8-4.5M8 13l8 4.5"/>',
    salir: '<path d="M15 4.5h3a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2h-3"/><path d="M10 16.5 14.5 12 10 7.5M14.5 12H4"/>',
    sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
    estrella: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
    reloj: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>', subir: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 15.5v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
    reproducir: '<path d="M7 4.5v15l12-7.5-12-7.5Z"/>', basura: '<path d="M4 7h16M9.5 7V4.5h5V7M6 7l1 13h10l1-13"/>',
  }[n] || "";
  return `<svg width="${t}" height="${t}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
};
