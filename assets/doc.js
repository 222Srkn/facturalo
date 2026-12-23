// Factúralo · presupuestos, recibos y cuentas de cobro. Lee la configuración desde <script id="cfg">.
{
const C = JSON.parse(document.getElementById('cfg').textContent);
const $ = i => document.getElementById(i);
const KEY = 'facturalo-' + C.modo;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const iso = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const today = () => iso(new Date());
const plusDays = (s, n) => { const d = new Date(s + 'T12:00'); d.setDate(d.getDate() + n); return iso(d); };

// ---- Importe en letras (español) ----
const U = ['cero', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez', 'once', 'doce', 'trece', 'catorce', 'quince',
  'dieciséis', 'diecisiete', 'dieciocho', 'diecinueve', 'veinte', 'veintiuno', 'veintidós', 'veintitrés', 'veinticuatro', 'veinticinco', 'veintiséis',
  'veintisiete', 'veintiocho', 'veintinueve'];
const D = ['', '', '', 'treinta', 'cuarenta', 'cincuenta', 'sesenta', 'setenta', 'ochenta', 'noventa'];
const CI = ['', 'ciento', 'doscientos', 'trescientos', 'cuatrocientos', 'quinientos', 'seiscientos', 'setecientos', 'ochocientos', 'novecientos'];
const apoc = s => s.replace(/veintiuno$/, 'veintiún').replace(/uno$/, 'un');
function f999(n) {
  if (n < 30) return U[n];
  if (n < 100) return D[Math.floor(n / 10)] + (n % 10 ? ' y ' + U[n % 10] : '');
  if (n === 100) return 'cien';
  return CI[Math.floor(n / 100)] + (n % 100 ? ' ' + f999(n % 100) : '');
}
function f6(n) { // hasta 999.999
  const k = Math.floor(n / 1000), r = n % 1000;
  const mil = k === 0 ? '' : k === 1 ? 'mil' : apoc(f999(k)) + ' mil';
  return [mil, r || !k ? f999(r) : ''].filter(Boolean).join(' ');
}
function enteroLetras(n) {
  if (n < 1e6) return f6(n);
  const m = Math.floor(n / 1e6), r = n % 1e6;
  const mill = m === 1 ? 'un millón' : apoc(f6(m)) + ' millones';
  return mill + (r ? ' ' + f6(r) : '');
}
const MON = {EUR: ['euro', 'euros'], PEN: ['sol', 'soles'], USD: ['dólar', 'dólares'], PYG: ['guaraní', 'guaraníes'], BOB: ['boliviano', 'bolivianos'],
  GTQ: ['quetzal', 'quetzales'], CRC: ['colón', 'colones'], HNL: ['lempira', 'lempiras']};
function letras(x, moneda, dec) {
  const [sg, pl] = MON[moneda] || ['peso', 'pesos'];
  x = Math.max(0, Math.round(x * 10 ** dec) / 10 ** dec);
  const ent = Math.floor(x + 1e-9), cent = dec ? Math.round((x - ent) * 100) : 0;
  let t = apoc(enteroLetras(ent));
  t += ent === 1 ? ' ' + sg : (ent >= 1e6 && ent % 1e6 === 0 ? ' de ' : ' ') + pl;
  if (dec) t += ` con ${String(cent).padStart(2, '0')}/100`;
  return t.charAt(0).toUpperCase() + t.slice(1);
}
window.__letras = letras; // para pruebas

// ---- País activo ----
const guess = () => {
  const l = (navigator.language || '').toLowerCase();
  return (C.paises.find(p => p.locale.toLowerCase() === l) || C.paises[0]).slug;
};
let P = C.paises[0], fmt, dec;
function setPais(slug) {
  P = C.paises.find(p => p.slug === slug) || C.paises[0];
  fmt = new Intl.NumberFormat(P.locale, {style: 'currency', currency: P.moneda});
  dec = fmt.resolvedOptions().maximumFractionDigits;
  document.querySelectorAll('[data-id]').forEach(e => { e.textContent = P.id; });
  document.querySelectorAll('[data-imp]').forEach(e => { e.textContent = P.impuesto; });
  if ($('iva')) {
    const prev = $('iva').value;
    $('iva').innerHTML = P.tasas.map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join('');
    if (P.tasas.some(([v]) => String(v) === prev)) $('iva').value = prev;
  }
  if ($('incl') && !$('incl').dataset.touched) $('incl').checked = !!P.incluido;
}
const r2 = n => Math.round((n + Number.EPSILON) * 10 ** dec) / 10 ** dec;
const money = n => fmt.format(r2(n));
const num = n => new Intl.NumberFormat(P.locale, {maximumFractionDigits: 4}).format(n);
const fmtD = s => s ? new Date(s + 'T12:00').toLocaleDateString(P.locale, {day: 'numeric', month: 'long', year: 'numeric'}) : '';

const ids = [...document.querySelectorAll('#f input, #f select, #f textarea')].map(e => e.id).filter(i => i && !/^l[cqp]\d/.test(i));
const val = i => { const e = $(i); return !e ? null : e.type === 'checkbox' ? e.checked : e.value; };
let lines = C.lineas ? C.lineas.map(([c, q, p]) => ({c, q, p})) : null;

function drawLines() {
  if (!lines) return;
  $('lines').innerHTML = lines.map((l, i) => `<div class="row" data-i="${i}">
    <div><label for="lc${i}">Concepto</label><input id="lc${i}" data-k="c" value="${esc(l.c)}"></div>
    <div><label for="lq${i}">Cant.</label><input id="lq${i}" data-k="q" type="number" min="0" step="any" inputmode="decimal" value="${esc(l.q)}"></div>
    <div><label for="lp${i}">Precio</label><input id="lp${i}" data-k="p" type="number" step="any" inputmode="decimal" value="${esc(l.p)}"></div>
    <button type="button" data-del="${i}" aria-label="Quitar línea">✕</button></div>`).join('');
}

// ---- Cálculos ----
function calc() {
  const suma = lines ? lines.reduce((s, l) => s + (+l.q || 0) * (+l.p || 0), 0) : 0;
  if (C.modo === 'recibo') {
    const imp = r2(+val('monto') || 0), deuda = r2(+val('deuda') || 0);
    return {total: imp, saldo: deuda > imp ? r2(deuda - imp) : 0};
  }
  const t = +(val('iva') || 0) / 100;
  if (C.modo === 'presupuesto') {
    const dto = r2(suma * (+val('dto') || 0) / 100), neto = suma - dto;
    const incl = !!val('incl');
    const base = r2(incl ? neto / (1 + t) : neto);
    const imp = r2(incl ? neto - base : base * t);
    return {suma: r2(suma), dto, base, imp, incl, total: r2(base + imp)};
  }
  // cuenta de cobro
  const base = r2(suma), imp = r2(base * t), retPct = +(val('ret') || 0);
  const ret = r2(base * retPct / 100);
  return {base, imp, retPct, ret, total: r2(base + imp), neto: r2(base + imp - ret)};
}

const tabla = () => `<table><thead><tr><th>Concepto</th><th class="n">Cant.</th><th class="n">Precio</th><th class="n">Importe</th></tr></thead><tbody>${
  lines.map(l => `<tr><td>${esc(l.c)}</td><td class="n">${num(+l.q || 0)}</td><td class="n">${money(+l.p || 0)}</td><td class="n">${money((+l.q || 0) * (+l.p || 0))}</td></tr>`).join('')}</tbody></table>`;
const tot = (rows, big) => `<div class="tot">${rows.map(([a, b]) => `<div><span>${esc(a)}</span><span>${b}</span></div>`).join('')}<div class="big"><span>${esc(big[0])}</span><span>${big[1]}</span></div></div>`;
const firma = (n, idl, idv) => `<div class="firma"><span></span>${esc(n)}<br>${esc(idl)} ${esc(idv)}</div>`;

function render() {
  const v = Object.fromEntries(ids.map(i => [i, val(i)])), t = calc();
  let h = '';
  if (C.modo === 'presupuesto') {
    const tit = P.slug === 'espana' ? 'Presupuesto' : 'Cotización';
    h = `<div class="sh"><h2>${tit}</h2><div class="meta">Nº <b>${esc(v.num)}</b><br>Fecha: <b>${fmtD(v.fecha)}</b>${v.valido ? `<br>Válido hasta: <b>${fmtD(v.valido)}</b>` : ''}</div></div>
      <div class="parts"><div><small>De</small><b>${esc(v.eNom)}</b><br>${esc(P.id)} ${esc(v.eId)}<br>${esc(v.eDir)}</div><div><small>Para</small><b>${esc(v.cNom)}</b><br>${esc(P.id)} ${esc(v.cId)}<br>${esc(v.cDir)}</div></div>
      ${tabla()}`;
    const rows = [];
    if (t.dto) rows.push(['Suma', money(t.suma)], [`Descuento ${num(+v.dto)} %`, '−' + money(t.dto)]);
    rows.push([t.incl ? 'Base (sin impuesto)' : 'Base', money(t.base)], [`${P.impuesto} ${num(+v.iva)} %${t.incl ? ' (incluido)' : ''}`, money(t.imp)]);
    h += tot(rows, ['Total presupuestado', money(t.total)]);
    h += `<div class="foot">${esc(v.notas)}</div><div class="foot">${tit} sin validez como factura.</div>`;
  } else if (C.modo === 'recibo') {
    h = `<div class="sh"><h2>Recibo</h2><div class="meta">Nº <b>${esc(v.num)}</b><br>Por <b>${money(t.total)}</b></div></div>
      <p class="cuerpo">Recibí de <b>${esc(v.cNom)}</b>${v.cId ? ` (${esc(P.id)} ${esc(v.cId)})` : ''} la cantidad de <b>${esc(letras(t.total, P.moneda, dec))}</b> (${money(t.total)}) por concepto de <b>${esc(v.concepto)}</b>.</p>
      <div class="tot"><div><span>Forma de pago</span><span>${esc(v.forma)}</span></div>${t.saldo ? `<div><span>Total de la deuda</span><span>${money(+v.deuda)}</span></div><div><span>Saldo pendiente</span><span>${money(t.saldo)}</span></div>` : ''}
      <div class="big"><span>Recibido</span><span>${money(t.total)}</span></div></div>
      <p class="cuerpo">${esc(v.lugar)}${v.lugar ? ', ' : ''}${fmtD(v.fecha)}</p>
      ${firma(v.eNom, P.id, v.eId)}<div class="foot">${esc(v.notas)}</div>`;
  } else {
    h = `<div class="sh"><h2>Cuenta de cobro</h2><div class="meta">Nº <b>${esc(v.num)}</b></div></div>
      <p class="cuerpo">${esc(v.ciudad)}${v.ciudad ? ', ' : ''}${fmtD(v.fecha)}</p>
      <p class="cuerpo cc"><b>${esc(v.cNom)}</b><br>NIT ${esc(v.cId)}</p>
      <p class="cuerpo cc"><small>DEBE A</small><b>${esc(v.eNom)}</b><br>C.C. ${esc(v.eId)}</p>
      <p class="cuerpo"><small>LA SUMA DE</small><b>${esc(letras(t.total, 'COP', dec))}</b> (${money(t.total)})</p>
      <p class="cuerpo"><small>POR CONCEPTO DE</small></p>${tabla()}`;
    const rows = [['Subtotal', money(t.base)]];
    if (+v.iva) rows.push([`IVA ${num(+v.iva)} %`, money(t.imp)]);
    rows.push(['Valor de la cuenta', money(t.total)]);
    if (t.retPct) rows.push([`Retención en la fuente ${num(t.retPct)} % (la practica quien paga)`, '−' + money(t.ret)]);
    h += tot(rows, [t.retPct ? 'Neto a recibir' : 'Total a pagar', money(t.neto)]);
    const decl = [];
    if (!+v.iva) decl.push('Declaro que no soy responsable del impuesto sobre las ventas (IVA).');
    if (v.banco) decl.push('Favor consignar en: ' + v.banco);
    h += `<div class="foot">${esc([...decl, v.notas].filter(Boolean).join('\n'))}</div>${firma(v.eNom, 'C.C.', v.eId)}`;
  }
  $('doc').innerHTML = h;
  try { localStorage.setItem(KEY, JSON.stringify({v, lines})); } catch (e) {}
}

function texto() {
  return $('doc').innerText.replace(/\n{3,}/g, '\n\n').trim();
}

function load() {
  let s = null; try { s = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  const sel = $('paisDoc');
  if (sel) { sel.value = (s && s.v && s.v.paisDoc) || guess(); setPais(sel.value); } else setPais(C.paises[0].slug);
  if (s && s.v) {
    ids.forEach(i => { const e = $(i); if (!e || s.v[i] == null || i === 'paisDoc') return; if (e.type === 'checkbox') e.checked = s.v[i]; else e.value = s.v[i]; });
    if (lines && Array.isArray(s.lines) && s.lines.length) lines = s.lines;
  } else if (C.modo !== 'cobro') {
    const ej = P.ejemplo;
    for (const k of ['eNom', 'eId', 'eDir', 'cNom', 'cId', 'cDir']) if ($(k)) $(k).value = ej[k];
    if (lines) lines = ej.lineas.map(([c, q, p]) => ({c, q, p}));
    if ($('monto')) $('monto').value = ej.lineas[0][2];
  }
  if (!$('fecha').value) $('fecha').value = today();
  if ($('valido') && !$('valido').value) $('valido').value = plusDays($('fecha').value, 15);
}
const say = m => { $('msg').textContent = m; };

if (lines) {
  $('lines').addEventListener('input', e => { const r = e.target.closest('.row'); if (!r) return; lines[r.dataset.i][e.target.dataset.k] = e.target.value; render(); });
  $('lines').addEventListener('click', e => { const d = e.target.dataset.del; if (d == null) return; lines.splice(+d, 1); if (!lines.length) lines.push({c: '', q: 1, p: 0}); drawLines(); render(); });
  $('add').addEventListener('click', () => { lines.push({c: '', q: 1, p: 0}); drawLines(); render(); $('lc' + (lines.length - 1)).focus(); });
}
$('f').addEventListener('input', e => {
  if (e.target.id === 'paisDoc') {
    // Si siguen los datos de ejemplo del país anterior, se cambian por los del nuevo.
    const a = P.ejemplo; setPais(e.target.value); const b = P.ejemplo;
    for (const k of ['eNom', 'eId', 'eDir', 'cNom', 'cId', 'cDir']) if ($(k) && $(k).value === a[k]) $(k).value = b[k];
    if ($('monto') && +$('monto').value === a.lineas[0][2]) $('monto').value = b.lineas[0][2];
    if (lines && JSON.stringify(lines.map(l => [l.c, +l.q, +l.p])) === JSON.stringify(a.lineas)) { lines = b.lineas.map(([c, q, p]) => ({c, q, p})); drawLines(); }
  }
  if (e.target.id === 'incl') e.target.dataset.touched = 1;
  if (e.target.id === 'fecha' && $('valido') && !$('valido').dataset.touched) $('valido').value = plusDays(e.target.value, 15);
  if (e.target.id === 'valido') e.target.dataset.touched = 1;
  render();
});
$('f').addEventListener('submit', e => e.preventDefault());
$('pdf').addEventListener('click', () => { try { window.print(); say('Elige «Guardar como PDF» en la ventana de impresión.'); } catch (e) { say('Aquí no se puede imprimir. Usa «Copiar texto».'); } });
$('copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(texto()); say('Documento copiado como texto.'); } catch (e) { say('No se ha podido copiar en esta vista.'); } });
$('reset').addEventListener('click', () => {
  document.querySelectorAll('#f input:not([type=checkbox]):not([type=date]), #f textarea').forEach(e => { if (!/^l[cqp]\d/.test(e.id)) e.value = ''; });
  if (lines) lines = [{c: '', q: 1, p: 0}];
  $('fecha').value = today(); if ($('valido')) $('valido').value = plusDays(today(), 15);
  drawLines(); render(); say('Formulario vacío.');
});

load(); drawLines(); render();
}
