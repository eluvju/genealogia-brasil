#!/usr/bin/env python3
"""As fotos sem nome da caixa de sapato viram uma página: a avó toca no rosto, diz quem é, e a resposta volta para a sua pasta.

  python3 ferramentas/quem_e.py                          junta as fotos sem ninguém anotado em minha-familia/quem-e.html
  python3 ferramentas/quem_e.py fotos/album-1950         só as fotos desta pasta de minha-familia
  python3 ferramentas/quem_e.py --tirar IMG_2031.jpg     faz a página sem esta foto. Pode repetir
  python3 ferramentas/quem_e.py --max 10                 menos fotos por vez, para não cansar nem pesar (o normal é 20)
  python3 ferramentas/quem_e.py trazer respostas.txt     guarda as respostas ao lado de cada foto

Abra no computador e sente do lado dela, ou mande a página como arquivo. Uma foto por vez, letra grande: ela toca em cada rosto e
escreve o nome, conta onde e quando foi, ou diz que não sabe. No fim, um botão copia ou manda tudo de volta. Foto sem nome é a que
some primeiro: só quem conheceu sabe quem é.

As fotos vão dentro do arquivo. O script olha só a pasta fotos/ e mostra o nome de cada uma que entrou: abra a página e confira antes
de mandar. Foto de documento e foto de gente viva não saem do computador: tire com --tirar. Mande só para quem é da família.

No iPhone e no iPad o arquivo abre só como prévia, e a página não funciona: ela mesma avisa. Use um computador ou um Android.
Ela não precisa de internet, não manda nada sozinha e guarda o que já foi escrito naquele aparelho. "trazer" escreve um .txt com o
nome da foto, que o nomes.py já sabe ler, e soma os nomes no arquivos.csv. Se o texto já existe, a resposta vai para o fim dele.
Nada é apagado, e só minha-familia/ é tocada.
"""
import argparse
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import arquivos  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402
import tabela_csv  # noqa: E402

