// Factúralo · calculadora de boleta de honorarios (Chile). Lee la configuración desde <script id="cfg">.
{
const C = JSON.parse(document.getElementById('cfg').textContent);
const P = C.paises[0];
const $ = i => document.getElementById(i);
const KEY = 'facturalo-honorarios';
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const fmt = new Intl.NumberFormat(P.locale, {style: 'currency', currency: P.moneda, maximumFractionDigits: 0});
const money = n => fmt.format(n);
const pct = t => new Intl.NumberFormat(P.locale, {maximumFractionDigits: 2}).format(t) + ' %';
const TASA = Object.fromEntries(C.tasas);

// Retención redondeada al peso, como en los ejemplos del SII.
const ret = (bruto, t) => Math.round(bruto * t / 100);
const deBruto = (bruto, t) => { bruto = Math.max(0, Math.round(bruto)); const r = ret(bruto, t); return {bruto, ret: r, liq: bruto - r}; };
// Del líquido al bruto: líquido ÷ (1 − tasa), y se ajusta al peso para que el líquido salga exacto si es posible.
function deLiquido(liq, t) {
  liq = Math.max(0, Math.round(liq));
  const b0 = Math.round(liq / (1 - t / 100));
  const cands = [b0 - 1, b0, b0 + 1].filter(b => b >= 0).map(b => deBruto(b, t));
  return cands.find(c => c.liq === liq) || cands.find(c => c.liq > liq) || cands[cands.length - 1];
}
window.__honorarios = {deBruto, deLiquido}; // para pruebas

const ids = ['anio', 'sentido', 'monto', 'retiene', 'eNom', 'eId', 'cNom', 'cId', 'concepto'];
const val = i => { const e = $(i); return !e ? null : e.type === 'checkbox' ? e.checked : e.value; };

function calc() {
  const t = TASA[val('anio')] ?? C.tasas[0][1], m = +val('monto') || 0, retiene = !!val('retiene');
  const liquidoPedido = val('sentido') === 'liquido' && retiene;
  const r = liquidoPedido ? deLiquido(m, t) : deBruto(m, t);
  return {t, retiene, liquidoPedido, ...r, recibe: retiene ? r.liq : r.bruto};
}

function render() {
  const v = Object.fromEntries(ids.map(i => [i, val(i)])), c = calc();
  $('montoLbl').textContent = c.liquidoPedido ? 'Monto líquido que quieres recibir' : 'Monto bruto de la boleta';
  $('sentido').disabled = !c.retiene;
  const rows = [['Monto bruto (lo que va en la boleta)', money(c.bruto)]];
  if (c.retiene) rows.push([`Retención ${pct(c.t)} (la paga quien recibe la boleta)`, '−' + money(c.ret)]);
  else rows.push([`Sin retención: PPM ${pct(c.t)} que pagas tú al SII`, money(c.ret)]);
  const comp = C.tasas.map(([a, t]) => {
    const r = c.liquidoPedido ? deLiquido(c.liq, t) : deBruto(c.bruto, t);
    return `<tr${String(a) === v.anio ? ' style="font-weight:700"' : ''}><td>${a}</td><td class="n">${pct(t)}</td><td class="n">${money(r.bruto)}</td><td class="n">${money(r.ret)}</td><td class="n">${money(r.liq)}</td></tr>`;
  }).join('');
  $('doc').innerHTML = `<div class="sh"><h2>Boleta de honorarios</h2><div class="meta">Simulación · año <b>${esc(v.anio)}</b></div></div>
    <div class="parts"><div><small>Emite</small><b>${esc(v.eNom)}</b><br>RUT ${esc(v.eId)}</div><div><small>Recibe</small><b>${esc(v.cNom)}</b><br>RUT ${esc(v.cId)}</div></div>
    <table><thead><tr><th>Concepto</th><th class="n">Bruto</th></tr></thead><tbody><tr><td>${esc(v.concepto)}</td><td class="n">${money(c.bruto)}</td></tr></tbody></table>
    <div class="tot">${rows.map(([a, b]) => `<div><span>${esc(a)}</span><span>${b}</span></div>`).join('')}
    <div class="big"><span>${c.retiene ? 'Líquido que recibes' : 'Recibes (bruto)'}</span><span>${money(c.recibe)}</span></div></div>
    <p class="cuerpo"><small>${c.liquidoPedido ? 'EL MISMO LÍQUIDO SEGÚN EL AÑO' : 'EL MISMO BRUTO SEGÚN EL AÑO'}</small></p>
    <table><thead><tr><th>Año</th><th class="n">Tasa</th><th class="n">Bruto</th><th class="n">${c.retiene ? 'Retención' : 'PPM'}</th><th class="n">Líquido</th></tr></thead><tbody>${comp}</tbody></table>
    <div class="foot">Simulación sin validez tributaria. La boleta se emite en sii.cl, que calcula la retención automáticamente.${c.retiene ? '' : '\nSin retención, recibes el bruto completo pero debes pagar ese porcentaje como pago provisional mensual.'}</div>`;
  try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) {}
}

function texto() { return $('doc').innerText.replace(/\n{3,}/g, '\n\n').trim(); }
const say = m => { $('msg').textContent = m; };

function load() {
  let s = null; try { s = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  if (s) ids.forEach(i => { const e = $(i); if (!e || s[i] == null || i === 'anio') return; if (e.type === 'checkbox') e.checked = s[i]; else e.value = s[i]; });
  // El año por defecto es el actual (la tasa cambia cada 1 de enero), dentro de los años con tasa conocida.
  const y = new Date().getFullYear(), anios = C.tasas.map(([a]) => a);
  $('anio').value = String(Math.min(Math.max(y, anios[0]), anios[anios.length - 1]));
}

$('f').addEventListener('input', render);
$('f').addEventListener('submit', e => e.preventDefault());
$('pdf').addEventListener('click', () => { try { window.print(); say('Elige «Guardar como PDF» en la ventana de impresión.'); } catch (e) { say('Aquí no se puede imprimir. Usa «Copiar texto».'); } });
$('copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(texto()); say('Simulación copiada como texto.'); } catch (e) { say('No se ha podido copiar en esta vista.'); } });
$('reset').addEventListener('click', () => {
  ['eNom', 'eId', 'cNom', 'cId', 'concepto'].forEach(i => { $(i).value = ''; });
  $('monto').value = 0; $('retiene').checked = true; $('sentido').value = 'bruto';
  render(); say('Formulario vacío.');
});

load(); render();
}
