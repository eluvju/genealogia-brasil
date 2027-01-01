/* ==================== Pesquisa ====================
   O acompanhamento do trabalho, de pesquisa.json. Sem o arquivo, a aba não aparece. */
const PESQ = D.pesquisa || null;
PAGINAS.pesquisa = (() => {
  const sec = $('#aba-pesquisa'), GRAUS = [['quase', 'Quase certeza'], ['provavel', 'Provável'], ['pode', 'Pode ser'], ['caiu', 'Hipóteses que caíram']], SITUACOES = { usado: 'Usado na árvore', descartado: 'É de outra pessoa', aberto: 'Falta ler', pista: 'É só pista' };
  const dia = d => /^\d{4}-\d\d-\d\d$/.test(d || '') ? d.split('-').reverse().join('/') : d, frase = l => l.filter(Boolean).join(', '); let parte = '', termo = '';
  const linha = (t, ps, link) => `<li><h4>${T(t)}</h4>${ps.filter(p => p && p[1]).map(([rot, x]) => `<p>${rot ? `<b>${rot}</b> ` : ''}${T(x)}</p>`).join('')}${link ? `<p><a href="${esc(link)}" target="_blank" rel="noopener noreferrer">Abrir o papel</a></p>` : ''}</li>`;
  const lista = l => `<ul class="rsX">${l.join('')}</ul>`, grupo = (t, l) => l.length ? `<details class="pqD"><summary><span>${T(t)}</span><small>${l.length}</small>${icone('seta')}</summary>${lista(l)}</details>` : '';
  const porTipo = l => { const g = new Map(); for (const x of l) { const k = maiuscula(x.tipo || 'outros'); if (!g.has(k)) g.set(k, []); g.get(k).push(x); } return [...g].sort((a, b) => b[1].length - a[1].length); };
  const passo = x => linha(x.titulo, [['', x.texto], ['Onde:', x.onde]], x.link);
  const partes = () => {
    const { passos = [], hipoteses = [], registros = [], buscas = [], mudancas = [], listas = [] } = PESQ, da = x => x.quem === 'familia', meus = passos.filter(x => !da(x)), deles = passos.filter(da);
    return [
      ['passos', 'Próximos passos', 'O que ainda dá para procurar.', meus.length && lista(meus.map(passo))],
      ['familia', 'Só a família consegue', 'O papel guardado em casa, o pedido no cartório, a pergunta para quem lembra.', deles.length && lista(deles.map(passo))],
      ['hipoteses', 'Hipóteses', 'O que se acha, mas ainda não está provado, e o papel que resolveria.', GRAUS.map(([g, t]) => grupo(t, hipoteses.filter(x => x.grau === g).map(x => linha(x.titulo, [['', x.texto], ['Contra:', x.contra], ['O que resolve:', x.falta]], x.link)))).join('')],
      ['registros', 'Registros', 'Os papéis que já foram abertos, também os que eram de outra pessoa.', porTipo(registros).map(([t, l]) => grupo(t, l.map(x => linha(x.titulo, [['', x.texto], ['', frase([x.ano, x.lugar])], ['', frase([SITUACOES[x.situacao], x.lido && `lido em ${x.lido}`])]], x.link)))).join('')],
      ['buscas', 'Diário de buscas', 'Onde já se procurou, também quando não achou, para ninguém repetir.', grupo('Todas as buscas', [...buscas].reverse().map(x => linha(x.procurei, [['', x.resultado], ['', frase([dia(x.dia), x.onde, x.lugar, x.anos])], ['Falta:', x.falta]], x.link)))],
      ...listas.map((l, i) => ['lista' + i, l.titulo, l.texto || '', grupo('Ver a lista', (l.itens || []).map(x => linha(x.titulo, [['', x.texto]], x.link)))]),
      ['mudancas', 'O que mudou', 'Da novidade mais nova para a mais antiga.', mudancas.map((m, i) => `<details class="pqD"${i ? '' : ' open'}><summary><span>${T(dia(m.quando) || 'Sem data')}</span><small>${m.itens.length}</small>${icone('seta')}</summary><ul class="pqM">${m.itens.map(x => `<li>${T(x)}</li>`).join('')}</ul></details>`).join('')],
    ].filter(p => p[3]);
  };
  const liso = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  /* A busca abre os grupos em que achou e esconde o resto */
  function filtra() {
    const q = liso(termo.trim()); let achou = false;
    for (const s of $$('.dvG', sec)) {
      for (const li of $$('li', s)) li.hidden = !!q && !liso(li.textContent).includes(q);
      for (const d of $$('.pqD', s)) { const tem = $$('li', d).some(li => !li.hidden); d.hidden = !tem; if (q) d.open = tem; }
      s.hidden = !!parte && s.dataset.parte !== parte || !$$('li', s).some(li => !li.hidden); achou ||= !s.hidden;
    }
    $('.vazioP', sec).hidden = achou; $$('[data-parte].pil', sec).forEach(b => b.setAttribute('aria-pressed', b.dataset.parte === parte));
  }
  function pinta() {
    if (!PESQ) return; const l = partes(), n = k => (PESQ[k] || []).length, conta = [n('registros') && plu(n('registros'), 'registro aberto', 'registros abertos'), n('buscas') && plu(n('buscas'), 'busca anotada', 'buscas anotadas')].filter(Boolean).join(' e ');
    sec.innerHTML = `<div class="pg pqP">${pagina.cabeca('Pesquisa', `O acompanhamento do trabalho${conta ? `: ${conta}` : ''}.`)}
      <div class="buscaA">${icone('busca')}<input type="search" id="pqBusca" placeholder="Procurar na pesquisa" aria-label="Procurar na pesquisa" autocomplete="off" spellcheck="false" value="${esc(termo)}"></div>
      ${l.length > 1 ? `<div class="filtrosP" role="group" aria-label="Que parte mostrar"><div>${l.map(p => `<button type="button" class="pil" data-parte="${p[0]}" aria-pressed="false"><span>${T(p[1])}</span></button>`).join('')}</div></div>` : ''}
      ${l.map(([k, t, s, h]) => `<section class="dvG" data-parte="${k}"><h3>${T(t)}</h3>${s ? `<p>${T(s)}</p>` : ''}${h}</section>`).join('')}<p class="vazioP" role="status" hidden>Nada com essa palavra.</p></div>`;
    filtra(); pagina.estreia(sec);
  }
  sec.addEventListener('click', e => { const b = e.target.closest('.pil[data-parte]'); if (!b) return; parte = parte === b.dataset.parte ? '' : b.dataset.parte; filtra(); const y = $('.filtrosP', sec).previousElementSibling.offsetTop - 12; if (sec.scrollTop > y) sec.scrollTop = Math.max(0, y); });
  sec.addEventListener('input', e => { if (e.target.id === 'pqBusca') { termo = e.target.value; filtra(); } });
  return pinta;
})();
