/* Bloom, version publicada de la vista Proceso (GitHub Pages).
   No hay servidor: las llamadas /api/... se leen de archivos JSON ya generados.
   El entrenamiento en vivo repite una corrida real grabada y la planificacion usa los 16 planes calculados con la tabla Q final. */
(() => {
  const base = new URL(".", document.currentScript.src.replace(/web\/js\/[^/]*$/, ""));
  const original = window.fetch.bind(window);
  const ruta = u => {
    const [p, q] = u.split("?");
    if (p === "/api/proceso/planificar") {
      const a = new URLSearchParams(q);
      const ev = JSON.parse(a.get("eventos") || "[]"), ex = JSON.parse(a.get("examenes") || "[]");
      const e = ev.some(x => x.titulo === "Evento") ? 1 : 0, s = ev.some(x => x.titulo === "Compromiso") ? 1 : 0;
      return `datos_estaticos/planes/e${e}s${s}x${ex.length ? 1 : 0}p${a.get("pasantia") === "0" ? 1 : 0}.json`;
    }
    if (p.startsWith("/api/")) return "datos_estaticos" + p + ".json";
    return p.replace(/^\//, "");
  };
  window.fetch = (u, o) => (typeof u === "string" && u.startsWith("/")) ? original(new URL(ruta(u), base), o) : original(u, o);

  /* EventSource falso: reproduce un entrenamiento real grabado, con la misma forma de mensajes del servidor. */
  window.EventSource = class {
    constructor(url) {
      this.cerrado = false;
      const n = (new URLSearchParams(url.split("?")[1])).get("episodios") || "12000";
      original(new URL(`datos_estaticos/entrenar_${n}.json`, base)).then(r => r.json()).then(cuadros => {
        let i = 0;
        const paso = () => {
          if (this.cerrado) return;
          if (i >= cuadros.length) { this.onmessage && this.onmessage({data: JSON.stringify({fin: true})}); return; }
          this.onmessage && this.onmessage({data: JSON.stringify(cuadros[i++])});
          setTimeout(paso, 160);
        };
        paso();
      }).catch(() => this.onerror && this.onerror());
    }
    close() { this.cerrado = true; }
  };

  document.addEventListener("DOMContentLoaded", () => {
    const aviso = document.createElement("div");
    aviso.style.cssText = "position:fixed;left:50%;bottom:12px;transform:translateX(-50%);z-index:50;max-width:min(92vw,720px);background:#1F2A44;color:#fff;padding:9px 16px;border-radius:14px;font:13px/1.4 DM Sans,sans-serif;box-shadow:0 6px 22px rgba(0,0,0,.25);text-align:center";
    aviso.innerHTML = "Versión publicada de solo lectura. El entrenamiento en vivo repite una corrida real grabada y la planificación usa los 16 planes calculados con la tabla Q final. La aplicación completa corre en la computadora de la usuaria.";
    const x = document.createElement("button"); x.textContent = "×"; x.style.cssText = "margin-left:12px;background:none;border:0;color:#fff;font-size:18px;cursor:pointer"; x.onclick = () => aviso.remove();
    aviso.appendChild(x); document.body.appendChild(aviso);
  });
})();
