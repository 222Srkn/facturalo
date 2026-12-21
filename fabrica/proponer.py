#!/usr/bin/env python3
"""Lee lo que Google dice que busca la gente y propone nuevas páginas para la cola.

Entrada: fabrica/search-console.csv, exportado de Google Search Console
         (Rendimiento → Consultas → Exportar → CSV). Columnas: consulta, clics, impresiones, CTR, posición.
Salida:  un informe por pantalla y, con --añadir, nuevas tareas «propuesta» en fabrica/cola.json.

Regla: solo propone consultas con impresiones reales que ninguna página cubre bien
(posición > 10 o CTR muy bajo). Nunca publica nada: una persona o Claude revisa cada propuesta.
"""
import csv, json, re, sys, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSV = RAIZ / "fabrica/search-console.csv"
COLA = RAIZ / "fabrica/cola.json"
MIN_IMPRESIONES = 30

norm = lambda s: unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
paises = json.loads((RAIZ / "data/paises.json").read_text())
nombres = {norm(p["nombre"]): p["slug"] for p in paises}

if not CSV.exists():
    print("No hay fabrica/search-console.csv todavía. Expórtalo de Search Console cuando la web tenga unas semanas.")
    sys.exit(0)

def numero(x):
    x = (x or "0").replace("%", "").replace(",", ".").strip()
    try: return float(x)
    except ValueError: return 0.0

filas = []
with CSV.open(newline="", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        k = {norm(a): b for a, b in r.items()}
        q = k.get("consultas principales") or k.get("consulta") or k.get("query") or ""
        filas.append({"q": q, "imp": numero(k.get("impresiones") or k.get("impressions")),
                      "ctr": numero(k.get("ctr")), "pos": numero(k.get("posicion") or k.get("position"))})

props = []
for r in filas:
    if r["imp"] < MIN_IMPRESIONES:
        continue
    if r["pos"] <= 10 and r["ctr"] >= 2:
        continue  # ya funciona
    q = norm(r["q"])
    pais = next((s for n, s in nombres.items() if n in q), None)
    if re.search(r"presupuesto|cotizacion", q): tipo = "herramienta: presupuesto"
    elif re.search(r"cuenta de cobro", q): tipo = "herramienta: cuenta de cobro"
    elif re.search(r"recibo", q): tipo = "herramienta: recibo"
    elif re.search(r"para (\w+)|de (\w+)$", q) and "factura" in q: tipo = "variante por profesión o uso"
    else: tipo = "revisar a mano"
    props.append({**r, "pais": pais, "tipo": tipo})

props.sort(key=lambda r: -r["imp"])
for r in props[:25]:
    print(f"{int(r['imp']):>6} impr · pos {r['pos']:>4.1f} · {r['tipo']:<28} · {r['pais'] or '-':<12} · {r['q']}")

if "--añadir" in sys.argv and props:
    cola = json.loads(COLA.read_text())
    ya = {t["objetivo"] for t in cola["tareas"]}
    n = 0
    for r in props[:10]:
        obj = f"Consulta «{r['q']}» ({r['tipo']})"
        if obj in ya: continue
        cola["tareas"].append({"id": "sc-" + re.sub(r"\W+", "-", norm(r["q"]))[:40], "tipo": "propuesta", "objetivo": obj,
                               "prioridad": 2, "estado": "pendiente", "notas": f"{int(r['imp'])} impresiones, posición {r['pos']:.1f}. Decidir si merece página propia."})
        n += 1
    COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n")
    print(f"Añadidas {n} propuestas a la cola.")
