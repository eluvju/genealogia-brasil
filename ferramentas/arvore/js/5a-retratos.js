/* O retrato de cada pessoa: no cartão da Árvore, no alto da ficha e nas listas, no lugar das letras. Vem do campo `retrato` da ficha, já conferido pelo monta.py:
     docs   de que papéis ele sai. É um pedaço de foto que já está na página, e só aparece quando todos eles podem mostrar a foto
     foto   ou um arquivo só dele
     corte  [x, y, largura], de 0 a 1. A altura sai sozinha, no formato 3 por 4
     por    quem diz que é aquela pessoa
   Quem está vivo só mostra retrato com --com-vivos e "Esconder vivos" desligado. */
const { retratoDe, retratoNo, retratoSVG, retratoFicha } = (() => {
  const prontos = new Map(); // chave -> o recorte. Vazio enquanto não fica pronto
  /* O retrato que pode aparecer agora, ou null */
  function retratoDe(id) {
    const n = noDe(id), r = n && !omite(n) && fichaDe(n.id).retrato; if (!r) return null;
    const ds = (r.docs || []).map(k => DOCS.get(k)), src = r.docs ? ds.length > 0 && ds.every(foto) && foto(ds[0]) : D.fotos[r.foto]; if (!src) return null;
    return { chave: [r.docs ? r.docs[0] : r.foto, ...(r.corte || [])].join('|'), src, corte: r.corte, por: r.por, doc: ds[0] || null };
  }
  /* Recorta uma vez só. Quem já foi desenhado recebe a imagem assim que ela fica pronta */
  function recorte(r) {
    if (prontos.has(r.chave)) return prontos.get(r.chave); prontos.set(r.chave, ''); const i = new Image();
    i.onload = () => {
      const W = i.naturalWidth, H = i.naturalHeight, l = r.corte ? r.corte[2] * W : Math.min(W, H * 3 / 4), a = l * 4 / 3, x = r.corte ? r.corte[0] * W : (W - l) / 2, y = r.corte ? r.corte[1] * H : (H - a) / 4; // sem corte: o meio da foto, um pouco para cima
      const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = Math.max(1, Math.round(Math.min(300, l))); c.height = Math.round(c.width * 4 / 3); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingQuality = 'high'; g.drawImage(i, x, y, l, a, 0, 0, c.width, c.height);
      prontos.set(r.chave, c.toDataURL('image/jpeg', .9)); $$('[data-ret]').filter(e => e.dataset.ret === r.chave).forEach(e => e.setAttribute(e.localName === 'image' ? 'href' : 'src', prontos.get(r.chave)));
    };
    i.src = r.src; return '';
  }
  const retratoNo = (r, alt = '') => { const s = recorte(r); return `<img data-ret="${esc(r.chave)}" alt="${esc(alt)}"${s ? ` src="${s}"` : ''}>`; };
  /* No cartão da Árvore. O canto redondo vai escrito no desenho, porque a imagem salva não leva a folha de estilo */
  const retratoSVG = (r, x, y, w, h) => S('image', { x: n2(x), y: n2(y), width: n2(w), height: n2(h), preserveAspectRatio: 'xMidYMid slice', style: 'clip-path:inset(0 round 6px)', 'data-ret': r.chave, href: recorte(r) || null });
  /* No alto da ficha: o retrato, quem diz que é a pessoa e o caminho para a foto de onde ele saiu */
  function retratoFicha(n) {
    const r = retratoDe(n.id); if (!r) return ''; const im = retratoNo(r, 'Retrato de ' + nomeDe(n.id));
    return `<figure class="retP">${r.doc ? `<button type="button" data-doc="${esc(r.doc.slug)}" aria-label="Abrir a foto de onde saiu o retrato">${im}</button>` : im}${r.por ? `<figcaption>${T(r.por)}</figcaption>` : ''}</figure>`;
  }
  return { retratoDe, retratoNo, retratoSVG, retratoFicha };
})();
