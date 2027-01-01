/* Ache a sua data, no alto do Ano a ano: um dia e um mês, e o que aconteceu na família nesse dia. Sem nada, os dois dias mais perto.
   Só entra quem já morreu. O dia escolhido fica na memória da página: não é gravado nem sai do aparelho. */
const suaData = (() => {
  const sec = $('#aba-tempo'), NO_MES = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]; let dia = 0, mes = 0, feito = -1, todos = [];
  const certo = s => { const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s || ''); return m && +m[2] > 0 && +m[2] < 13 ? { d: +m[1], m: +m[2], ano: +m[3] } : null; };
  const chave = x => `${x.ano}-${x.m}-${x.d}`;

  /* Tudo que tem dia e mês na árvore: o que está nas fichas, o dos parentes de lado e, por fim, o papel que nenhuma ficha conta */
  function junta() {
    const l = new Map(), usados = new Set(), tem = new Map();
    const poe = (x, k, quem, faz) => { const c = `${chave(x)}|${k}`; let e = l.get(c); if (!e) l.set(c, e = { ...x, gente: [] }); if (!e.gente.includes(quem)) e.gente.push(quem); Object.assign(e, faz(e)); };
    const vida = (n, z, nasce) => { // "antes de 12/11/1870" não é o dia, e "talvez" vai escrito embaixo
      const t = z?.texto || '', x = !/\b(?:entre|antes|depois)\b/i.test(t) && certo(/\d{1,2}\/\d{1,2}\/\d{4}/.exec(t)?.[0]); if (!x) return;
      const verbo = !nasce ? 'Morre' : /batizad/i.test(t) ? 'Batismo de' : 'Nasce', cru = n.pos ? nomeCru(n.pos) : n.nome;
      const doc = n.pos ? null : [...DOCS.values()].find(d => dataNum(d.data) === x.ano * 10000 + x.m * 100 + x.d && (n.docs.includes(d.slug) || d.titulo.includes(n.nome))); if (doc) usados.add(doc.slug);
      poe(x, verbo + n.id, n.id, () => ({ titulo: `${verbo} ${cru}`, lugar: z.lugar, doc, obs: /talvez|prov[aá]v|quase|cerca|volta|segundo|\?/i.test(t) ? t : '' }));
    };
    for (const p of D.pessoas) {
      if (p.vivo || FORA.has(p.pos) || ePista(p.pos) || ePonteiro(p.pos) || acimaDePonteiro(p.pos)) continue; const n = noDe('p' + p.pos); let nasceu = false, morreu = false;
      for (const f of p.fatos || []) {
        const x = certo(f.data), v = VIDA.exec(f.texto), casou = CASOU.test(f.texto); if (!x) continue; if (v) /^n/i.test(v[1]) ? nasceu = true : morreu = true;
        poe(x, casou ? 'casa' + (p.pos >>> 1) : v ? v[1] + p.pos : f.texto, n.id, e => ({ titulo: casou && e.titulo || tituloDe(f.texto, e.gente.map(q => noDe(q).pos)), lugar: v || casou ? '' : f.lugar, doc: (f.docs || []).map(k => DOCS.get(k)).find(Boolean) })); // o casamento está na ficha dos dois
      }
      if (!nasceu) vida(n, p.nasc, true); if (!morreu) vida(n, p.morte, false);
    }
    for (const n of GENTE.values()) if (!n.pos && !n.mesmo && !n.vivo && n.nivel !== 'pista') { vida(n, n.nasc, true); vida(n, n.morte, false); }
    for (const e of l.values()) tem.set(chave(e), [...(tem.get(chave(e)) || []), ...e.gente]);
    for (const d of DOCS.values()) { // o registro de quem está vivo não entra, nem com --com-vivos
      const x = certo(d.data), dono = d.papeis?.[0]?.pos, quem = [...new Set((d.papeis || []).map(z => z.pos))].filter(q => PES.has(q) && !VIVOS.has(q) && !FORA.has(q) && !ePista(q)).map(q => 'p' + q);
      if (!x || !quem.length || usados.has(d.slug) || VIVOS.has(dono) || /nasc|batis/i.test(d.tipo || '') && d.ano > LIMITE && !quem.includes('p' + dono) || quem.some(q => tem.get(chave(x))?.includes(q))) continue;
      l.set(`${chave(x)}|${d.slug}`, { ...x, titulo: d.titulo, lugar: d.lugar, doc: d, gente: quem.slice(0, 3) });
    }
    return [...l.values()].sort((a, b) => a.ano - b.ano);
  }
  const noAno = (d, m) => NO_MES.slice(0, m - 1).reduce((a, b) => a + b, d), diz = (d, m) => diaMes(`${d}/${m}/2000`);
  const longe = e => (noAno(e.d, e.m) - noAno(dia, mes) + 183 + 366) % 366 - 183; // de -183 a 182: depois de dezembro vem janeiro
  function acha() {
    if (feito !== refeita) { feito = refeita; todos = junta(); } const hoje = todos.filter(e => e.d === dia && e.m === mes), g = new Map(); if (hoje.length) return { hoje, perto: [] };
    for (const e of todos) { const v = longe(e); if (!g.has(v)) g.set(v, []); g.get(v).push(e); } return { hoje, perto: [...g].sort((a, b) => Math.abs(a[0]) - Math.abs(b[0]) || a[0] - b[0]).slice(0, 2) };
  }

  /* ---------- Na tela ---------- */
  const quem = id => { const n = noDe(id), rel = T(maiuscula(relacaoCom(id))); return n.pos ? pagina.pessoa(n.pos, rel) : `<button type="button" class="pgP t${n.ramo ?? 0}" data-g="${esc(n.id)}">${selo(n.nivel, n.ramo ?? 0)}<span><b>${T(nomeDe(n.id))}</b>${rel ? `<small>${rel}</small>` : ''}</span></button>`; };
  const embaixo = e => e.obs || (e.lugar && !e.titulo.includes(lugarNome(e.lugar)) ? lugarNome(e.lugar) : '');
  const linhas = l => `<ol>${l.map(e => `<li><span class="sdA">${e.ano}</span><div><p>${T(e.titulo)}</p>${embaixo(e) ? `<p class="tpO">${T(embaixo(e))}</p>` : ''}<div class="sdQ">${e.gente.map(quem).join('')}</div>${e.doc ? pagina.elo(e.doc.slug, 'Ver o papel') : ''}</div></li>`).join('')}</ol>`;
  function mostra() {
    const s = $('.sdR', sec), d = $('[name=sdDia]', sec), n = NO_MES[mes - 1] || 31; if (dia > n) d.value = dia = n; for (const o of d.options) o.hidden = o.disabled = +o.value > n;
    if (!dia || !mes) { s.innerHTML = ''; return; } const { hoje, perto } = acha(), bt = pagina.btCopia('data-copia-dia', 'Copiar para o grupo');
    s.innerHTML = hoje.length ? `<h4>Em ${diz(dia, mes)}</h4>${linhas(hoje)}${bt}` : `<h4>Em ${diz(dia, mes)}, ninguém que a gente saiba</h4>${perto.length ? `<p class="tpO">O dia pode estar num papel que ainda falta achar. O mais perto na família:</p>${perto.map(([v, l]) => `<h5>${diz(l[0].d, l[0].m)}, ${plu(Math.abs(v), 'dia', 'dias')} ${v < 0 ? 'antes' : 'depois'}</h5>${linhas(l)}`).join('')}${bt}` : ''}`;
  }
  function texto() {
    const { hoje, perto } = acha(), l = x => x.map(e => `- ${e.ano}: ${semLinks(e.titulo)}${e.obs ? ` (${semLinks(e.obs)})` : ''}`).join('\n');
    return hoje.length ? `${forte(`${diz(dia, mes)} na nossa família`)}\n${l(hoje)}` : `${forte(`Perto de ${diz(dia, mes)} na nossa família`)}\n${perto.map(([, x]) => `${diz(x[0].d, x[0].m)}\n${l(x)}`).join('\n\n')}`;
  }
  const op = (v, t, at) => `<option value="${v}"${v === at ? ' selected' : ''}>${t}</option>`;
  const html = () => `<section class="sd" aria-labelledby="sdT"><div class="sdC"><div><h3 id="sdT">Ache a sua data</h3><p class="tpO">O que aconteceu na família no dia do seu aniversário. O dia que você escolhe não sai deste aparelho, nem fica guardado.</p></div>
      <div class="sdE"><label><span class="so-fala">Dia</span><select name="sdDia">${op(0, 'Dia', dia)}${Array.from({ length: 31 }, (_, i) => op(i + 1, i ? i + 1 : '1º', dia)).join('')}</select></label><label><span class="so-fala">Mês</span><select name="sdMes">${op(0, 'Mês', mes)}${MESES.map((m, i) => op(i + 1, m, mes)).join('')}</select></label></div></div><div class="sdR" aria-live="polite"></div></section>`;
  sec.addEventListener('change', e => { if (e.target.name === 'sdDia') dia = +e.target.value; else if (e.target.name === 'sdMes') mes = +e.target.value; else return; mostra(); });
  sec.addEventListener('click', e => { const b = e.target.closest('[data-copia-dia],[data-g]'); if (!b) return; if (b.dataset.g) abreGente(b.dataset.g); else pagina.copiaDe(b, texto, 'Copiado. Cole na conversa'); });
  return { html, mostra };
})();
