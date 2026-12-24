#!/usr/bin/env python3
"""Genera la web estática de Factúralo en dist/ a partir de data/*.json.

Uso: python3 build.py            -> construye dist/
     python3 build.py --base URL -> usa otra URL base (para el sitemap y las canónicas)
"""
import html, json, shutil, sys, datetime
from pathlib import Path

RAIZ = Path(__file__).parent
DIST = RAIZ / "dist"
CFG = json.loads((RAIZ / "config.json").read_text())
if "--base" in sys.argv:
    CFG["base_url"] = sys.argv[sys.argv.index("--base") + 1]
BASE = CFG["base_url"].rstrip("/")
PAISES = json.loads((RAIZ / "data/paises.json").read_text())
HERR = json.loads((RAIZ / "data/herramientas.json").read_text())
HERR_M = {h["modo"]: h for h in HERR}
pct = lambda v: f"{v:g}".replace(".", ",")  # 11.5 → «11,5»
e = lambda s: html.escape(str(s), quote=True)
HOY = datetime.date.today().isoformat()

HREFLANG = {p["slug"]: p["locale"] for p in PAISES}


def cabeza(titulo, desc, ruta, nivel, extra=""):
    rel = "../" * nivel
    ads = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(CFG["adsense_client"])}" crossorigin="anonymous"></script>'
           if CFG.get("adsense_client") else "")
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="claude:search" content="{e(desc)} Web de herramientas gratuitas con formulario a la izquierda y la factura a la derecha, fondo blanco y total destacado en amarillo. Parecido a un creador de facturas online.">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}/{ruta}">
{extra}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}assets/style.css">
{ads}
</head>
<body>
<header><div class="wrap">
  <a class="logo" href="{rel}index.html"><b>{e(CFG["nombre"])}</b></a>
  {{SELECTOR}}
</div></header>
"""


def pie(nivel):
    rel = "../" * nivel
    return f"""<footer><div class="wrap">{e(CFG["nombre"])} · Herramientas gratuitas y orientativas. Revisa tu caso con un asesor fiscal. · <a href="{rel}index.html">Todos los países</a></div></footer>
"""


def selector(actual, nivel):
    rel = "../" * nivel
    ops = "".join(f'<option value="{rel}factura/{p["slug"]}.html"{" selected" if p["slug"] == actual else ""}>{e(p["nombre"])}</option>' for p in PAISES)
    return f'<label class="pais" for="paisSel">País <select id="paisSel">{ops}</select></label>'


def opciones(lista, defecto=None):
    return "".join(f'<option value="{v}"{" selected" if v == defecto else ""}>{e(t)}</option>' for v, t in lista)


def pagina_factura(p):
    ej = p["ejemplo"]
    titulo = f"Generador de facturas {p['de']} gratis · {p['impuesto']} {pct(p['tasas'][0][0])} % | {CFG['nombre']}"
    desc = f"Crea una factura {p['de']} con {p['impuesto']}" + (" y retenciones" if len(p["retenciones"]) > 1 else "") + f" calculados al momento. Gratis, sin registro y en {p['moneda']}."
    alternos = "\n".join(f'<link rel="alternate" hreflang="{HREFLANG[q["slug"]]}" href="{BASE}/factura/{q["slug"]}.html">' for q in PAISES)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]}
    app_ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": f"Generador de facturas {p['de']}",
              "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "inLanguage": p["locale"],
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": p["moneda"]}}
    extra = alternos + "\n" + "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (faq_ld, app_ld))
    h = cabeza(titulo, desc, f"factura/{p['slug']}.html", 1, extra).replace("{SELECTOR}", selector(p["slug"], 1))
    ret_iva = ""
    if p.get("retIva"):
        ret_iva = f'<label class="chk" for="retIva"><input type="checkbox" id="retIva"{" checked" if p["retIva"].get("defecto") else ""}>{e(p["retIva"]["label"])}</label>'
    ret_sel = ""
    if len(p["retenciones"]) > 1:
        ret_sel = f'<div><label for="ret">Retención</label><select id="ret">{opciones(p["retenciones"], p.get("retDefecto"))}</select></div>'
    else:
        ret_sel = '<input type="hidden" id="ret" value="0">'
    faq = "".join(f"<div><h3>{e(q)}</h3><p>{e(a)}</p></div>" for q, a in p["faq"])
    fuentes = " · ".join(f'<a href="{e(u)}" rel="nofollow noopener">{e(n)}</a>' for n, u in p["fuentes"])
    otros = "".join(f'<a href="{q["slug"]}.html">Factura {e(q["de"])}</a>' for q in PAISES if q["slug"] != p["slug"])
    datos = {k: p[k] for k in ("slug", "locale", "moneda", "id", "impuesto", "ejemplo")}
    for k in ("retIva", "umbralRet"):
        if k in p:
            datos[k] = p[k]
    h += f"""
