/* ============================================================
   mods/plan_empleo.js  ·  [mod] Plan de pensiones de empleo: empresa y tú
   ============================================================
   Archivo propio (no es del autor original). En la pestaña del producto, si es un plan de
   pensiones con aportaciones repartidas en su nota («PE · empresa 133,17 · seguro 8,01 ·
   personal 20,84»), añade debajo de la ficha la tarjeta «Empresa y tú», como la hoja BD_PE
   del Excel:
     - Cifras: lo que vale, lo que ha puesto la empresa (con el seguro), lo que has puesto tú,
       la ganancia del plan y cuántas veces vale el plan lo que has puesto tú.
     - Año a año: gráfico y tabla (empresa, seguro, tú, total, acumulado y topes de la Renta).
     - La Renta del año en curso: tu tope para aportar tú (art. 52 LIRPF) y lo que te queda.
   Datos: /api/plan-empleo-mod (app/mods/plan_empleo.py) + DATOS (valor y TIR del plan).
   ============================================================ */
(function () {
  "use strict";

  const M = window.Mods;
  if (!M || !window.G || !window.DATOS) return;
  const G = window.G;
  const { escH, visible, seccion, oculta, recurso, kpisHtml, signo, num } = M.util;

  const datos = recurso({
    url: "api/plan-empleo-mod",
    vacio: () => ({ planes: {}, limites: {} }),
    lee: j => ({ planes: j.planes || {}, limites: j.limites || {} }),
    fallo: j => "No he podido leer las aportaciones del plan" + (j && j.error ? `: ${j.error}` : "."),
    sinRed: "No he podido leer las aportaciones del plan. ¿Está abierta la ventana de Rumbo?",
  });

  /* ---------------------------------------------- estilos propios (prefijo pemod) */
  if (!document.getElementById("planEmpleoModCss")) {
    const st = document.createElement("style");
    st.id = "planEmpleoModCss";
    st.textContent = `
      #planEmpleoMod .kpis{margin:18px 0 20px}
      #planEmpleoMod h3{font-size:12px;text-transform:uppercase;letter-spacing:.07em;color:var(--tinta3);margin:22px 0 8px;font-weight:600}
      .pemodBarra{display:flex;height:10px;border-radius:5px;overflow:hidden;margin:4px 0 6px;background:var(--borde)}
      .pemodBarra i{display:block;height:100%}
      .pemodLeyenda{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;color:var(--tinta2)}
      .pemodLeyenda span{display:inline-flex;align-items:center;gap:6px}
      .pemodLeyenda i{width:9px;height:9px;border-radius:3px;display:inline-block}
      .pemodTabla td.tot,.pemodTabla tr.tot td{font-weight:650}
      .pemodTabla td.ano{text-align:left}
      .pemodRenta{border:1px solid var(--borde);border-radius:12px;padding:14px 16px;line-height:1.55}
      .pemodRenta b{font-variant-numeric:tabular-nums}
      .pemodNota{margin:10px 0 0;line-height:1.5}
      #planEmpleoMod .av{margin:14px 0 0}
    `;
    document.head.appendChild(st);
  }

  const pct = (a, b) => (b ? G.fmtPct(a / b, 1) : "—");
  const colEmpresa = () => G.css("--s1");
  const colSeguro = () => G.css("--s11");
  const colTu = () => G.css("--s3");

  /* ---------------------------------------------- ficha del producto */
  function ficha(p, color) {
    const sec = seccion("planEmpleoMod", "fondoFicha");
    if (!sec) return;
    if (!p || p.tipoClave !== "pension") { oculta(sec); return; }
    sec.style.setProperty("--c", color);
    if (datos.datos === null) {
      sec.hidden = false;
      sec.innerHTML = `<header><h2>Empresa y tú</h2></header><p class="subt" style="margin:14px 0 0">Leyendo las aportaciones…</p>`;
      datos.trae().then(() => { if (M.util.fichaActual() === p.id && visible("fondos")) ficha(p, color); });
      return;
    }
    const e = datos.datos.planes[p.id];
    if (!e) {
      if (datos.error) { sec.hidden = false; sec.innerHTML = `<header><h2>Empresa y tú</h2></header><p class="subt" style="margin:14px 0 0">${escH(datos.error)}</p>`; }
      else oculta(sec);
      return;
    }
    sec.hidden = false;
    pinta(sec, p, e);
  }

  function pinta(sec, p, e) {
    const t = e.totales;
    const empresa = t.empresa + t.seguro, tu = t.personal, total = t.importe;
    const valor = Number(p.valor || 0);
    const ganancia = valor - total;
    const hoy = M.util.hoy(), anoHoy = hoy.slice(0, 4);

    const kpis = kpisHtml([
      { e: "Vale hoy", v: G.fmtEur(valor), n: `aportado ${G.fmtEur(total)}` },
      { e: "Ha puesto la empresa", v: G.fmtEur(empresa), n: `${pct(empresa, total)} · ${G.fmtEur(t.seguro)} de seguro` },
      { e: "Has puesto tú", v: G.fmtEur(tu), n: `${pct(tu, total)} de lo aportado` },
      { e: "Ganancia del plan", v: signo(ganancia), n: `${pct(ganancia, total)} sobre lo aportado${p.tir != null ? ` · TIR ${G.fmtPct(p.tir, 2)}` : ""}` },
      { e: "Por cada € tuyo", v: tu > 0 ? `×${num(valor / tu, 2)}` : "—", n: "lo que vale hoy el plan / lo que has puesto tú" },
      { e: "Sobre lo tuyo", v: tu > 0 ? signo(valor - tu) : "—", n: tu > 0 ? `${pct(valor - tu, tu)} sobre lo que has puesto tú` : "" },
    ]);

    // Reparto del valor de hoy: lo de la empresa, lo tuyo y lo que ha ganado el plan (como el Excel).
    const partes = [
      { n: "Empresa", v: t.empresa, c: colEmpresa() },
      { n: "Seguro", v: t.seguro, c: colSeguro() },
      { n: "Tú", v: tu, c: colTu() },
      { n: ganancia >= 0 ? "Ganancia" : "Pérdida", v: Math.abs(ganancia), c: G.css("--s4") },
    ].filter(x => x.v > 0);
    const base = partes.reduce((a, x) => a + x.v, 0) || 1;
    const barra = `<div class="pemodBarra">${partes.map(x => `<i style="width:${(x.v / base * 100).toFixed(2)}%;background:${x.c}" title="${x.n}"></i>`).join("")}</div>
      <div class="pemodLeyenda">${partes.map(x => `<span><i style="background:${x.c}"></i>${x.n} ${G.fmtEur(x.v)} · ${G.fmtPct(x.v / base, 1)}</span>`).join("")}</div>`;

    const avisos = [];
    if (t.nSinRepartir) {
      avisos.push(`Hay <b>${t.nSinRepartir}</b> ${t.nSinRepartir === 1 ? "aportación" : "aportaciones"} sin repartir
        (${G.fmtEur(t.sinRepartir)}): no cuentan ni como de la empresa ni como tuyas. Edítalas en Mis datos → Movimientos
        y pon en la nota, por ejemplo, «PE · empresa 133,17 · seguro 8,01 · personal 20,84».`);
    }
    if (t.descuadres) {
      avisos.push(`En <b>${t.descuadres}</b> ${t.descuadres === 1 ? "aportación" : "aportaciones"}, empresa + seguro + personal
        no suma el importe. Revisa la nota o el importe.`);
    }
    if (Math.abs((p.aportado || 0) - total) >= 0.01) {
      avisos.push(`Rumbo cuenta ${G.fmtEur(p.aportado || 0)} aportados y aquí salen ${G.fmtEur(total)} (algún traspaso o
        rescate). Las cifras de empresa y tú solo miran las aportaciones.`);
    }

    // ---- año a año
    const anos = e.anos;
    const filas = anos.map(y => {
      const enCurso = y.ano === anoHoy;
      return `<tr>
        <td class="ano">${y.ano}${enCurso ? " *" : ""}</td>
        <td>${G.fmtEur(y.empresa)}</td><td>${G.fmtEur(y.seguro)}</td><td>${G.fmtEur(y.personal)}</td>
        <td class="tot">${G.fmtEur(y.total)}</td><td>${G.fmtEur(y.acumulado)}</td>
        <td>${G.fmtEur(y.renta.reduce)}</td>
        <td>${G.fmtEur(y.renta.tope)}</td>
        <td>${y.renta.exceso > 0 ? `<span class="neg">+${G.fmtEur(y.renta.exceso)} de más</span>` : G.fmtEur(y.renta.teQueda)}</td>
      </tr>`;
    }).join("");
    const pie = `<tr class="tot"><td class="ano">Total</td><td>${G.fmtEur(t.empresa)}</td><td>${G.fmtEur(t.seguro)}</td>
      <td>${G.fmtEur(tu)}</td><td>${G.fmtEur(total)}</td><td></td><td></td><td></td><td></td></tr>`;

    // ---- la Renta de este año
    const yH = anos.find(y => y.ano === anoHoy);
    let renta = "";
    if (yH) {
      const emp = yH.empresa + yH.seguro, r = yH.renta;
      renta = `<h3>Para la Renta de ${anoHoy}</h3><div class="pemodRenta">
        Este año la empresa lleva <b>${G.fmtEur(emp)}</b> (con el seguro) y tú <b>${G.fmtEur(yH.personal)}</b>: en total
        <b>${G.fmtEur(r.reduce)}</b> que bajan tu base imponible general (lo de la empresa ya va en tu nómina como retribución
        en especie y sale en el certificado de la gestora).<br>
        Con lo que pone la empresa, <b>tú puedes aportar hasta ${G.fmtEur(r.tope)}</b> al plan de empleo con derecho a reducción
        ${r.exceso > 0 ? `y llevas <b class="neg">${G.fmtEur(r.exceso)} de más</b>` : `y <b>te quedan ${G.fmtEur(r.teQueda)}</b>`}
        (si tu plan admite aportaciones voluntarias; pregunta en BBVA o en tu empresa).
        ${emp <= 1500 ? `<br>Como la empresa pone 1.500 € o menos, tu tope sale de multiplicar lo suyo (×2,5 hasta 500 €; luego
        1.250 € + 0,25 × lo que pase de 500 €). Si cobras más de 60.000 € brutos de esa empresa, tu tope es lo mismo que pone ella.` : ""}
        <p class="subt pemodNota">Cuentas con lo apuntado hasta hoy: la empresa aún puede aportar en lo que queda de año y tu tope
        sube con ella. Rumbo no mira dos cosas: el 30 % de tus rendimientos netos del trabajo y los 1.500 € generales
        (para planes individuales, o lo que pases de tu tope aquí si no los usas). Al rescatar, todo el plan (lo tuyo, lo de la
        empresa y lo ganado) tributa como rendimiento del trabajo. Orientativo: no es asesoramiento fiscal.</p>
      </div>`;
    }

    sec.innerHTML = `
      <header><h2>Empresa y tú</h2>
        <span class="subt">Sale de la nota de cada aportación («PE · empresa … · seguro … · personal …»)</span></header>
      ${kpis}
      ${barra}
      ${avisos.map(a => `<div class="av"><span>⚠</span><span>${a}</span></div>`).join("")}
      <h3>Año a año</h3>
      <div class="envGraf" id="pemodGraf"></div>
      <div class="tablaEnv" style="margin-top:14px"><table class="dt pemodTabla">
        <thead><tr><th style="text-align:left">Año</th><th>Empresa</th><th>Seguro</th><th>Tú</th><th>Total</th><th>Acumulado</th>
          <th title="Lo que baja tu base imponible general ese año (empresa + tú, con los topes)">Reduce en la Renta</th>
          <th title="Lo máximo que puedes aportar tú al plan de empleo según lo que pone la empresa (art. 52 LIRPF)">Tu tope</th>
          <th title="Lo que te quedaba (o te queda) por aportar tú con derecho a reducción">Te quedaba</th></tr></thead>
        <tbody>${filas}</tbody><tfoot>${pie}</tfoot></table></div>
      ${anos.some(y => y.ano === anoHoy) ? `<p class="subt pemodNota">* ${anoHoy}: hasta el ${G.fmtFecha(hoy)}.</p>` : ""}
      ${renta}`;

    G.barrasAgrupadas(sec.querySelector("#pemodGraf"), {
      categorias: anos.map(y => y.ano), alto: 220,
      series: [
        { nombre: "Empresa (con seguro)", color: colEmpresa(), valores: anos.map(y => y.empresa + y.seguro) },
        { nombre: "Tú", color: colTu(), valores: anos.map(y => y.personal) },
      ],
    });
  }

  M.registra({ ficha });
})();
