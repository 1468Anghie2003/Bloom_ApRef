/* Mascotas interactivas en SVG con volumen: Canela, cocker con polera rayada rosa, y Nacho, caniche crema con arnes azul marino.
   Siguen al mouse con la mirada y la cabeza, parpadean, mueven la cola y reaccionan al clic. */
(() => {
  const defs = (id) => `
  <defs>
    <radialGradient id="${id}piel" cx="40%" cy="30%" r="75%"><stop offset="0" stop-color="var(--p1)"/><stop offset=".65" stop-color="var(--p2)"/><stop offset="1" stop-color="var(--p3)"/></radialGradient>
    <radialGradient id="${id}oreja" cx="35%" cy="25%" r="85%"><stop offset="0" stop-color="var(--o1)"/><stop offset="1" stop-color="var(--o2)"/></radialGradient>
    <radialGradient id="${id}ojo" cx="35%" cy="30%" r="70%"><stop offset="0" stop-color="#5a3a2e"/><stop offset=".55" stop-color="#22140f"/><stop offset="1" stop-color="#0d0705"/></radialGradient>
    <radialGradient id="${id}nariz" cx="35%" cy="30%" r="70%"><stop offset="0" stop-color="#6b4b45"/><stop offset="1" stop-color="#1c1210"/></radialGradient>
    <radialGradient id="${id}mejilla" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#F4A9BE" stop-opacity=".75"/><stop offset="1" stop-color="#F4A9BE" stop-opacity="0"/></radialGradient>
    <linearGradient id="${id}ropa" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--r1)"/><stop offset="1" stop-color="var(--r2)"/></linearGradient>
    <pattern id="${id}rayas" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(0)">
      <rect width="14" height="14" fill="#F7C6D4"/><rect width="14" height="6" y="0" fill="#fff" opacity=".9"/></pattern>
    <filter id="${id}sombra" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#5a2a3a" flood-opacity=".25"/></filter>
    <filter id="${id}suave"><feGaussianBlur stdDeviation="1.2"/></filter>
  </defs>`;

  const ojo = (id, x, y) => `
    <g class="ojo" transform="translate(${x} ${y})">
      <ellipse rx="11" ry="12" fill="#fff"/>
      <g class="pupila"><ellipse rx="8.2" ry="9" fill="url(#${id}ojo)"/><circle cx="-3" cy="-3.5" r="3" fill="#fff"/><circle cx="3" cy="3" r="1.2" fill="#fff" opacity=".8"/></g>
      <ellipse class="parpado" rx="12" ry="0" fill="var(--p2)"/>
    </g>`;

  const cocker = (id) => `
  <svg viewBox="0 0 220 240" class="mascota-svg" style="--p1:#F2C48D;--p2:#D9994F;--p3:#A86A2F;--o1:#C98340;--o2:#8A4E1E;--r1:#F7C6D4;--r2:#E79AB2">
    ${defs(id)}
    <ellipse cx="110" cy="228" rx="62" ry="8" fill="#000" opacity=".12" class="sombra-piso"/>
    <g class="cola" style="transform-origin:160px 175px"><path d="M158 178c18-6 30-22 34-38 2-6-6-8-8-2-5 13-14 24-30 30z" fill="url(#${id}oreja)"/>
      <path d="M180 142c6-6 12-4 12 2" stroke="#8A4E1E" stroke-width="3" fill="none" stroke-linecap="round"/></g>
    <g class="cuerpo" filter="url(#${id}sombra)">
      <ellipse cx="110" cy="182" rx="56" ry="44" fill="url(#${id}piel)"/>
      <path d="M58 168c4-22 26-34 52-34s48 12 52 34l2 22c-14 14-34 20-54 20s-40-6-54-20z" fill="url(#${id}rayas)"/>
      <path d="M58 168c4-22 26-34 52-34s48 12 52 34l2 22c-14 14-34 20-54 20s-40-6-54-20z" fill="url(#${id}ropa)" opacity=".35"/>
      <path d="M86 138c8 8 40 8 48 0" stroke="#E07C9C" stroke-width="5" fill="none" stroke-linecap="round"/>
      <ellipse cx="82" cy="218" rx="16" ry="10" fill="url(#${id}piel)"/><ellipse cx="138" cy="218" rx="16" ry="10" fill="url(#${id}piel)"/>
      <path d="M76 220h4M84 221h4M132 221h4M140 220h4" stroke="#A86A2F" stroke-width="1.6" stroke-linecap="round"/>
    </g>
    <g class="cabeza" style="transform-origin:110px 120px">
      <g class="oreja izq" style="transform-origin:58px 70px"><path d="M60 62c-26 6-34 46-28 74 4 18 26 22 34 6 8-18 10-52 2-74z" fill="url(#${id}oreja)"/>
        <path d="M40 92c-2 12 0 26 4 36M48 84c-2 14 0 30 4 42" stroke="#7a4218" stroke-width="2" fill="none" opacity=".5" stroke-linecap="round"/></g>
      <g class="oreja der" style="transform-origin:162px 70px"><path d="M160 62c26 6 34 46 28 74-4 18-26 22-34 6-8-18-10-52-2-74z" fill="url(#${id}oreja)"/>
        <path d="M180 92c2 12 0 26-4 36M172 84c2 14 0 30-4 42" stroke="#7a4218" stroke-width="2" fill="none" opacity=".5" stroke-linecap="round"/></g>
      <ellipse cx="110" cy="92" rx="52" ry="50" fill="url(#${id}piel)" filter="url(#${id}sombra)"/>
      <path d="M78 52c10-14 54-14 64 0-10-4-20-6-32-6s-22 2-32 6z" fill="#E9B678" opacity=".8"/>
      <ellipse cx="110" cy="116" rx="30" ry="22" fill="#F6D6AE"/>
      <ellipse cx="76" cy="112" rx="12" ry="8" fill="url(#${id}mejilla)"/><ellipse cx="144" cy="112" rx="12" ry="8" fill="url(#${id}mejilla)"/>
      ${ojo(id, 88, 88)}${ojo(id, 132, 88)}
      <path d="M78 72c5-4 12-5 18-2M124 70c6-3 13-2 18 2" stroke="#8A4E1E" stroke-width="2.4" fill="none" stroke-linecap="round" class="cejas"/>
      <ellipse cx="110" cy="108" rx="9" ry="6.5" fill="url(#${id}nariz)"/><ellipse cx="107" cy="106" rx="3" ry="1.6" fill="#fff" opacity=".55"/>
      <path class="boca" d="M110 114v5M110 119c-4 5-10 5-13 1M110 119c4 5 10 5 13 1" stroke="#5b3426" stroke-width="2" fill="none" stroke-linecap="round"/>
      <path class="lengua" d="M105 122c0 8 10 8 10 0z" fill="#E86F8F" opacity="0"/>
      <g class="mono" transform="translate(140 46) rotate(18)"><path d="M0 0c-8-8-18-2-12 6 6 6 12 0 12-6zM0 0c8-8 18-2 12 6-6 6-12 0-12-6z" fill="#E07C9C"/><circle r="4" fill="#C9557A"/></g>
    </g>
  </svg>`;

  const caniche = (id) => `
  <svg viewBox="0 0 220 240" class="mascota-svg" style="--p1:#FFF6E6;--p2:#F1DFC2;--p3:#D8BE97;--o1:#F7E9D2;--o2:#DCC39C;--r1:#2B3A5E;--r2:#1F2A44">
    ${defs(id)}
    <ellipse cx="110" cy="228" rx="60" ry="8" fill="#000" opacity=".12" class="sombra-piso"/>
    <g class="cola" style="transform-origin:160px 170px"><path d="M156 172c10-10 16-20 18-30" stroke="url(#${id}oreja)" stroke-width="7" stroke-linecap="round" fill="none"/>
      <circle cx="176" cy="136" r="15" fill="url(#${id}piel)"/><circle cx="170" cy="130" r="6" fill="#fff" opacity=".5"/></g>
    <g class="cuerpo" filter="url(#${id}sombra)">
      ${[[70, 182, 26], [98, 196, 28], [128, 194, 28], [150, 178, 24], [110, 168, 34], [82, 160, 20], [140, 158, 20]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id}piel)"/>`).join("")}
      <path d="M74 152c20 14 52 14 72 0" stroke="url(#${id}ropa)" stroke-width="11" fill="none" stroke-linecap="round"/>
      <path d="M80 170c18 10 42 10 60 0" stroke="url(#${id}ropa)" stroke-width="9" fill="none" stroke-linecap="round"/>
      <rect x="102" y="152" width="16" height="22" rx="5" fill="url(#${id}ropa)"/><circle cx="110" cy="176" r="6" fill="#C9A96E" stroke="#9a7c44" stroke-width="1.5"/>
      ${[[78, 218], [142, 218]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="14" fill="url(#${id}piel)"/><circle cx="${x - 4}" cy="${y - 4}" r="5" fill="#fff" opacity=".45"/>`).join("")}
    </g>
    <g class="cabeza" style="transform-origin:110px 120px">
      <g class="oreja izq" style="transform-origin:62px 76px">${[[52, 86, 18], [46, 108, 18], [50, 130, 16], [60, 74, 16]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id}oreja)"/>`).join("")}</g>
      <g class="oreja der" style="transform-origin:158px 76px">${[[168, 86, 18], [174, 108, 18], [170, 130, 16], [160, 74, 16]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id}oreja)"/>`).join("")}</g>
      <ellipse cx="110" cy="96" rx="46" ry="46" fill="url(#${id}piel)" filter="url(#${id}sombra)"/>
      ${[[110, 44, 22], [88, 50, 18], [132, 50, 18], [76, 62, 14], [144, 62, 14], [100, 36, 14], [122, 36, 14]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id}piel)"/>`).join("")}
      <circle cx="102" cy="34" r="6" fill="#fff" opacity=".55"/>
      <ellipse cx="110" cy="120" rx="26" ry="20" fill="#FFF8EC"/>
      <ellipse cx="78" cy="114" rx="11" ry="7" fill="url(#${id}mejilla)"/><ellipse cx="142" cy="114" rx="11" ry="7" fill="url(#${id}mejilla)"/>
      ${ojo(id, 90, 94)}${ojo(id, 130, 94)}
      <ellipse cx="110" cy="113" rx="8.5" ry="6" fill="url(#${id}nariz)"/><ellipse cx="107" cy="111" rx="3" ry="1.5" fill="#fff" opacity=".55"/>
      <path class="boca" d="M110 119v4M110 123c-4 5-9 5-12 1M110 123c4 5 9 5 12 1" stroke="#6b4a3a" stroke-width="2" fill="none" stroke-linecap="round"/>
      <path class="lengua" d="M105 126c0 8 10 8 10 0z" fill="#E86F8F" opacity="0"/>
      <g transform="translate(70 62) rotate(-14)"><rect x="-3" y="-3" width="26" height="9" rx="4.5" fill="#1F2A44"/><circle cx="23" cy="1.5" r="3.5" fill="#C9A96E"/></g>
    </g>
  </svg>`;

  // Annia: cachorra naranja, de pelo esponjoso y orejas paradas. Usa el cuerpo del caniche con otra paleta y otras orejas.
  const annia = (id) => caniche(id)
    .replace("--p1:#FFF6E6;--p2:#F1DFC2;--p3:#D8BE97;--o1:#F7E9D2;--o2:#DCC39C;--r1:#2B3A5E;--r2:#1F2A44", "--p1:#FFE2C2;--p2:#F6A65E;--p3:#D9772E;--o1:#F7B57A;--o2:#C8642A;--r1:#E07A9A;--r2:#B04A6E")
    .replace(/<g class="oreja izq"[\s\S]*?<\/g>/, `<g class="oreja izq" style="transform-origin:72px 60px"><path d="M60 70 L66 26 L96 56 Z" fill="url(#${id}oreja)"/><path d="M68 62 L70 40 L86 56 Z" fill="#FFD7C8"/></g>`)
    .replace(/<g class="oreja der"[\s\S]*?<\/g>/, `<g class="oreja der" style="transform-origin:148px 60px"><path d="M160 70 L154 26 L124 56 Z" fill="url(#${id}oreja)"/><path d="M152 62 L150 40 L134 56 Z" fill="#FFD7C8"/></g>`);

  const FRASES = {
    annia: ["Cuéntame, te escucho.", "Respira conmigo un ratito.", "Lo estás haciendo mejor de lo que crees.", "Un abrazo esponjoso para ti.", "Hoy también cuenta, aunque sea poquito."],
    cocker: ["Guau, hoy vamos bien.", "Un vasito de agua y seguimos.", "Me encanta cuando marcas una tarea.", "Estoy orgullosa de ti.", "Paseo despues del estudio, trato hecho."],
    caniche: ["Media hora de estudio y te sigo aplaudiendo.", "Deep Learning nos espera.", "Revisa tu malla, hay materias desbloqueadas.", "Plan B listo por si se llena el cupo.", "Que no se te pase el sorteo."],
  };

  let n = 0;
  B.mascota = (cont, tipo = "cocker", nombre = "Canela", frases) => {
    const id = "m" + (n++);
    const el = typeof cont === "string" ? document.querySelector(cont) : cont;
    el.classList.add("mascota");
    el.innerHTML = `<div class="globo oculto"></div>${tipo === "cocker" ? cocker(id) : tipo === "annia" ? annia(id) : caniche(id)}<div class="nombre-mascota firma">${B.html(nombre)}</div>`;
    const svg = el.querySelector("svg"), cab = svg.querySelector(".cabeza"), pup = svg.querySelectorAll(".pupila"),
      par = svg.querySelectorAll(".parpado"), cola = svg.querySelector(".cola"), globo = el.querySelector(".globo"), oz = svg.querySelectorAll(".oreja"),
      lengua = svg.querySelector(".lengua");
    const lista = frases || FRASES[tipo];
    let objetivo = {x: 0, y: 0}, act = {x: 0, y: 0};
    addEventListener("pointermove", e => {
      const r = svg.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height * .4;
      const dx = e.clientX - cx, dy = e.clientY - cy, d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / 400);
      objetivo = {x: dx / d * k, y: dy / d * k};
    }, {passive: true});
    let t0 = performance.now(), alegre = 0;
    (function vivir(t) {
      act.x += (objetivo.x - act.x) * .1; act.y += (objetivo.y - act.y) * .1;
      pup.forEach(p => p.setAttribute("transform", `translate(${act.x * 3.6} ${act.y * 3.4})`));
      cab.style.transform = `rotate(${act.x * 7}deg) translate(${act.x * 4}px,${act.y * 3}px)`;
      const w = Math.sin((t - t0) / (alegre > t ? 70 : 260)) * (alegre > t ? 26 : 10);
      cola.style.transform = `rotate(${w}deg)`;
      oz.forEach((o, i) => { o.style.transform = `rotate(${Math.sin((t - t0) / 900 + i) * 2 + (i ? -1 : 1) * act.x * -3}deg)`; });
      lengua.setAttribute("opacity", alegre > t ? 1 : 0);
      requestAnimationFrame(vivir);
    })(t0);
    const parpadear = () => {
      par.forEach(p => { p.setAttribute("ry", 13); setTimeout(() => p.setAttribute("ry", 0), 130); });
      setTimeout(parpadear, 2500 + Math.random() * 3500);
    };
    setTimeout(parpadear, 1500);
    const decir = (txt, ms = 3200) => {
      globo.textContent = txt; globo.classList.remove("oculto");
      if (window.gsap) gsap.fromTo(globo, {scale: .6, opacity: 0, y: 10}, {scale: 1, opacity: 1, y: 0, duration: .5, ease: "back.out(2)"});
      clearTimeout(globo._t); globo._t = setTimeout(() => globo.classList.add("oculto"), ms);
    };
    const feliz = () => {
      alegre = performance.now() + 1800;
      if (window.gsap) gsap.fromTo(svg, {y: 0}, {y: -18, duration: .22, yoyo: true, repeat: 3, ease: "power2.out"});
      for (let i = 0; i < 6; i++) {
        const c = document.createElement("span"); c.className = "corazon"; c.innerHTML = B.ico("animo", 16);
        c.style.left = (40 + Math.random() * 20) + "%"; el.appendChild(c);
        c.animate([{transform: "translate(0,0) scale(.4)", opacity: 1}, {transform: `translate(${(Math.random() - .5) * 120}px,-${90 + Math.random() * 60}px) scale(1.1)`, opacity: 0}],
          {duration: 1300 + Math.random() * 500, easing: "cubic-bezier(.2,.8,.2,1)"}).onfinish = () => c.remove();
      }
    };
    svg.addEventListener("click", () => { feliz(); decir(lista[Math.floor(Math.random() * lista.length)]); });
    svg.addEventListener("pointerenter", () => { alegre = performance.now() + 900; });
    return {decir, feliz, el};
  };
})();