CASA = AQUI.parent / "minha-familia"
ABRE = {".jpg", ".jpeg", ".png", ".webp"}  # o que todo navegador mostra
TETO = 15_000_000
# "não lembro", "sei lá", "acho que é a Rita" e "Rita?" ficam escritos ao lado da foto, mas não viram nome no índice
SEM_CERTEZA = re.compile(r"(?:nao|nem sei|sei la|esqueci|desconheci\w*|ninguem|sem nome|talvez|acho|parece|sera|nunca vi)\b|.*\?")
PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Quem é?</title>
<script>document.documentElement.dataset.js = 'vai'; // a prévia do iPhone e do Mac não roda isto, e aí aparece o aviso de .semjs</script>
<style>
html:not([data-js]) body>:not(.semjs),[data-js] .semjs{display:none!important}.semjs{max-width:680px;margin:0 auto;padding:max(32px,8vh) 24px 48px}.semjs ul{padding:0;margin:26px 0;list-style:none;border-top:1px solid var(--fio)}.semjs li{padding:14px 0;border-bottom:1px solid var(--fio)}.semjs li b{display:block}
:root{color-scheme:light;--fundo:#f6f1e7;--folha:#fffdf8;--tinta:#221d16;--leve:#665d50;--fio:#d9cfbd;--cor:#7a3b22;--sobre:#fff;--serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;--sans:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--fundo:#17130e;--folha:#221d16;--tinta:#f5eee2;--leve:#b9ad9a;--fio:#453c30;--cor:#e2a17f;--sobre:#2a1409}}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--tinta);font:20px/1.5 var(--sans)}button,input,textarea{font:inherit;color:inherit}[hidden]{display:none!important}
main{max-width:1180px;margin:0 auto;padding:20px 20px 120px}h1,h2{font-family:var(--serif);font-weight:600;line-height:1.15;margin:0;text-wrap:balance}h1{font-size:44px}h2{font-size:32px}p{margin:12px 0}.leve{color:var(--leve)}
.capa{max-width:680px;margin:8vh auto 0}.passos{padding:0;list-style:none;margin:28px 0}.passos li{padding:14px 0;border-top:1px solid var(--fio)}
.bt{min-height:56px;padding:0 26px;border-radius:28px;border:2px solid var(--cor);background:none;color:var(--cor);font-weight:600;cursor:pointer}.bt.cheio{background:var(--cor);color:var(--sobre)}.bt:disabled{opacity:.4;cursor:default}:is(.bt,.marca,input,textarea,.tira):focus-visible{outline:3px solid var(--cor);outline-offset:3px}
.foto{display:grid;gap:28px;align-items:start}@media (min-width:900px){.foto{grid-template-columns:minmax(0,1.35fr) minmax(320px,1fr)}.quadro{position:sticky;top:20px}}
.quadro{position:relative;line-height:0;background:#0001;touch-action:manipulation;text-align:center}.quadro>span{position:relative;display:inline-block;cursor:crosshair}.quadro img{max-width:100%;max-height:74vh;display:block}
.marca{position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid #fff;background:#7a3b22;color:#fff;font:700 20px/1 var(--sans);box-shadow:0 2px 10px #0008;cursor:pointer;padding:0}
.gente{list-style:none;margin:16px 0;padding:0}.gente li{display:grid;grid-template-columns:44px minmax(0,1fr) 48px;gap:10px;align-items:center;margin:0 0 12px}.gente b{width:44px;height:44px;border-radius:50%;background:var(--cor);color:var(--sobre);display:grid;place-items:center}
input,textarea{width:100%;min-height:54px;padding:10px 14px;border:1px solid var(--leve);border-radius:10px;background:var(--folha)}textarea{min-height:110px;resize:vertical}label{display:block;margin:14px 0 4px;font-weight:600}.tira{min-height:48px;border:0;background:none;font-size:26px;color:var(--leve);cursor:pointer;border-radius:50%}
nav{position:fixed;left:0;right:0;bottom:0;background:var(--folha);border-top:1px solid var(--fio);display:flex;gap:12px;justify-content:center;align-items:center;padding:12px 16px calc(12px + env(safe-area-inset-bottom))}nav span{min-width:90px;text-align:center;font-variant-numeric:tabular-nums}
.acoes{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:17px/1.5 var(--sans);background:var(--folha);border:1px solid var(--fio);border-radius:10px;padding:18px}
@media (max-width:560px){h1{font-size:36px}h2{font-size:27px}main{padding:14px 14px 110px}.bt{padding:0 16px}nav span{min-width:64px}}
</style></head><body>
<div class="semjs"><h1>Quem é?</h1><p><b>Aqui é só uma prévia, e nela os botões não funcionam.</b> As fotos estão no arquivo: falta abrir em outro lugar.</p>
<ul><li><b>No iPhone e no iPad</b>Não dá para usar por aqui. Abra em um computador, ou veja as fotos junto com quem mandou.</li><li><b>No Android</b>Toque no arquivo e escolha o Chrome ou outro navegador.</li><li><b>No computador</b>Salve o arquivo e abra com dois cliques.</li></ul><p>Já está no navegador? Atualize o navegador e abra de novo.</p></div>
<main>
<section class="capa" id="capa"><h1>Quem é?</h1><p>A família guardou estas fotos, e ninguém escreveu os nomes atrás. Você conhece alguém?</p>
<ul class="passos"><li>Toque no rosto da pessoa e escreva quem é. Vale o apelido, ou "a irmã da Rita".</li><li>Não conhece ninguém? Passe para a próxima.</li><li>No fim, mande as respostas de volta. Pode parar e continuar outro dia, neste mesmo aparelho.</li></ul>
<label for="quem">Seu nome</label><input id="quem" autocomplete="name"><div class="acoes"><button class="bt cheio" id="comeca" type="button">Ver as fotos</button></div></section>
<section class="foto" id="foto" hidden><div class="quadro"><span id="quadro"><img id="img" alt=""></span></div><div><h2 id="tit" tabindex="-1"></h2><p class="leve" id="dica">Toque em um rosto na foto.</p><ol class="gente" id="gente"></ol><button class="bt" id="semRosto" type="button">Escrever um nome sem marcar</button>
<label for="onde">Onde foi?</label><input id="onde"><label for="quando">Quando foi, mais ou menos?</label><input id="quando" placeholder="uns anos depois da guerra, 1950..."><label for="historia">Lembra de alguma coisa desse dia?</label><textarea id="historia"></textarea></div></section>
<section id="fim" hidden><h2 tabindex="-1" id="fimT">Obrigado!</h2><p id="fimP"></p><div class="acoes"><button class="bt cheio" id="manda" type="button">Mandar as respostas</button><button class="bt" id="copia" type="button">Copiar</button><button class="bt" id="baixa" type="button">Baixar em arquivo</button></div><p role="status" id="aviso"></p><pre id="texto"></pre></section>
</main><nav id="nav" hidden><button class="bt" id="volta" type="button">Voltar</button><span id="conta"></span><button class="bt cheio" id="vai" type="button">Próxima</button></nav>
<script type="application/json" id="fotos">@@FOTOS@@</script>
<script>
const $ = s => document.getElementById(s), FOTOS = JSON.parse($('fotos').textContent), CHAVE = 'quem-e:@@CHAVE@@';
let eu = {}, i = -1;
try { eu = JSON.parse(localStorage.getItem(CHAVE)) || {}; } catch { /* página sem memória: segue valendo enquanto está aberta */ }
eu.r ||= {}; $('quem').value = eu.quem || '';
const guarda = () => { try { localStorage.setItem(CHAVE, JSON.stringify(eu)); } catch { /* idem */ } };
const da = n => eu.r[FOTOS[n].nome] ||= { gente: [], onde: '', quando: '', historia: '' };
const limpo = s => String(s || '').replace(/\s+/g, ' ').trim();
const respondida = r => r && (r.gente.some(g => limpo(g.nome)) || limpo(r.onde) || limpo(r.quando) || limpo(r.historia));
function gente(foco) {
  const r = da(i); $('gente').replaceChildren(); document.querySelectorAll('.marca').forEach(m => m.remove());
  $('dica').hidden = r.gente.length > 0;
  r.gente.forEach((g, n) => {
    const li = document.createElement('li'), b = document.createElement('b'), c = document.createElement('input'), t = document.createElement('button');
    b.textContent = n + 1; c.value = g.nome; c.placeholder = 'Quem é?'; c.setAttribute('aria-label', `Nome da pessoa ${n + 1}`); c.autocomplete = 'off'; c.oninput = () => { g.nome = c.value; guarda(); };
    t.type = 'button'; t.className = 'tira'; t.textContent = '×'; t.setAttribute('aria-label', `Tirar a pessoa ${n + 1}`); t.onclick = () => { r.gente.splice(n, 1); guarda(); gente(); };
    li.append(b, c, t); $('gente').append(li); if (n === foco) c.focus();
    if (g.x != null) { const m = document.createElement('button'); m.type = 'button'; m.className = 'marca'; m.textContent = n + 1; m.style.left = g.x + '%'; m.style.top = g.y + '%'; m.setAttribute('aria-label', `Pessoa ${n + 1}: ${g.nome || 'sem nome'}`); m.onclick = e => { e.stopPropagation(); c.focus(); }; $('quadro').append(m); }
  });
}
function mostra(n) {
  i = n; const fim = n >= FOTOS.length; $('capa').hidden = true; $('foto').hidden = fim; $('fim').hidden = !fim; $('nav').hidden = false; $('vai').hidden = fim;
  $('conta').textContent = fim ? 'Fim' : `${n + 1} de ${FOTOS.length}`; scrollTo(0, 0);
  if (fim) { const l = FOTOS.filter(f => respondida(eu.r[f.nome])).length; $('fimP').textContent = l ? `Você falou de ${l} de ${FOTOS.length} fotos. Agora mande de volta para quem te enviou a página.` : 'Nenhuma foto respondida ainda. Toque em Voltar para tentar de novo.'; $('texto').textContent = texto(); for (const b of ['manda', 'copia', 'baixa']) $(b).disabled = !l; $('fimT').focus(); return; }
  const r = da(n); $('img').src = FOTOS[n].src; $('img').alt = `Foto ${n + 1}`; $('tit').textContent = `Foto ${n + 1}`; for (const k of ['onde', 'quando', 'historia']) $(k).value = r[k]; $('volta').disabled = !n; $('vai').textContent = n + 1 < FOTOS.length ? 'Próxima' : 'Terminar'; gente(); $('tit').focus({ preventScroll: true });
}
function texto() {
  const d = new Date(), hoje = [d.getDate(), d.getMonth() + 1].map(x => String(x).padStart(2, '0')).join('/') + '/' + d.getFullYear(), l = [`Quem é? Respostas de ${limpo(eu.quem) || 'alguém da família'}, em ${hoje}`];
  for (const f of FOTOS) { const r = eu.r[f.nome]; if (!respondida(r)) continue; l.push('', `Foto: ${f.nome}`);
    r.gente.forEach((g, n) => { if (limpo(g.nome)) l.push(`${n + 1}. ${limpo(g.nome)}${g.x != null ? ` [${Math.round(g.x)}% da esquerda, ${Math.round(g.y)}% do alto]` : ''}`); });
    for (const [k, t] of [['onde', 'Onde'], ['quando', 'Quando'], ['historia', 'Lembrança']]) if (limpo(r[k])) l.push(`${t}: ${limpo(r[k])}`); }
  return l.join('\n') + '\n';
}
$('comeca').onclick = () => { eu.quem = $('quem').value; guarda(); const n = FOTOS.findIndex(f => !respondida(eu.r[f.nome])); mostra(n < 0 ? FOTOS.length : n); };
$('vai').onclick = () => mostra(i + 1); $('volta').onclick = () => mostra(i - 1);
$('quadro').onclick = e => { const q = $('img').getBoundingClientRect(), r = da(i); r.gente.push({ nome: '', x: Math.min(100, Math.max(0, (e.clientX - q.left) / q.width * 100)), y: Math.min(100, Math.max(0, (e.clientY - q.top) / q.height * 100)) }); guarda(); gente(r.gente.length - 1); };
$('semRosto').onclick = () => { const r = da(i); r.gente.push({ nome: '' }); guarda(); gente(r.gente.length - 1); };
for (const k of ['onde', 'quando', 'historia']) $(k).oninput = e => { da(i)[k] = e.target.value; guarda(); };
const diz = t => { $('aviso').textContent = t; };
async function copia() { try { await navigator.clipboard.writeText(texto()); } catch { const s = getSelection(), g = document.createRange(); g.selectNodeContents($('texto')); s.removeAllRanges(); s.addRange(g); if (!document.execCommand('copy')) return diz('Não deu para copiar sozinho. O texto está marcado embaixo: copie por ali.'); } diz('Copiado. Agora cole na conversa com quem te mandou a página.'); }
$('copia').onclick = copia; $('manda').onclick = async () => { if (!navigator.share) return copia(); try { await navigator.share({ text: texto() }); } catch (e) { if (e.name !== 'AbortError') copia(); } };
$('baixa').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([texto()], { type: 'text/plain' })); a.download = 'respostas.txt'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); diz('Baixei o arquivo respostas.txt.'); };
document.documentElement.dataset.js = 'pronta';
</script>
<script>if (document.documentElement.dataset.js !== 'pronta') delete document.documentElement.dataset.js; // navegador velho: melhor o aviso do que botões que não respondem</script>
</body></html>
"""


def sem_nome(casa, pasta=None):
    """As fotos sem ninguém anotado: nem no índice, nem em um .txt ao lado."""
    indice = {x["arquivo"]: x for x in arquivos.ler(casa)}
    # entrada/ tem de tudo que ninguém leu, até documento de gente viva: só entra se a pessoa pedir pelo nome
    todas = [p for p in arquivos.todos(casa, [pasta or "fotos"]) if p.suffix.lower() in arquivos.IMAGEM]
    return [p for p in todas if not (indice.get(p.relative_to(casa).as_posix()) or {}).get("pessoas") and not p.with_suffix(".txt").exists()]


def tira(casa, fotos, nomes_fora):
    """As fotos sem as que a pessoa tirou, pelo caminho ou só pelo nome do arquivo."""
    for nome in nomes_fora:
        saem = [p for p in fotos if nome.replace("\\", "/") in (p.relative_to(casa).as_posix(), p.name)]
        if not saem:  # um nome errado deixaria na página justo a foto que era para sair
            sys.exit(f"--tirar: não achei {nome} entre as fotos sem nome. A página não foi feita.")
        fotos = [p for p in fotos if p not in saem]
    return fotos


def pagina(casa, fotos):
    prog = monta.redimensionador()
    itens = []
    for p in fotos:
        uri = monta.embute({p.name: p}, *((1400, 72, prog) if prog and p.stat().st_size > 400_000 else ()))[p.name]
        itens.append({"nome": p.relative_to(casa).as_posix(), "src": uri})
    dados = json.dumps(itens, ensure_ascii=False).replace("<", "\\u003c")
    chave = format(abs(hash_estavel([x["nome"] for x in itens])), "x")
    return PAGINA.replace("@@CHAVE@@", chave).replace("@@FOTOS@@", dados)


def hash_estavel(l):
    n = 0
    for c in "|".join(l):
        n = (n * 131 + ord(c)) % (1 << 48)
    return n


def le_respostas(texto):
    """(quem respondeu, {foto: {gente: [(nome, onde está)], linhas: [...]}}). Aguenta o que o WhatsApp muda no caminho."""
    m = re.search(r"Respostas de (.+?), em (\d\d/\d\d/\d{4})", texto)
    quem, fotos, atual = (m[1], m[2]) if m else ("", ""), {}, None
    for linha in texto.splitlines():
        linha = re.sub(r"[*_\u200e\u200f]+(?=Foto:)|^\s*[>*]\s*", "", linha).strip()
        if linha.startswith("Foto: "):
            atual = fotos.setdefault(linha[6:].strip(), {"gente": [], "linhas": []})
        elif atual is not None and linha:
            g = re.match(r"\d+\.\s*(.+?)(?:\s*\[(\d+)% da esquerda, (\d+)% do alto\])?$", linha)
            if g:
                atual["gente"].append(g[1])
            atual["linhas"].append(linha)
    return quem, fotos


def trazer(casa, arquivo):
    from buscar_texto import ler_texto
    quem, fotos = le_respostas(ler_texto(arquivo))
    if not fotos:
        sys.exit("Não achei respostas neste arquivo. Ele precisa ter linhas que começam com \"Foto: \", como a página escreve.")
    raiz, guardadas = casa.resolve(), 0
    with tabela_csv.trava(casa / "arquivos.csv"):
        indice = arquivos.ler(casa)
        for nome, r in fotos.items():
            foto = (casa / nome).resolve()
            # o arquivo de respostas passou por fora: ele só pode falar de foto que já está na pasta da família
            if raiz not in foto.parents or foto.suffix.lower() not in arquivos.IMAGEM or not foto.is_file():
                print(f"Não achei {nome} na sua pasta. Mudou de nome? Ficou de fora.")
                continue
            bloco = f"Quem é, segundo {quem[0] or 'alguém da família'}{f', em {quem[1]}' if quem[1] else ''}. É memória, e não prova.\n" + "\n".join(r["linhas"]) + "\n"
            ao_lado = foto.with_suffix(".txt")
            tinha = ao_lado.read_text("utf-8", errors="replace") if ao_lado.exists() else ""
            if bloco in tinha:
                print(f"{nome}: esta resposta já estava guardada.")
                continue
            with open(ao_lado, "a", encoding="utf-8") as f:
                f.write(("\n\n" if tinha.strip() else "") + bloco)
            guardadas += 1
            linha = next((x for x in indice if x["arquivo"] == foto.relative_to(raiz).as_posix()), None)
            novos = [g.replace("|", "/") for g in r["gente"] if not SEM_CERTEZA.match(nomes.limpo(g))]
            if linha is not None and novos:
                tem = nomes.partes(linha["pessoas"])
                linha["pessoas"] = "|".join(tem + [g for g in dict.fromkeys(novos) if nomes.limpo(g) not in {nomes.limpo(t) for t in tem}])
            print(f"{nome}: " + (", ".join(r["gente"]) or "sem nome, com lembrança"))
        if indice and guardadas:
            arquivos.gravar(casa, indice)
    print(f"\nGuardei {guardadas} {'resposta' if guardadas == 1 else 'respostas'}, cada uma em um .txt com o nome da foto.")
    if guardadas:
        print("É memória da família. Duas pessoas disseram o mesmo nome? Fica mais forte.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("oque", nargs="?", help='uma pasta de fotos dentro de minha-familia, ou "trazer"')
    ap.add_argument("respostas", nargs="?", type=Path, help="com trazer: o arquivo de texto com as respostas")
    ap.add_argument("--tirar", metavar="FOTO", action="append", default=[], help="deixa esta foto fora da página. Pode repetir")
    ap.add_argument("--max", type=int, default=20, help="quantas fotos por página (o normal é 20)")
    ap.add_argument("--saida", type=Path, help="o normal é minha-familia/quem-e.html")
    ap.add_argument("--casa", type=Path, default=CASA, help="a pasta da família (padrão: minha-familia)")
    o = ap.parse_args(argv)
    casa = o.casa
    if not casa.is_dir():
        sys.exit(f"Não achei {casa}. Crie minha-familia/ primeiro (roteiro comecar).")
    if o.oque == "trazer":
        if not o.respostas or not o.respostas.is_file():
            sys.exit("Diga o arquivo com as respostas: python3 ferramentas/quem_e.py trazer respostas.txt")
        return trazer(casa, o.respostas)
    pasta = None
    if o.oque:
        alvo = next((p for p in (casa / o.oque, Path(o.oque)) if p.is_dir()), None)
        if not alvo or casa.resolve() not in alvo.resolve().parents:
            sys.exit(f"Não achei a pasta {o.oque} dentro de {casa}.")
        pasta = alvo.resolve().relative_to(casa.resolve()).as_posix()
    fotos = tira(casa, sem_nome(casa, pasta), o.tirar)
    if o.tirar and not fotos:
        sys.exit("Você tirou todas. A página não foi feita. Se há uma feita antes, ela ainda tem as fotos: não mande.")
    boas = [p for p in fotos if p.suffix.lower() in ABRE]
    if len(boas) < len(fotos):
        print(f"{len(fotos) - len(boas)} em HEIC, TIF ou GIF ficaram de fora, porque o navegador pode não abrir. Salve como JPG.")
    if not boas:
        if not fotos:
            print(f"Nenhuma foto sem nome em {pasta or 'fotos'}/. Todas têm alguém anotado no arquivos.csv ou um .txt ao lado." + ("" if pasta else " As de entrada/ ficam de fora, porque ali pode haver documento: se são retratos, passe para fotos/."))
        return
    vao = boas[:o.max]
    texto = pagina(casa.resolve(), [p.resolve() for p in vao])
    saida = o.saida or casa / "quem-e.html"
    saida.write_text(texto, "utf-8")
    n = len(vao)
    print(f"{n} {'foto' if n == 1 else 'fotos'} em {saida}" + (f". Faltam {len(boas) - o.max}: faça outra página depois que as respostas voltarem" if len(boas) > o.max else ""))
    for p in vao:
        print(f"  {p.relative_to(casa).as_posix()}")
    print("Antes de mandar, abra a página e olhe uma por uma. Foto de documento e de gente viva não sai do computador: faça de novo com --tirar e o nome dela.")
    print("Ela tem iPhone ou iPad? Lá a página não funciona. Mostre no computador, ou use um Android.")
    if len(texto) > TETO:
        print(f"A página ficou com {len(texto) / 1e6:.0f} MB. Para mandar pelo celular, use --max menor.")
    print("Quando a resposta chegar, salve em um arquivo e rode: python3 ferramentas/quem_e.py trazer respostas.txt")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
