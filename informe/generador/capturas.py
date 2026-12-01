"""Toma todas las capturas de pantalla del informe con la app corriendo en 127.0.0.1:5173.
Uso: python capturas.py [grupo]   grupos: login proceso fases coach"""
import asyncio, sys, os, json, requests
from playwright.async_api import async_playwright

B = "http://127.0.0.1:5173"
OUT = os.path.join(os.path.dirname(__file__), "..", "capturas")
os.makedirs(OUT, exist_ok=True)
MSG = []


async def nuevo(p, ancho=1440, alto=900, oscuro=False):
    b = await p.chromium.launch()
    pg = await b.new_page(viewport={"width": ancho, "height": alto}, device_scale_factor=1.5)
    pg.on("pageerror", lambda e: MSG.append("ERR " + str(e)))
    return b, pg


async def foto(pg, nombre, sel=None, espera=900, completa=False):
    await pg.wait_for_timeout(espera)
    ruta = os.path.join(OUT, nombre + ".png")
    if sel:
        await pg.add_style_tag(content="#barra{visibility:hidden !important}")
        el = await pg.query_selector(sel)
        caja = await pg.evaluate(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [r.top+scrollY, r.bottom+scrollY]}})()")
        y = caja[0] - 100
        while y < caja[1]:
            await pg.evaluate(f"scrollTo(0,{y})"); await pg.wait_for_timeout(450); y += 500
        await el.scroll_into_view_if_needed()
        await pg.wait_for_timeout(900)
        await el.screenshot(path=ruta)
        await pg.add_style_tag(content="#barra{visibility:visible !important}")
    else:
        await pg.screenshot(path=ruta, full_page=completa)
    print("ok", nombre)


async def ver(pg, sel, espera=1200):
    await pg.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block:'start'}})")
    await pg.wait_for_timeout(espera)


async def login(p):
    b, pg = await nuevo(p)
    await pg.goto(B + "/"); await pg.wait_for_timeout(2500)
    # el usuario real no aparece en el informe
    await pg.evaluate("""document.querySelectorAll('#usuarios *').forEach(e=>{ if(e.children.length===0 && e.textContent.trim()) e.textContent='Usuaria'});
      const s=document.querySelector('#saludo'); if(s) s.textContent='Hola, de nuevo';""")
    await foto(pg, "L01_login")
    await pg.click("#nuevo-perfil"); await pg.wait_for_timeout(1200)
    await pg.fill("#r-nombre", "Estudiante de ejemplo"); await pg.fill("#r-usuario", "ejemplo")
    await foto(pg, "L02_registro")
    await b.close()


async def proceso(p):
    b, pg = await nuevo(p)
    await pg.goto(B + "/proceso"); await pg.wait_for_timeout(4000)
    await foto(pg, "P01_inicio")
    await ver(pg, "#rl"); await foto(pg, "P02_componentes")
    for k in ["estado", "accion", "politica"]:
        el = await pg.query_selector(f'.nodo[data-k="{k}"]')
        if el:
            await el.click(); await pg.wait_for_timeout(700)
            await foto(pg, f"P02_componente_{k}", "#rl")
    await ver(pg, "#fases"); await foto(pg, "P03_fases_linea")
    # pestañas de una fase
    await pg.click('.hito[data-f="7"]'); await pg.wait_for_timeout(2500)
    for t in ["img", "met", "script", "hal", "bit"]:
        el = await pg.query_selector(f'[data-t="{t}"]')
        if el:
            await el.click(); await pg.wait_for_timeout(1500)
            await foto(pg, f"P04_fase07_{t}", "#fase-panel")
    await pg.click('[data-t="img"]'); await pg.wait_for_timeout(1200)
    await pg.click(".mini-img >> nth=0"); await pg.wait_for_timeout(1500)
    await foto(pg, "P05_lightbox")
    await pg.click("#lb-cerrar")
    # entrenamiento en vivo
    await ver(pg, "#vivo")
    await pg.select_option("#v-ep", "6000"); await pg.click("#v-iniciar")
    await pg.wait_for_timeout(9000); await foto(pg, "P06_vivo_inicio", "#vivo")
    await pg.wait_for_timeout(16000); await foto(pg, "P06_vivo_fin", "#vivo")
    # fotos del entrenamiento si existen
    el = await pg.query_selector("#fotos")
    if el:
        await foto(pg, "P07_fotos", "#fotos")
    # planificacion
    await ver(pg, "#plan"); await foto(pg, "P08_plan_inicio", "#plan")
    for op in ["examen", "evento"]:
        el = await pg.query_selector(f'#plan-ops [data-op="{op}"]')
        if el: await el.click()
    await pg.click("#plan-ir"); await pg.wait_for_timeout(5000)
    await foto(pg, "P08_plan_cambios", "#plan")
    await ver(pg, "#resultados"); await foto(pg, "P09_resultados", "#resultados")
    await ver(pg, "#conclusiones", 2500); await foto(pg, "P10_conclusiones", "#concl")
    for k in range(3):
        await pg.click(f'[data-pq="{k}"]'); await pg.wait_for_timeout(1200)
        el = await pg.query_selector("#g-porque")
        await foto(pg, f"P11_porque_{k}", "#conclusiones .tarjeta:has(#g-porque)")
    await foto(pg, "P12_matriz", "#conclusiones .r2:has(#g-matriz)")
    await pg.select_option("#cmp-b", "reglas"); await pg.wait_for_timeout(1000)
    await foto(pg, "P12_comparador_reglas", "#conclusiones .tarjeta:has(#g-cmp)")
    el = await pg.query_selector("#hallazgos")
    if el: await foto(pg, "P13_hallazgos", "#hallazgos")
    await ver(pg, "#bitacora", 2000); await foto(pg, "P14_bitacora", "#bitacora")
    await pg.click("#modo"); await pg.wait_for_timeout(1500)
    await pg.evaluate("scrollTo(0,0)"); await foto(pg, "P15_oscuro")
    await b.close()


