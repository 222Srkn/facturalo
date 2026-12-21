// Factúralo · generador de facturas. Lee la configuración del país desde <script id="pais">.
{
const P = JSON.parse(document.getElementById('pais').textContent);
const $ = i => document.getElementById(i);
const KEY = 'facturalo-factura-' + P.slug;
const fmt = new Intl.NumberFormat(P.locale, {style: 'currency', currency: P.moneda});
const dec = fmt.resolvedOptions().maximumFractionDigits;
const r2 = n => Math.round((n + Number.EPSILON) * 10 ** dec) / 10 ** dec;
const money = n => fmt.format(r2(n));
const num = n => new Intl.NumberFormat(P.locale, {maximumFractionDigits: 4}).format(n);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const iso = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const today = () => iso(new Date());
const plus30 = s => { const d = new Date(s + 'T12:00'); d.setDate(d.getDate() + 30); return iso(d); };
const fmtD = s => s ? new Date(s + 'T12:00').toLocaleDateString(P.locale) : '';
const ids = ['num', 'fecha', 'venc', 'eNom', 'eId', 'eDir', 'cNom', 'cId', 'cDir', 'iva', 'ret', 'retIva', 'incl', 'notas'];
const val = i => { const e = $(i); return !e ? null : e.type === 'checkbox' ? e.checked : e.value; };
let lines = P.ejemplo.lineas.map(([c, q, p]) => ({c, q, p}));

function drawLines() {
  $('lines').innerHTML = lines.map((l, i) => `<div class="row" data-i="${i}">
    <div><label for="lc${i}">Concepto</label><input id="lc${i}" data-k="c" value="${esc(l.c)}"></div>
    <div><label for="lq${i}">Cant.</label><input id="lq${i}" data-k="q" type="number" min="0" step="any" inputmode="decimal" value="${esc(l.q)}"></div>
    <div><label for="lp${i}">Precio</label><input id="lp${i}" data-k="p" type="number" step="any" inputmode="decimal" value="${esc(l.p)}"></div>
    <button type="button" data-del="${i}" aria-label="Quitar línea">✕</button></div>`).join('');
}

// Cálculo: si el precio incluye el impuesto, se separa; si no, se suma.
function calc() {
  const t = +val('iva') / 100;
  const suma = lines.reduce((s, l) => s + (+l.q || 0) * (+l.p || 0), 0);
  const incl = !!val('incl');
  const base = r2(incl ? suma / (1 + t) : suma);
  const imp = r2(incl ? suma - base : base * t);
  const bruto = base + imp;
  let retPct = +(val('ret') || 0), retNota = '';
  if (retPct && P.umbralRet && bruto <= P.umbralRet) { retNota = `No se retiene: el importe no supera ${money(P.umbralRet)}`; retPct = 0; }
  const ret = r2(base * retPct / 100);
  const retIva = P.retIva && val('retIva') ? r2(imp * P.retIva.pct / 100) : 0;
  return {base, imp, ret, retPct, retNota, retIva, incl, total: r2(base + imp - ret - retIva)};
}

function render() {
  const v = Object.fromEntries(ids.map(i => [i, val(i)])), t = calc();
  $('pMeta').innerHTML = `Nº <b>${esc(v.num)}</b><br>Fecha: <b>${fmtD(v.fecha)}</b>${v.venc ? `<br>Vence: ${fmtD(v.venc)}` : ''}`;
  $('pE').innerHTML = `<small>De</small><b>${esc(v.eNom)}</b><br>${P.id} ${esc(v.eId)}<br>${esc(v.eDir)}`;
  $('pC').innerHTML = `<small>Para</small><b>${esc(v.cNom)}</b><br>${P.id} ${esc(v.cId)}<br>${esc(v.cDir)}`;
  $('pL').innerHTML = lines.map(l => `<tr><td>${esc(l.c)}</td><td class="n">${num(+l.q || 0)}</td><td class="n">${money(+l.p || 0)}</td><td class="n">${money((+l.q || 0) * (+l.p || 0))}</td></tr>`).join('');
  const rows = [
    ['Base imponible', money(t.base)],
    [`${P.impuesto} ${num(+v.iva)} %${t.incl ? ' (incluido)' : ''}`, money(t.imp)],
  ];
  if (t.retPct) rows.push([`Retención ${num(t.retPct)} %`, '−' + money(t.ret)]);
  if (t.retNota) rows.push([t.retNota, '']);
  if (t.retIva) rows.push([`Retención de ${P.impuesto}`, '−' + money(t.retIva)]);
  $('pT').innerHTML = rows.map(([a, b]) => `<div><span>${esc(a)}</span><span>${b}</span></div>`).join('') +
    `<div class="big"><span>${t.ret || t.retIva ? 'Total a cobrar' : 'Total'}</span><span>${money(t.total)}</span></div>`;
  $('pN').textContent = v.notas;
  try { localStorage.setItem(KEY, JSON.stringify({v, lines})); } catch (e) {}
}

function load() {
  let s = null; try { s = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  if (s && s.v) {
    ids.forEach(i => { const e = $(i); if (!e || s.v[i] == null) return; if (e.type === 'checkbox') e.checked = s.v[i]; else e.value = s.v[i]; });
    if (Array.isArray(s.lines) && s.lines.length) lines = s.lines;
  }
  if (!$('fecha').value) $('fecha').value = today();
  if (!$('venc').value) $('venc').value = plus30($('fecha').value);
}

function texto() {
  const v = Object.fromEntries(ids.map(i => [i, val(i)])), t = calc();
  return [`FACTURA Nº ${v.num} · ${fmtD(v.fecha)}`, `De: ${v.eNom} (${P.id} ${v.eId}) · ${v.eDir}`, `Para: ${v.cNom} (${P.id} ${v.cId}) · ${v.cDir}`, '',
    ...lines.map(l => `${l.c} · ${num(+l.q || 0)} × ${money(+l.p || 0)} = ${money((+l.q || 0) * (+l.p || 0))}`), '',
    `Base: ${money(t.base)}`, `${P.impuesto} ${num(+v.iva)} %: ${money(t.imp)}`,
    t.retPct ? `Retención ${num(t.retPct)} %: −${money(t.ret)}` : '', t.retIva ? `Retención de ${P.impuesto}: −${money(t.retIva)}` : '',
    `TOTAL: ${money(t.total)}`, '', v.notas].filter(x => x !== '').join('\n');
}
const say = m => { $('msg').textContent = m; };

$('lines').addEventListener('input', e => { const r = e.target.closest('.row'); if (!r) return; lines[r.dataset.i][e.target.dataset.k] = e.target.value; render(); });
$('lines').addEventListener('click', e => { const d = e.target.dataset.del; if (d == null) return; lines.splice(+d, 1); if (!lines.length) lines.push({c: '', q: 1, p: 0}); drawLines(); render(); });
$('add').addEventListener('click', () => { lines.push({c: '', q: 1, p: 0}); drawLines(); render(); $('lc' + (lines.length - 1)).focus(); });
$('f').addEventListener('input', e => {
  if (e.target.id === 'fecha' && !$('venc').dataset.touched) $('venc').value = plus30(e.target.value);
  if (e.target.id === 'venc') $('venc').dataset.touched = 1;
  render();
});
$('f').addEventListener('submit', e => e.preventDefault());
$('pdf').addEventListener('click', () => { try { window.print(); say('Elige «Guardar como PDF» en la ventana de impresión.'); } catch (e) { say('Aquí no se puede imprimir. Usa «Copiar texto».'); } });
$('copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(texto()); say('Factura copiada como texto.'); } catch (e) { say('No se ha podido copiar en esta vista.'); } });
$('reset').addEventListener('click', () => {
  ['num', 'eNom', 'eId', 'eDir', 'cNom', 'cId', 'cDir', 'notas'].forEach(i => { $(i).value = ''; });
  $('ret').value = '0'; if ($('retIva')) $('retIva').checked = false;
  lines = [{c: '', q: 1, p: 0}]; $('fecha').value = today(); $('venc').value = plus30(today());
  drawLines(); render(); say('Formulario vacío.');
});
$('paisSel')?.addEventListener('change', e => { location.href = e.target.value; });

load(); drawLines(); render();
}
