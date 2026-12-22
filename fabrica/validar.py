#!/usr/bin/env python3
"""Control de calidad de la fábrica. Si algo falla, sale con código 1 y no se publica.

Comprueba:
  1. Datos de cada país: campos obligatorios, tasas numéricas, fuentes y fecha de revisión reciente.
  2. Páginas generadas: títulos y descripciones únicos, enlaces internos que existen.
  3. Que las páginas no sean casi iguales entre sí (lo que Google castiga como contenido a escala).
"""
import json, re, sys, datetime
from pathlib import Path
from html.parser import HTMLParser

RAIZ = Path(__file__).resolve().parent.parent
DIST = RAIZ / "dist"
MAX_DIAS = 365          # datos más antiguos que esto hay que revisarlos
MAX_PARECIDO = 0.55     # proporción máxima de texto propio compartido entre dos páginas
errores, avisos = [], []

# 1 · Datos
OBLIG = ["slug", "nombre", "de", "locale", "moneda", "id", "impuesto", "tasas", "retenciones", "ejemplo", "legal", "intro", "faq", "fuentes", "revisado"]
paises = json.loads((RAIZ / "data/paises.json").read_text())
vistos = set()
hoy = datetime.date.today()
for p in paises:
    s = p.get("slug", "?")
    for k in OBLIG:
        if not p.get(k):
            errores.append(f"{s}: falta «{k}»")
    if s in vistos:
        errores.append(f"{s}: slug repetido")
    vistos.add(s)
    for v, _ in p.get("tasas", []) + p.get("retenciones", []):
        if not isinstance(v, (int, float)) or not 0 <= v <= 40:
            errores.append(f"{s}: porcentaje raro {v}")
    if not all(u.startswith("https://") for _, u in p.get("fuentes", [])):
        errores.append(f"{s}: fuente sin https")
    try:
        dias = (hoy - datetime.date.fromisoformat(p["revisado"])).days
        if dias > MAX_DIAS:
            errores.append(f"{s}: datos revisados hace {dias} días; hay que volver a comprobarlos")
        elif dias > MAX_DIAS - 60:
            avisos.append(f"{s}: revisar datos pronto ({dias} días)")
    except Exception:
        errores.append(f"{s}: fecha de revisión no válida")
    if len(p.get("faq", [])) < 3:
        errores.append(f"{s}: menos de 3 preguntas frecuentes")
    if len(p.get("intro", "")) < 120:
        errores.append(f"{s}: introducción demasiado corta")

# 1b · Herramientas (presupuesto, recibo, cuenta de cobro…)
for h in json.loads((RAIZ / "data/herramientas.json").read_text()):
    m = h.get("modo", "?")
    for k in ("modo", "ruta", "nombre", "titulo", "h1", "desc", "intro", "aviso", "faq", "revisado"):
        if not h.get(k):
            errores.append(f"herramienta {m}: falta «{k}»")
    if len(h.get("faq", [])) < 3:
        errores.append(f"herramienta {m}: menos de 3 preguntas frecuentes")
    if not h.get("fuentes") and not h.get("nota_fuentes"):
        errores.append(f"herramienta {m}: sin fuentes ni nota sobre su origen")
    if not all(u.startswith("https://") for _, u in h.get("fuentes", [])):
        errores.append(f"herramienta {m}: fuente sin https")
    try:
        if (hoy - datetime.date.fromisoformat(h["revisado"])).days > MAX_DIAS:
            errores.append(f"herramienta {m}: datos sin revisar desde hace más de un año")
    except Exception:
        errores.append(f"herramienta {m}: fecha de revisión no válida")
    if not (DIST / h.get("ruta", "")).is_file():
        errores.append(f"herramienta {m}: no se ha generado {h.get('ruta')}")


# 2 · Páginas
class Lector(HTMLParser):
    def __init__(self):
        super().__init__(); self.t = ""; self.enl = []; self.texto = []; self._tit = False; self._salta = 0; self.desc = ""
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "title": self._tit = True
        if tag in ("script", "style", "footer", "header", "select", "option"): self._salta += 1
        if tag == "section" and "otros" in (a.get("class") or ""): self._salta += 1
        if tag == "a" and a.get("href"): self.enl.append(a["href"])
        if tag == "meta" and a.get("name") == "description": self.desc = a.get("content", "")
    def handle_endtag(self, tag):
        if tag == "title": self._tit = False
        if tag in ("script", "style", "footer", "header", "select", "option", "section") and self._salta: self._salta -= 1
    def handle_data(self, d):
        if self._tit: self.t += d
        elif not self._salta: self.texto.append(d)


paginas = {}
for f in sorted(DIST.rglob("*.html")):
    L = Lector(); L.feed(f.read_text())
    paginas[f] = L
    for h in L.enl:
        if h.startswith(("http", "#", "mailto:")):
            continue
        if not (f.parent / h).resolve().exists():
            errores.append(f"{f.relative_to(DIST)}: enlace roto → {h}")
if not paginas:
    errores.append("dist/ está vacío: ejecuta build.py primero")

for campo in ("t", "desc"):
    cuenta = {}
    for f, L in paginas.items():
        cuenta.setdefault(getattr(L, campo), []).append(f.name)
    for v, fs in cuenta.items():
        if len(fs) > 1:
            errores.append(f"{'título' if campo == 't' else 'descripción'} repetido en {fs}")


# 3 · Parecido entre páginas (tejas de 5 palabras, sin contar la plantilla común)
def tejas(txt):
    w = re.findall(r"\w+", txt.lower())
    return {" ".join(w[i:i + 5]) for i in range(len(w) - 4)}

fichas = {f: tejas(" ".join(L.texto)) for f, L in paginas.items() if f.parent.name == "factura"}
comun = set.intersection(*fichas.values()) if len(fichas) > 1 else set()
propias = {f: t - comun for f, t in fichas.items()}
lista = list(propias)
for i, a in enumerate(lista):
    for b in lista[i + 1:]:
        A, B = propias[a], propias[b]
        if not A or not B:
            continue
        j = len(A & B) / min(len(A), len(B))
        if j > MAX_PARECIDO:
            errores.append(f"{a.name} y {b.name} se parecen demasiado ({j:.0%})")
for f, t in propias.items():
    if len(t) < 120:
        errores.append(f"{f.name}: muy poco texto propio ({len(t)} frases distintas)")

for a in avisos:
    print("AVISO ·", a)
if errores:
    print("\n".join("ERROR ·" + " " + x for x in errores))
    sys.exit(1)
print(f"OK · {len(paises)} países y {len(paginas)} páginas pasan el control")