async def extra(p):
    b, pg = await nuevo(p)
    await pg.goto(B + "/proceso"); await pg.wait_for_timeout(4000)
    await pg.click('.hito[data-f="7"]'); await pg.wait_for_timeout(2500)
    await pg.click('[data-t="cod"]'); await pg.wait_for_timeout(1500); await foto(pg, "P04_fase07_cod", "#fase-panel")
    for v, nom in [("0", "inicio"), ("9999", "fin")]:
        await pg.eval_on_selector("#foto-rango", f"e=>{{e.value=Math.min({v},e.max);e.dispatchEvent(new Event('input'))}}")
        await pg.wait_for_timeout(1800); await foto(pg, f"P07_fotos_{nom}", ".tarjeta:has(#foto)")
    await b.close()


async def fases(p):
    b, pg = await nuevo(p)
    await pg.goto(B + "/proceso"); await pg.wait_for_timeout(3500)
    for n in range(1, 13):
        await pg.click(f'.hito[data-f="{n}"]'); await pg.wait_for_timeout(3000)
        mx = int(await pg.eval_on_selector("#d-rango", "e=>e.max"))
        medio = max(1, mx // 2)
        for idx, nom in [(min(2, mx), "a"), (medio, "b"), (mx, "c")]:
            await pg.eval_on_selector("#d-rango", f"e=>{{e.value={idx};e.dispatchEvent(new Event('input'))}}")
            await pg.wait_for_timeout(1800)
            await foto(pg, f"F{n:02d}_demo_{nom}", ".demo", 200)
    await b.close()


async def coach(p):
    tok = requests.post(B + "/api/login", json={"uid": 1, "clave": "14682003"}).json()["token"]
    b, pg = await nuevo(p)
    await pg.goto(B + "/"); await pg.evaluate(f"sessionStorage.setItem('bloom_token','{tok}')")
    await pg.goto(B + "/coach"); await pg.wait_for_timeout(3500)
    await foto(pg, "C01_hoy")
    await foto(pg, "C01_hoy_completo", None, 500, True)
    await pg.click("#h-especial"); await pg.wait_for_timeout(1200)
    await pg.fill("#ex-causa", "Iglesia todo el día"); await foto(pg, "C02_dia_especial")
    await pg.evaluate("cerrarModal()")
    r = await pg.evaluate("fetch('/api/coach/probar',{method:'POST',headers:{'X-Token':sessionStorage.getItem('bloom_token'),'Content-Type':'application/json'},body:'{}'}).then(r=>r.json())")
    await pg.wait_for_timeout(2500); await foto(pg, "C03_aviso_pagina")
    await pg.evaluate("ir('semana')"); await pg.wait_for_timeout(3000)
    await foto(pg, "C04_semana"); await foto(pg, "C04_semana_completa", None, 500, True)
    await pg.click("#b-evento"); await pg.wait_for_timeout(1000); await foto(pg, "C05_evento"); await pg.evaluate("cerrarModal()")
    await pg.click("#b-examen"); await pg.wait_for_timeout(1500)
    if await pg.query_selector("#ex-mat"):
        opts = await pg.eval_on_selector("#ex-mat", "e=>[...e.options].map(o=>o.value)")
        if len(opts) > 1:
            await pg.select_option("#ex-mat", opts[1]); await pg.wait_for_timeout(1500)
            c = await pg.query_selector("[data-sf]")
            if c: await c.click()
    await foto(pg, "C06_examen"); await pg.evaluate("cerrarModal()")
    await ver(pg, "#actividades"); await foto(pg, "C07_actividades", "#actividades")
    await pg.click("#act-nueva"); await pg.wait_for_timeout(1000)
    await pg.fill("#ac-t", "Nueva pasantía de verano"); await pg.select_option("#ac-c", "pasantia")
    for i in [0, 2, 4]: await pg.click(f'[data-ad="{i}"]')
    await pg.fill("#ac-d", "2027-01-10"); await pg.fill("#ac-h", "2027-02-28")
    await foto(pg, "C08_actividad_nueva"); await pg.evaluate("cerrarModal()")
    await pg.evaluate("ir('estudio')"); await pg.wait_for_timeout(3500)
    await foto(pg, "C09_estudio"); await ver(pg, "#malla"); await foto(pg, "C10_malla", "#malla")
    s = await pg.query_selector("#suponer")
    if s:
        await s.click(); await pg.wait_for_timeout(1500); await foto(pg, "C10_malla_suponer", "#malla")
    # subir PDF y ver lectura en vivo
    pdf = "/mnt/user-data/outputs/Bloom/_privado/documentos_entregados/horario_mio2_2026.pdf"
    await pg.set_input_files("#up-oferta", pdf); await pg.wait_for_timeout(5500)
    await foto(pg, "C11_lectura_vivo")
    await pg.click("#lec-saltar"); await pg.wait_for_timeout(1500); await foto(pg, "C12_lectura_fin")
    await pg.click("#lec-ok"); await pg.wait_for_timeout(2500)
    await pg.evaluate("document.querySelectorAll('[data-m]').forEach(x=>x.checked=false)")
    await pg.click("#combinar"); await pg.wait_for_timeout(3500)
    await ver(pg, "#comb-info", 1500); await foto(pg, "C13_combinaciones")
    await foto(pg, "C13_combinacion_detalle", "#comb-detalle")
    await pg.click('[data-op="1"]'); await pg.wait_for_timeout(1500); await foto(pg, "C14_viernes_libre", "#comb-detalle")
    await pg.click('[data-op="0"]'); await pg.wait_for_timeout(1200)
    await pg.click(".gh-clase >> nth=0"); await pg.wait_for_timeout(2500); await foto(pg, "C15_evidencia"); await pg.evaluate("cerrarModal()")
    el = await pg.query_selector("#planb")
    if el: await foto(pg, "C16_plan_b", "#planb")
    await pg.click("#usar-horario"); await pg.wait_for_timeout(800); await foto(pg, "C17_usar_horario"); await pg.evaluate("cerrarModal()")
    await foto(pg, "C18_estudio_completo", None, 500, True)
    await pg.evaluate("ir('finanzas')"); await pg.wait_for_timeout(3000); await foto(pg, "C19_finanzas"); await foto(pg, "C19_finanzas_completa", None, 500, True)
    await pg.evaluate("ir('animo')"); await pg.wait_for_timeout(2500)
    for t in ["Hola", "Hoy estoy muy estresada con los parciales y no me alcanza el tiempo", "Me fue bien en la exposición, estoy feliz y agradecida"]:
        await pg.fill("#a-texto", t); await pg.click("#a-enviar"); await pg.wait_for_timeout(2600)
    await foto(pg, "C20_animo")
    await pg.evaluate("ir('progreso')"); await pg.wait_for_timeout(3500); await foto(pg, "C21_progreso"); await foto(pg, "C21_progreso_completo", None, 500, True)
    await pg.click("#p-registrar"); await pg.wait_for_timeout(1500); await foto(pg, "C22_dia_pasado"); await pg.evaluate("cerrarModal()")
    await pg.evaluate("ir('lab')"); await pg.wait_for_timeout(3500); await foto(pg, "C23_agente"); await foto(pg, "C23_agente_completo", None, 500, True)
    await pg.click('[data-sdq="5"]'); await pg.fill("#s-hora-q", "16"); await pg.dispatch_event("#s-hora-q", "input"); await pg.wait_for_timeout(1500)
    await foto(pg, "C24_simulador", ".r2:has(#g-sim)")
    await pg.evaluate("ir('ajustes')"); await pg.wait_for_timeout(2500); await foto(pg, "C25_ajustes_completo", None, 500, True)
    await pg.click("#b-modo"); await pg.wait_for_timeout(1500); await pg.evaluate("ir('hoy')"); await pg.wait_for_timeout(2500); await foto(pg, "C26_oscuro")
    await pg.click("#b-modo"); await pg.wait_for_timeout(800)
    await pg.click("#b-bloquear"); await pg.wait_for_timeout(1500); await foto(pg, "C27_bloqueo")
    await b.close()


async def main():
    g = sys.argv[1:] or ["login", "proceso", "fases", "coach"]
    async with async_playwright() as p:
        for x in g:
            await globals()[x](p)
    print("\n".join(MSG[-20:]))

asyncio.run(main())