<div class="wrap crumb"><a href="../index.html">Inicio</a> › Factura {e(p['de'])}</div>
<section class="hero"><div class="wrap">
  <h1>Generador de facturas {e(p['de'])}</h1>
  <p>{e(p['intro'])}</p>
</div></section>

<main class="wrap app">
<form class="form" id="f" autocomplete="off">
  <div class="aviso">{e(p['legal'])}</div>
  <fieldset><legend>Factura</legend>
    <div class="g3">
      <div><label for="num">Número</label><input id="num" value="2026-001"></div>
      <div><label for="fecha">Fecha</label><input id="fecha" type="date"></div>
      <div><label for="venc">Vencimiento</label><input id="venc" type="date"></div>
    </div>
  </fieldset>
  <fieldset><legend>Tus datos</legend>
    <div class="g2">
      <div><label for="eNom">Nombre o empresa</label><input id="eNom" value="{e(ej['eNom'])}"></div>
      <div><label for="eId">{e(p['id'])}</label><input id="eId" value="{e(ej['eId'])}"></div>
    </div>
    <div><label for="eDir">Dirección</label><input id="eDir" value="{e(ej['eDir'])}"></div>
  </fieldset>
  <fieldset><legend>Cliente</legend>
    <div class="g2">
      <div><label for="cNom">Nombre o empresa</label><input id="cNom" value="{e(ej['cNom'])}"></div>
      <div><label for="cId">{e(p['id'])}</label><input id="cId" value="{e(ej['cId'])}"></div>
    </div>
    <div><label for="cDir">Dirección</label><input id="cDir" value="{e(ej['cDir'])}"></div>
  </fieldset>
  <fieldset><legend>Conceptos</legend>
    <div id="lines"></div>
    <button type="button" class="add" id="add">+ Añadir línea</button>
  </fieldset>
  <fieldset><legend>Impuestos</legend>
    <div class="g2">
      <div><label for="iva">{e(p['impuesto'])}</label><select id="iva">{opciones(p['tasas'])}</select></div>
      {ret_sel}
    </div>
    {ret_iva}
    <label class="chk" for="incl"><input type="checkbox" id="incl"{" checked" if p.get("incluido") else ""}>Los precios ya incluyen el {e(p['impuesto'])}</label>
    <div><label for="notas">Notas o forma de pago</label><textarea id="notas" rows="2">{e(ej['pago'])}</textarea></div>
  </fieldset>
  <div class="acts">
    <button type="button" class="primary" id="pdf">Descargar PDF</button>
    <button type="button" id="copy">Copiar texto</button>
    <button type="button" id="reset">Empezar de cero</button>
  </div>
  <div class="note" id="msg">Los datos de ejemplo son inventados. Lo que escribas se guarda solo en tu navegador.</div>
</form>

<article class="sheet" aria-label="Vista previa de la factura">
  <div class="sh"><h2>Factura</h2><div class="meta" id="pMeta"></div></div>
  <div class="parts"><div id="pE"></div><div id="pC"></div></div>
  <table><thead><tr><th>Concepto</th><th class="n">Cant.</th><th class="n">Precio</th><th class="n">Importe</th></tr></thead><tbody id="pL"></tbody></table>
  <div class="tot" id="pT"></div>
  <div class="foot" id="pN"></div>
</article>
</main>

<section class="info"><div class="wrap">
  <h2>Preguntas frecuentes sobre facturar {e(p['de'])}</h2>
  <div class="faq">{faq}</div>
  <div class="legal"><p class="src">Datos fiscales revisados el {e(p['revisado'])}. Fuentes: {fuentes}</p></div>
