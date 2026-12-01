"""Capturas anotadas: toma la pantalla y mide en el mismo instante la caja de cada elemento que se explica.
Despues dibuja un recuadro y un numero sobre cada uno. Los numeros se explican en el pie de la figura."""
import asyncio, os, json, requests
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

B = "http://127.0.0.1:5173"
D = os.path.join(os.path.dirname(__file__), "..", "capturas_anotadas")
os.makedirs(D, exist_ok=True)
ESC = 1.5
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
COL = (176, 74, 110)


def dibujar(ruta, cajas, salida):
    im = Image.open(ruta).convert("RGB")
    dr = ImageDraw.Draw(im)
    for n, (x, y, w, h) in enumerate(cajas, 1):
        if w <= 0 or h <= 0:
            continue
        x0, y0, x1, y1 = [v * ESC for v in (x - 4, y - 4, x + w + 4, y + h + 4)]
        x0, y0 = max(2, x0), max(2, y0)
        x1, y1 = min(im.width - 3, x1), min(im.height - 3, y1)
        dr.rounded_rectangle((x0, y0, x1, y1), radius=14, outline=COL, width=5)
        cx, cy = max(26, x0), max(26, y0)
        dr.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=(122, 31, 61), outline="white", width=4)
        t = str(n)
        tw = dr.textlength(t, font=F)
        dr.text((cx - tw / 2, cy - 18), t, fill="white", font=F)
    im.save(salida)


async def medir(pg, sels, base=None):
    return await pg.evaluate("""([sels, base]) => {
      const b = base ? document.querySelector(base).getBoundingClientRect() : {left: 0, top: 0};
      return sels.map(s => { const e = document.querySelector(s); if (!e) return [0,0,0,0];
        const r = e.getBoundingClientRect(); return [r.left - b.left, r.top - b.top, r.width, r.height]; }); }""", [sels, base])


async def toma(pg, nombre, sels, base=None):
    await pg.wait_for_timeout(1200)
    cr = os.path.join(D, nombre + "_crudo.png")
    if base:
        await pg.add_style_tag(content="#barra{visibility:hidden !important}")
        el = await pg.query_selector(base)
        await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(800)
        cajas = await medir(pg, sels, base)
        await el.screenshot(path=cr)
    else:
        cajas = await medir(pg, sels)
        await pg.screenshot(path=cr)
    dibujar(cr, cajas, os.path.join(D, nombre + ".png"))
    os.remove(cr)
    print("ok", nombre, sum(1 for c in cajas if c[2] > 0), "de", len(sels))


async def main():
    tok = requests.post(B + "/api/login", json={"uid": 1, "clave": "14682003"}).json()["token"]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=ESC)
        await pg.goto(B + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("""document.querySelectorAll('#usuarios *').forEach(e=>{ if(e.children.length===0 && e.textContent.trim()) e.textContent='Usuaria'});
          const s=document.querySelector('#saludo'); if(s) s.textContent='Hola, de nuevo';""")
        await toma(pg, "A01_login", ["#usuarios", "#clave", "#nuevo-perfil", "#ir-proceso", "#modo", "#mascota1"])
        await pg.goto(B + "/proceso"); await pg.wait_for_timeout(4000)
        await toma(pg, "A02_proceso_inicio", [".enlaces", ".hero h1", "#salir-proceso", "#modo", ".hero .btn"])
        await pg.click('.hito[data-f="7"]'); await pg.wait_for_timeout(3000)
        await pg.eval_on_selector("#d-rango", "e=>{e.value=Math.floor(e.max/2);e.dispatchEvent(new Event('input'))}"); await pg.wait_for_timeout(1500)
        await toma(pg, "A03_demo_partes", [".demo-cab h3", "#d-escena", ".demo-ahora", "#d-kpis", ".demo-codigo", ".demo-barra", "#d-tour"], ".demo")
        await pg.goto(B + "/"); await pg.evaluate(f"sessionStorage.setItem('bloom_token','{tok}')")
        await pg.goto(B + "/coach"); await pg.wait_for_timeout(3500)
        await toma(pg, "A04_hoy", ["#lateral", "#anillo", "#vasos", "#h-estudio", "#h-desp", "#h-especial", "#checks", "#masc-personal", "#h-coach"])
        await pg.evaluate("ir('semana')"); await pg.wait_for_timeout(3000)
        await toma(pg, "A05_semana", ["#sem-ant", "#b-examen", "#b-evento", "#b-reorg", "#leyenda", "#semana", "#t-pasantia"])
        await pg.evaluate("ir('estudio')"); await pg.wait_for_timeout(3500)
        await toma(pg, "A06_estudio", ["#e-mencion", "#e-kpis", "#malla", "#suponer"])
        await pg.evaluate("document.querySelectorAll('[data-m]').forEach(x=>x.checked=false)")
        await pg.evaluate("document.querySelector('#oferta').value='oferta_2-2026'; document.querySelector('#oferta').dispatchEvent(new Event('change'))"); await pg.wait_for_timeout(1500)
        await pg.click("#combinar"); await pg.wait_for_timeout(3500)
        await pg.evaluate("document.querySelector('#comb-info').scrollIntoView({block:'start'})"); await pg.wait_for_timeout(1200)
        await toma(pg, "A07_combinaciones", ["#comb-info", "#comb-validacion", "#comb-tabs", "#comb-grilla", ".tabla.insc", "#copiar-insc", "#usar-horario"])
        await pg.evaluate("ir('animo')"); await pg.wait_for_timeout(2500)
        await pg.fill("#a-texto", "Estoy cansada, dormí poco por el informe"); await pg.click("#a-enviar"); await pg.wait_for_timeout(3500)
        await pg.evaluate("scrollTo(0,0)")
        await toma(pg, "A08_animo", ["#chat", "#a-texto", "#a-rapidas", "#a-emoji", "#a-termo", "#a-detecta", "#masc-animo"])
        await pg.evaluate("ir('lab')"); await pg.wait_for_timeout(3500)
        await toma(pg, "A09_agente", ["#l-probar", "#l-estado", "#g-q", "#l-dec", "#g-tonos"])
        await pg.evaluate("ir('progreso')"); await pg.wait_for_timeout(3500)
        await toma(pg, "A10_progreso", ["#p-kpis", "#g-puntos", "#g-cal", "#g-radar"])
        await b.close()

asyncio.run(main())