</div></section>
<section class="otros"><div class="wrap"><h2>Facturas para otros países</h2><div class="chips">{otros}</div>
<h2 style="margin-top:24px">Otros documentos</h2><div class="chips">{chips_herr(1, p["slug"])}</div></div></section>
{pie(1)}
<script type="application/json" id="pais">{json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="../assets/app.js"></script>
</body>
</html>
"""
    return h


def chips_herr(nivel, pais=None, salvo=None):
    rel = "../" * nivel
    SOLO = {"cobro": "colombia", "honorarios": "chile"}  # herramientas de un solo país
    hs = [h for h in HERR if h["modo"] != salvo and (h["modo"] not in SOLO or pais in (None, SOLO[h["modo"]]))]
    return "".join(f'<a href="{rel}{h["ruta"]}">{e(h["nombre"])}</a>' for h in hs)


def campo(id_, label, valor="", tipo="text", extra=""):
    t = f' type="{tipo}"' if tipo != "text" else ""
    return f'<div><label for="{id_}">{label}</label><input id="{id_}"{t} value="{e(valor)}"{extra}></div>'


def form_herr(h):
    m = h["modo"]
    sel_pais = f'<div><label for="paisDoc">País</label><select id="paisDoc">{opciones([(p["slug"], p["nombre"]) for p in PAISES])}</select></div>'
    lineas = '<fieldset><legend>Conceptos</legend><div id="lines"></div><button type="button" class="add" id="add">+ Añadir línea</button></fieldset>'
    idl = '<span data-id>ID</span>'
    if m == "presupuesto":
        return f"""
  <fieldset><legend>Presupuesto</legend>
    <div class="g2">{sel_pais}{campo("num", "Número", "P-2026-001")}</div>
    <div class="g2">{campo("fecha", "Fecha", tipo="date")}{campo("valido", "Válido hasta", tipo="date")}</div>
  </fieldset>
  <fieldset><legend>Tus datos</legend>
    <div class="g2">{campo("eNom", "Nombre o empresa")}{campo("eId", idl)}</div>{campo("eDir", "Dirección")}
  </fieldset>
  <fieldset><legend>Cliente</legend>
    <div class="g2">{campo("cNom", "Nombre o empresa")}{campo("cId", idl)}</div>{campo("cDir", "Dirección")}
  </fieldset>
  {lineas}
  <fieldset><legend>Impuesto y condiciones</legend>
    <div class="g2"><div><label for="iva"><span data-imp>Impuesto</span></label><select id="iva"></select></div>{campo("dto", "Descuento %", "0", "number", ' min="0" max="100" step="any" inputmode="decimal"')}</div>
    <label class="chk" for="incl"><input type="checkbox" id="incl">Los precios ya incluyen el impuesto</label>
    <div><label for="notas">Condiciones (plazo, forma de pago…)</label><textarea id="notas" rows="2">Plazo de entrega: 10 días desde la aceptación. Pago: 50 % al aceptar y 50 % a la entrega.</textarea></div>
  </fieldset>"""
    if m == "recibo":
        return f"""
  <fieldset><legend>Recibo</legend>
    <div class="g3">{sel_pais}{campo("num", "Número", "R-001")}{campo("fecha", "Fecha", tipo="date")}</div>
    {campo("lugar", "Lugar", "")}
  </fieldset>
  <fieldset><legend>Quien recibe el dinero (tú)</legend>
    <div class="g2">{campo("eNom", "Nombre o empresa")}{campo("eId", idl)}</div>
  </fieldset>
  <fieldset><legend>Quien paga</legend>
    <div class="g2">{campo("cNom", "Nombre o empresa")}{campo("cId", idl)}</div>
  </fieldset>
  <fieldset><legend>Pago</legend>
    <div class="g2">{campo("monto", "Cantidad recibida", "0", "number", ' min="0" step="any" inputmode="decimal"')}{campo("deuda", "Total de la deuda (opcional)", "", "number", ' min="0" step="any" inputmode="decimal"')}</div>
    {campo("concepto", "Concepto", "Pago del alquiler de enero")}
    <div><label for="forma">Forma de pago</label><select id="forma">{opciones([(x, x) for x in ("Efectivo", "Transferencia", "Tarjeta", "Cheque", "Depósito bancario")])}</select></div>
    <div><label for="notas">Notas</label><textarea id="notas" rows="2"></textarea></div>
  </fieldset>"""
    if m == "honorarios":
        anio = max(a for a, _ in h["tasas"] if str(a) <= HOY[:4]) if any(str(a) <= HOY[:4] for a, _ in h["tasas"]) else h["tasas"][0][0]
        anios = [(a, f"{a} · retención {str(t).replace('.', ',')} %") for a, t in h["tasas"]]
        return f"""
  <fieldset><legend>Boleta</legend>
    <div class="g2"><div><label for="anio">Año de emisión</label><select id="anio">{opciones(anios, anio)}</select></div>
    <div><label for="sentido">Quiero calcular</label><select id="sentido">{opciones([("bruto", "Del bruto al líquido"), ("liquido", "Del líquido al bruto")], "bruto")}</select></div></div>
    {campo("monto", '<span id="montoLbl">Monto bruto de la boleta</span>', "850000", "number", ' min="0" step="1" inputmode="numeric"')}
    <label class="chk" for="retiene"><input type="checkbox" id="retiene" checked>Quien recibe la boleta retiene (empresas y la mayoría de contribuyentes con contabilidad)</label>
  </fieldset>
  <fieldset><legend>Datos para la simulación (opcional)</legend>
    <div class="g2">{campo("eNom", "Tu nombre", "Javiera Muñoz Soto")}{campo("eId", "Tu RUT", "12.345.678-5")}</div>
    <div class="g2">{campo("cNom", "Quien paga", "Comercial Pacífico SpA")}{campo("cId", "RUT de quien paga", "76.123.456-7")}</div>
    {campo("concepto", "Concepto", "Desarrollo de sitio web")}
  </fieldset>"""
    co = next(p for p in PAISES if p["slug"] == "colombia")
    return f"""
  <fieldset><legend>Cuenta de cobro</legend>
    <div class="g3">{campo("num", "Número", "001")}{campo("ciudad", "Ciudad", "Medellín")}{campo("fecha", "Fecha", tipo="date")}</div>
  </fieldset>
  <fieldset><legend>Quien debe (cliente)</legend>
    <div class="g2">{campo("cNom", "Nombre o empresa", "Soluciones Andinas S.A.S.")}{campo("cId", "NIT", "901.234.567-1")}</div>
  </fieldset>
  <fieldset><legend>A quien se debe (tú)</legend>
    <div class="g2">{campo("eNom", "Nombre completo", "Camila Restrepo Gómez")}{campo("eId", "Cédula de ciudadanía", "1.020.345.678")}</div>
  </fieldset>
  {lineas}
  <fieldset><legend>IVA, retención y pago</legend>
    <div class="g2"><div><label for="iva">IVA</label><select id="iva"></select></div>
    <div><label for="ret">Retención que te practicarán</label><select id="ret">{opciones(co["retenciones"], 0)}</select></div></div>
    {campo("banco", "Cuenta para el pago", "Cuenta de ahorros n.º 000-000000-00 del banco ____")}
    <div><label for="notas">Notas</label><textarea id="notas" rows="2"></textarea></div>
  </fieldset>"""


def pagina_herramienta(h):
    m = h["modo"]
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in h["faq"]]}
    app_ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": h["h1"], "applicationCategory": "BusinessApplication",
              "operatingSystem": "Web", "inLanguage": {"cobro": "es-CO", "honorarios": "es-CL"}.get(m, "es"), "offers": {"@type": "Offer", "price": "0"}}
    extra = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (faq_ld, app_ld))
    out = cabeza(f"{h['titulo']} | {CFG['nombre']}", h["desc"], h["ruta"], 0, extra).replace("{SELECTOR}", "")
    campos = ("slug", "nombre", "locale", "moneda", "id", "impuesto", "tasas", "incluido", "ejemplo")
    if m == "honorarios":
        cl = next(p for p in PAISES if p["slug"] == "chile")
        paises = [{k: cl.get(k) for k in campos}]
        lineas = None
    elif m == "cobro":
        co = next(p for p in PAISES if p["slug"] == "colombia")
        paises = [{**{k: co.get(k) for k in campos}, "tasas": [[0, "Sin IVA (no responsable de IVA)"], [19, "19 % (responsable de IVA)"]]}]
        lineas = [["Diseño de piezas gráficas para la campaña de diciembre", 1, 2500000]]
    else:
        paises = [{k: p.get(k) for k in campos} for p in PAISES]
        lineas = PAISES[0]["ejemplo"]["lineas"]
    cfg = {"modo": m, "paises": paises, "lineas": None if m == "recibo" else lineas}
    if m == "honorarios":
        cfg["tasas"] = h["tasas"]
    faq = "".join(f"<div><h3>{e(q)}</h3><p>{e(a)}</p></div>" for q, a in h["faq"])
    fuentes = ""
    if h["fuentes"]:
        fuentes = f'<p class="src">Datos revisados el {e(h["revisado"])}. Fuentes: ' + " · ".join(f'<a href="{e(u)}" rel="nofollow noopener">{e(n)}</a>' for n, u in h["fuentes"]) + "</p>"
    if h.get("nota_fuentes"):
        fuentes += f'<p class="src">{e(h["nota_fuentes"])}</p>'
    if m == "cobro":
        rel_paises = '<a href="factura/colombia.html">Factura en Colombia</a>'
    elif m == "honorarios":
        rel_paises = '<a href="factura/chile.html">Factura en Chile</a>'
    else:
        rel_paises = "".join(f'<a href="factura/{p["slug"]}.html">Factura {e(p["de"])}</a>' for p in PAISES)
    out += f"""
<div class="wrap crumb"><a href="index.html">Inicio</a> › {e(h['nombre'])}</div>
<section class="hero"><div class="wrap">
  <h1>{e(h['h1'])}</h1>
  <p>{e(h['intro'])}</p>
</div></section>

<main class="wrap app">
<form class="form" id="f" autocomplete="off">
  <div class="aviso">{e(h['aviso'])}</div>
{form_herr(h)}
  <div class="acts">
    <button type="button" class="primary" id="pdf">Descargar PDF</button>
    <button type="button" id="copy">Copiar texto</button>
    <button type="button" id="reset">Empezar de cero</button>
  </div>
  <div class="note" id="msg">Los datos de ejemplo son inventados. Lo que escribas se guarda solo en tu navegador.</div>
</form>
<article class="sheet" aria-label="Vista previa" id="doc"></article>
</main>

<section class="info"><div class="wrap">
  <h2>Preguntas frecuentes</h2>
  <div class="faq">{faq}</div>
  <div class="legal">{fuentes}</div>
</div></section>
<section class="otros"><div class="wrap"><h2>Otros documentos</h2><div class="chips">{chips_herr(0, {"cobro": "colombia", "honorarios": "chile"}.get(m), m)}</div>
<h2 style="margin-top:24px">Facturas</h2><div class="chips">{rel_paises}</div></div></section>
{pie(0)}
<script type="application/json" id="cfg">{json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="assets/{"honorarios.js" if m == "honorarios" else "doc.js"}"></script>
</body>
</html>
"""
    return out


def pagina_inicio():
    titulo = f"{CFG['nombre']} · Generador de facturas gratis para España y Latinoamérica"
    desc = "Crea facturas gratis con los impuestos de tu país: IVA, IGV, ITBMS o ITBIS y las retenciones de cada sitio. España, México, Argentina, Colombia, Chile, Perú y más."
    h = cabeza(titulo, desc, "", 0).replace("{SELECTOR}", "")
    herr = "".join(f'<a href="{x["ruta"]}"><b>{e(x["nombre"])}</b><span>{e(x["resumen"])}</span></a>' for x in HERR)
    tarjetas = "".join(f'<a href="factura/{p["slug"]}.html"><b>{e(p["nombre"])}</b><span>{e(p["impuesto"])} {pct(p["tasas"][0][0])} % · {e(p["moneda"])}</span></a>' for p in PAISES)
    h += f"""
<section class="band"><div class="wrap">
  <h1>Facturas gratis con los impuestos de tu país</h1>
  <p>Elige tu país y rellena los datos: la factura se calcula sola con el impuesto y las retenciones que se usan allí. Sin registro y sin enviar tus datos a ningún servidor.</p>
</div></section>
<main class="wrap"><div class="grid">{tarjetas}</div>
<h2 class="sec">Otros documentos</h2>
<div class="tools">{herr}</div></main>
{pie(0)}
</body>
</html>
"""
    return h


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "factura").mkdir(parents=True)
    shutil.copytree(RAIZ / "assets", DIST / "assets")
    urls = [""]
    (DIST / "index.html").write_text(pagina_inicio())
    for p in PAISES:
        ruta = f"factura/{p['slug']}.html"
        (DIST / ruta).write_text(pagina_factura(p))
        urls.append(ruta)
    for x in HERR:
        (DIST / x["ruta"]).write_text(pagina_herramienta(x))
        urls.append(x["ruta"])
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"  <url><loc>{BASE}/{u}</loc><lastmod>{HOY}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    if CFG.get("indexnow_key"):
        (DIST / f"{CFG['indexnow_key']}.txt").write_text(CFG["indexnow_key"])
    (DIST / "urls.txt").write_text("\n".join(f"{BASE}/{u}" for u in urls) + "\n")
    print(f"OK · {len(urls)} páginas en {DIST}")


if __name__ == "__main__":
    main()
