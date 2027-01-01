#!/usr/bin/env python3
"""Faz da árvore um livro para imprimir: capa, quadro da família, um capítulo por geração, histórias, papéis e índice de nomes.

  python3 ferramentas/livro.py                         grava minha-familia/livro.html
  python3 ferramentas/livro.py --sem-vivos             sem o nome de quem está vivo, para mandar para fora da família
  python3 ferramentas/livro.py --titulo "Os Jatobá do Ipê" --autor "Contado por Rita"
  python3 ferramentas/livro.py --fotos-max 1100        fotos com até 1100 pontos no lado maior, para o arquivo ficar leve
  python3 ferramentas/livro.py --dados exemplo/arvore/dados --fotos exemplo/arvore/fotos --saida livro.html

Abra o arquivo no navegador e toque em "Imprimir ou salvar em PDF". Sai em folha A4, pronto para a gráfica rápida ou para dar de
presente. A avó que não usa celular lê a pesquisa inteira na mão.

O livro sai dos mesmos dados da página da árvore, com o mesmo cuidado: quem está vivo aparece só com o nome, e papel que cita gente viva
fica de fora. O que ainda não tem prova vem marcado. Nada é inventado para encher página: pessoa sem história fica com o que
se sabe. Não muda nenhum arquivo da árvore e não acessa a internet.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import monta  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"
GRAU = [("", ""), ("pai", "mãe"), ("avô", "avó"), ("bisavô", "bisavó"), ("trisavô", "trisavó"), ("tataravô", "tataravó"), ("pentavô", "pentavó"), ("hexavô", "hexavó"), ("heptavô", "heptavó"), ("octavô", "octavó"), ("nonavô", "nonavó")]
CAPITULO = ["", "Pais", "Avós", "Bisavós", "Trisavós", "Tataravós", "Pentavós", "Hexavós", "Heptavós", "Octavós", "Nonavós"]
NIVEIS = {"provado": ("Provado", "Um registro da época diz o parentesco."), "certo": ("Certeza da família", "A família conhece, ou o papel está guardado em casa."),
          "provavel": ("Provável", "Encaixa e nada desmente, mas falta o papel que diga com todas as letras."), "familia": ("Memória da família", "A família conta. Falta achar o papel."),
          "pista": ("Pista", "Só uma possibilidade. Não conta como antepassado enquanto não houver prova.")}
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
VIVA = "Pessoa viva"
PESADO = 25 * 1024 * 1024  # daqui para cima custa a abrir, e muito e-mail não aceita
CSS = """
:root{--tinta:#23201b;--leve:#6b645a;--fio:#d8d0c3;--papel:#fffdf8;--fundo:#ece7dd;--c:#7a3b22;--serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,"Noto Serif",serif;--sans:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
.t4{--c:#2b5a94}.t5{--c:#2f6d4f}.t6{--c:#93611a}.t7{--c:#6d4590}
*{box-sizing:border-box}html{background:var(--fundo)}body{margin:0;color:var(--tinta);font:11pt/1.5 var(--serif);-webkit-print-color-adjust:exact;print-color-adjust:exact}
p{margin:0 0 .6em;orphans:3;widows:3}h1,h2,h3,h4{line-height:1.15;font-weight:600;margin:0;break-after:avoid}small{font-size:.84em;color:var(--leve)}
.barra{position:sticky;top:0;z-index:2;display:flex;gap:16px;align-items:center;justify-content:center;padding:12px 16px;background:#23201b;color:#fff;font:15px/1.4 var(--sans)}
.barra button{font:600 15px var(--sans);min-height:44px;padding:0 20px;border:0;border-radius:22px;background:#fff;color:#23201b;cursor:pointer}.barra button:focus-visible{outline:3px solid #e9b872;outline-offset:2px}
.folha{width:min(210mm,100% - 24px);margin:20px auto;padding:18mm 18mm 16mm;background:var(--papel);box-shadow:0 1px 3px rgba(0,0,0,.12),0 12px 32px -16px rgba(0,0,0,.3)}
.capa{min-height:270mm;display:flex;flex-direction:column;justify-content:center;text-align:center;position:relative}.capa::before{content:"";position:absolute;inset:11mm;border:1px solid var(--fio);outline:1px solid var(--fio);outline-offset:3px}
.capa h1{font-size:38pt;letter-spacing:-.01em;text-wrap:balance;padding:0 10mm}.capa .anos{font-size:15pt;color:var(--leve);margin:7mm 0 0}.capa svg{width:92mm;margin:0 auto 14mm;display:block}.capa .autor{font-size:12pt;margin-top:22mm}.capa .feito{position:absolute;left:0;right:0;bottom:20mm;font-size:9.500pt;color:var(--leve)}
.abre{padding-bottom:7mm;margin-bottom:8mm;border-bottom:1px solid var(--fio)}.abre h2{font-size:27pt}.abre p{color:var(--leve);margin:2mm 0 0;font-size:11.500pt}
.sumario{list-style:none;padding:0;margin:0}.sumario li{padding:1.500mm 0;border-bottom:1px solid var(--fio);break-inside:avoid}.sumario b{font-size:13pt;font-weight:600}.folha a{color:inherit;text-decoration:none}@media screen{.folha a:hover{text-decoration:underline}}.sumario small{display:block;font-size:10pt}
.niveis{display:grid;grid-template-columns:auto 1fr;gap:2mm 5mm;margin:0 0 9mm;font-size:10.500pt}.niveis dt{font-weight:600}.niveis dd{margin:0;color:var(--leve)}
.quadro{display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(16,13.300mm);column-gap:7mm}.quadro div{display:flex;flex-direction:column;justify-content:center;align-self:center;position:relative;border-left:3px solid var(--c);padding:1mm 0 1mm 2.500mm;font-size:9.500pt;line-height:1.2;min-width:0;overflow-wrap:anywhere}.quadro small{font-size:8pt}.quadro .vago{border-left-style:dotted;color:var(--leve);font-style:italic}
.pessoa{padding:0 0 7mm;margin:0 0 8mm;border-bottom:1px solid var(--fio)}.pessoa:last-child{border:0;margin:0}.pessoa>header{display:grid;grid-template-columns:auto 1fr;column-gap:5mm;align-items:baseline;margin-bottom:4mm;break-inside:avoid;break-after:avoid}
.num{grid-row:span 2;align-self:start;font:600 11pt/1 var(--sans);color:#fff;background:var(--c);border-radius:50%;min-width:10mm;height:10mm;display:grid;place-items:center;padding:0 1.500mm;font-variant-numeric:tabular-nums}.num.largo{border-radius:5mm}
.pessoa h3{font-size:19pt}.pessoa header p{margin:1mm 0 0;color:var(--leve)}.selo{font:600 8pt/1 var(--sans);color:var(--c);border:1px solid var(--c);border-radius:3mm;padding:.700mm 2mm;margin-left:1.500mm;white-space:nowrap}
.pessoa h4,.papel h4{font:600 9.500pt/1.2 var(--sans);color:var(--c);margin:4.500mm 0 1.800mm}.fatos{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:auto 1fr;gap:1.300mm 5mm}.fatos li{display:contents}.fatos b,.fatos span{break-inside:avoid}.fatos b{font-variant-numeric:tabular-nums}
.fam{display:grid;grid-template-columns:auto 1fr;gap:1.300mm 5mm;margin:0}.fam dt{color:var(--leve)}.fam dd{margin:0}.aberto{border-left:3px solid var(--fio);padding-left:4mm;color:var(--leve)}
.papel{break-inside:avoid;margin:5mm 0 0;padding:4mm 5mm;border:1px solid var(--fio)}.papel h4{margin-top:0}.papel img{display:block;max-width:100%;max-height:150mm;margin:0 auto 3mm;break-inside:avoid}.papel blockquote,.cita{margin:0 0 .6em;padding-left:4mm;border-left:3px solid var(--c);font-style:italic;white-space:pre-line}
.hist h3{font-size:15pt;margin:7mm 0 2.500mm}.hist h3 small{display:block;font-size:10pt}.saiba{background:#f4eee2;padding:4mm 5mm;margin:4mm 0;break-inside:avoid}.saiba h4{margin-bottom:1.500mm}
.nomes{columns:3;column-gap:7mm;font-size:9.500pt;list-style:none;padding:0;margin:0}.nomes li{break-inside:avoid;padding:.600mm 0 .600mm 3mm;text-indent:-3mm}.tempo b{color:var(--c)}
@media screen and (max-width:720px){.folha{padding:24px 20px;margin:12px auto}.capa{min-height:88vh}.capa{padding:40px 30px}.capa::before{inset:14px}.capa h1{font-size:25pt;padding:0}.capa .anos{font-size:12pt}.capa svg{width:70%}.quadro{display:block}.quadro div{margin:0 0 12px}.nomes{columns:1}}
@page{size:A4;margin:18mm 18mm 20mm;@bottom-center{content:counter(page);font:9pt Georgia,serif;color:#6b645a}}@page :first{margin:0;@bottom-center{content:""}}
@media print{html{background:none}.barra{display:none}.folha{width:auto;margin:0;padding:0;background:none;box-shadow:none;break-before:page}#g1{break-before:auto;margin-top:12mm}.capa{height:297mm;min-height:0;break-before:auto;padding:18mm}}
"""


def t(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def rico(x, docs):
    """[[papel|texto]], **negrito** e *itálico*, como na página."""
    x = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m[2] or docs.get(m[1], {}).get("titulo") or m[1], str(x))
    x = re.sub(r"\[([^\]]+)\]\(https?://[^)\s]+\)", r"\1", x)
    return re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", t(x)))


def dia(data):
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", str(data or ""))
    if not m or not 1 <= int(m[2]) <= 12:
        return str(data or "")
    return f"{int(m[1])}{'º' if int(m[1]) == 1 else ''} de {MESES[int(m[2]) - 1]} de {m[3]}"


def ger(pos):
    return pos.bit_length() - 1


def ramo(pos):
    while pos > 7:
        pos >>= 1
    return pos if pos > 3 else 0


def grau(pos):
    n = ger(pos)
    par = GRAU[n] if n < len(GRAU) else (f"antepassado de {n} gerações", f"antepassada de {n} gerações")
    return par[pos % 2]


class Livro:
    def __init__(self, dados, fotos, sem_vivos, hoje=None, fotos_max=None):
        pagina, self.avisos, _ = monta.monta(dados, fotos, sem_vivos, hoje=hoje, fotos_max=fotos_max)
        self.d = json.loads(re.search(r'<script type="application/json" id="dados">(.*?)</script>', pagina, re.S)[1])
        fora = set(self.d["familia"].get("fora") or [])
        self.p = {p["pos"]: p for p in self.d["pessoas"] if not any(p["pos"] >> k in fora for k in range(p["pos"].bit_length()))}
        self.docs = {x["slug"]: x for x in self.d["documentos"]}
        self.lugares = {x["slug"]: x["nome"] for x in self.d["lugares"]}
        self.mostrado = set()  # um papel que serve a três pessoas é impresso uma vez só

    def nome(self, q):
        return self.p[q]["nome"]

    def dono(self, q):
        visto = set()
        while q in self.p and self.p[q].get("mesmo_que") in self.p and q not in visto:
            visto.add(q)
            q = self.p[q]["mesmo_que"]
        return q

    def rel(self, q):
        """"bisavô, pai do avô": o grau e o lado."""
        return grau(q) + (f" de {self.nome(1)}" if 1 in self.p and self.p[1]["nome"] != VIVA else "")

    def chama(self, q):
        q = self.dono(q)
        return f'<a href="#n{q}">{t(self.nome(q))}</a> <small>({q})</small>'

    def anos(self, x):
        return str(x.get("anos") or "")

    # ---------- as partes ----------

    def capa(self, titulo, autor):
        anos = [a for p in self.p.values() if not p.get("vivo") for f in p.get("fatos") or [] if (a := monta.ano_de(f.get("ano")))] + [a for p in self.p.values() for k in ("nasc", "morte") if (a := monta.ano_de((p.get(k) or {}).get("ano")))]
        n = len({self.dono(q) for q in self.p})
        # o desenho da capa é a própria árvore: um ponto cheio para cada antepassado achado, vazado para o que falta
        fundo, pontos, fios = 5, [], []
        def lugar(q):
            g = ger(q)
            return 184 * (q - 2 ** g + .5) / 2 ** g + 4, 112 - 24 * g
        for q in range(1, 2 ** fundo):
            x, y = lugar(q)
            if q > 1:
                a, b = lugar(q >> 1)
                fios.append(f'<path d="M{a:.1f} {b:.1f}V{(y + b) / 2:.1f}H{x:.1f}V{y:.1f}" fill="none" stroke="#d8d0c3" stroke-width="1"/>')
            pontos.append(f'<circle class="t{ramo(q)}" cx="{x:.1f}" cy="{y:.1f}" r="{4.6 - .6 * ger(q):.1f}" fill="{"var(--c)" if q in self.p else "#fffdf8"}" stroke="var(--c)" stroke-width="1.200"/>')
        return f'''<section class="folha capa"><svg viewBox="0 0 192 120" aria-hidden="true">{"".join(fios + pontos)}</svg><h1>{t(titulo)}</h1>
<p class="anos">{f"{min(anos)} a {max(anos)}, " if anos else ""}{ger(max(self.p)) + 1} gerações, {n} {"pessoa" if n == 1 else "pessoas"}</p>{f'<p class="autor">{t(autor)}</p>' if autor else ""}<p class="feito">Feito em {t(self.d["familia"].get("feita"))}</p></section>'''

    def sumario(self, geracoes, historias):
        itens = [("Quadro da família", "quadro", "As cinco primeiras gerações em uma folha")]
        for g, l in geracoes:
            itens.append((self.titulo_geracao(g), f"g{g}", ", ".join(self.nome(q) for q in l[:4]) + (f" e mais {len(l) - 4}" if len(l) > 4 else "")))
        if historias:
            itens.append(("Histórias", "historias", ", ".join(h["titulo"] for h in historias[:4])))
        itens += [("Ano a ano", "tempo", "O que aconteceu na família, na ordem"), ("Índice de nomes", "nomes", "Todo mundo que aparece no livro")]
        lista = "".join(f'<li><a href="#{a}"><b>{t(n)}</b><small>{t(s)}</small></a></li>' for n, a, s in itens)
        usados = [k for k in NIVEIS if any(p.get("nivel") == k for p in self.p.values())]
        return f'''<section class="folha"><div class="abre"><h2>O que tem neste livro</h2></div><ol class="sumario">{lista}</ol>
<div class="abre" style="margin:9mm 0 5mm;padding-bottom:4mm"><h2 style="font-size:17pt">Como ler</h2><p>Cada antepassado tem um número. O pai de alguém é sempre o dobro do número dele, e a mãe é o dobro mais um: os pais do 4 são o 8 e o 9. As pessoas vêm nessa ordem.</p></div>
<dl class="niveis">{"".join(f"<dt>{NIVEIS[k][0]}</dt><dd>{NIVEIS[k][1]}</dd>" for k in usados)}</dl></section>'''

    def quadro(self):
        """Quatro colunas: pais, avós, bisavós e trisavós, cada casal ao lado do filho."""
        casas = []
        for q in range(2, 32):
            g = ger(q)
            alto = 16 // 2 ** g if g < 5 else 1
            linha = (q - 2 ** g) * alto + 1
            p = self.p.get(q)
            if not p and (q >> 1) not in self.p:
                continue
            dentro = f"<span>{t(p['nome'])}</span><small>{t(', '.join(x for x in (str(q), self.anos(p)) if x))}</small>" if p else f"<span>{'mãe' if q % 2 else 'pai'}, falta descobrir</span>" if not self.p[q >> 1].get("mesmo_que") else f"<span>{'mãe' if q % 2 else 'pai'}: igual ao do número {self.p[q >> 1]['mesmo_que']}</span>"
            casas.append(f'<div class="t{ramo(q)}{"" if p else " vago"}" style="grid-column:{g};grid-row:{linha}/span {alto}">{dentro}</div>')
        return f'<section class="folha" id="quadro"><div class="abre"><h2>Quadro da família</h2><p>Os antepassados de {t(self.nome(1)) if 1 in self.p else "quem começou a árvore"}: pais, avós, bisavós e trisavós.</p></div><div class="quadro">{"".join(casas)}</div></section>'

    def titulo_geracao(self, g):
        return "Quem começou esta árvore" if not g else CAPITULO[g] if g < len(CAPITULO) else f"{g} gerações atrás"

    def familia(self, q, p):
        l = []
        pais = [x for x in (2 * q, 2 * q + 1) if x in self.p]
        if pais:
            l.append(("Pais", " e ".join(self.chama(x) for x in pais)))
        par = q ^ 1 if q > 1 else None
        if par in self.p:
            l.append(("Teve com", f"{self.chama(par)}: {self.chama(q >> 1)}"))
        for y in monta.fichas_de(p, "pares"):
            c = y.get("casamento") or {}
            quando = f", casamento em {c['ano']}" if c.get("ano") and not y.get("vivo") else ""
            fs = [f for f in monta.fichas_de(p, "filhos") if f.get("par_id") and f["par_id"].endswith(f":p{monta.fichas_de(p, 'pares').index(y)}")]
            l.append(("Também foi par de" if par in self.p else "Par", t(y["nome"]) + self.entre(y, quando) + (": " + "; ".join(self.gente(f) for f in fs) if fs else "")))
        soltos = [f for f in monta.fichas_de(p, "filhos") if not f.get("par_id")]
        if soltos:
            l.append(("Outros filhos" if q > 1 else "Filhos", "; ".join(self.gente(f) for f in soltos)))
        irmaos = monta.fichas_de(p, "irmaos")
        if irmaos:
            l.append(("Irmãos" if len(irmaos) > 1 else "Irmã" if irmaos[0].get("sexo") == "F" else "Irmão", "; ".join(self.gente(i) for i in irmaos)))
        return "<h4>Família</h4><dl class=\"fam\">" + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in l) + "</dl>" if l else ""

    def entre(self, x, mais=""):
        s = (self.anos(x) + mais).strip(", ")
        return f" <small>({t(s)})</small>" if s else ""

    def gente(self, x):
        return t(x["nome"]) + self.entre(x)

    def papel(self, d):
        """O papel por inteiro: foto, texto copiado e o que ele diz."""
        if d["slug"] in self.mostrado or d.get("cita_vivo"):
            return ""
        foto = self.d["fotos"].get(d.get("foto"))
        if not (foto or d.get("transcricao")):
            return ""
        self.mostrado.add(d["slug"])
        quando = dia(d.get("data")) or (str(d["ano"]) if d.get("ano") else "")
        onde = self.lugares.get(d.get("lugar"), "")
        return f'<div class="papel"><h4>{t(d["titulo"])}</h4>' + (f'<img src="{foto}" alt="{t(d["titulo"])}">' if foto else "") + (f'<blockquote>{t(d["transcricao"])}</blockquote>' if d.get("transcricao") else "") + \
            (f'<p>{rico(d["explicacao"], self.docs)}</p>' if d.get("explicacao") else "") + (f"<small>{t(', '.join(x for x in (quando, onde) if x))}</small>" if quando or onde else "") + "</div>"

    def pessoa(self, q):
        p = self.p[q]
        cab = f'<header><span class="num{" largo" if q > 99 else ""}">{q}</span><h3>{t((str(p["titulo"]) + " ") if p.get("titulo") else "")}{t(p["nome"])}</h3><p>'
        if self.dono(q) != q:
            return f'<article class="pessoa t{ramo(q)}" id="n{q}">{cab}É a mesma pessoa do número {self.dono(q)}: os dois ramos se encontram aqui, porque houve casamento entre parentes.</p></header></article>'
        if p.get("vivo"):
            return f'<article class="pessoa t{ramo(q)}" id="n{q}">{cab}{t(self.rel(q)[:1].upper() + self.rel(q)[1:]) if q > 1 else "A árvore começa aqui"}. De quem está vivo, o livro traz só o nome.</p></header>{self.familia(q, p)}</article>'
        nivel = p.get("nivel") if p.get("nivel") in NIVEIS else "familia"
        selo = "" if q == 1 or nivel in ("provado", "certo") else f'<span class="selo">{NIVEIS[nivel][0]}</span>'
        linha = ". ".join(x for x in (self.rel(q)[:1].upper() + self.rel(q)[1:] if q > 1 else "A árvore começa aqui", self.anos(p)[:1].upper() + self.anos(p)[1:]) if x)
        r = [f'<article class="pessoa t{ramo(q)}" id="n{q}">{cab}{t(linha)}{selo}</p></header>']
        r += [f"<p>{rico(x, self.docs)}</p>" for x in monta.lista(p.get("historia")) if x]
        outros = [str(x) for x in monta.lista(p.get("outros_nomes")) if x]
        if outros:
            r.append(f"<p><small>Nos papéis também aparece como {t('; '.join(outros))}.</small></p>")
        fatos = sorted((f for f in p.get("fatos") or [] if f.get("texto")), key=lambda f: f.get("ano") or 9999)
        if fatos:
            r.append("<h4>A vida, ano a ano</h4><ol class=\"fatos\">" + "".join(f"<li><b>{t(f.get('ano') or '?')}</b><span>{rico(f['texto'], self.docs)}{self.dia_do_fato(f)}</span></li>" for f in fatos) + "</ol>")
        r.append(self.familia(q, p))
        passo = p.get("passo") or {}
        if q > 1 and passo.get("por_que"):
            r.append(f"<h4>Como sabemos</h4><p>{rico(passo['por_que'], self.docs)}{' Contra: ' + rico(passo['contra'], self.docs) if passo.get('contra') else ''}</p>")
        aberto = [x for x in [p.get("alerta"), *monta.lista(p.get("duvidas")), passo.get("falta")] if x]
        if aberto:
            r.append('<h4>O que falta descobrir</h4><div class="aberto">' + "".join(f"<p>{rico(x, self.docs)}</p>" for x in aberto) + "</div>")
        slugs = [d["slug"] for d in self.d["documentos"] if any(isinstance(y, dict) and y.get("pos") == q for y in monta.lista(d.get("papeis")))] + monta.lista(passo.get("docs")) + [s for f in fatos for s in monta.lista(f.get("docs"))]
        r += [self.papel(self.docs[s]) for s in dict.fromkeys(slugs) if s in self.docs]
        return "".join(r) + "</article>"

    def dia_do_fato(self, f):
        d = dia(f.get("data"))
        return f" <small>{t(d.rsplit(' de ', 1)[0] if d != str(f.get('data')) else d)}</small>" if d else ""

    def historia(self, h):
        r = [f'<article class="hist"><div class="abre"><h2>{t(h["titulo"])}</h2><p>{t(", ".join(str(x) for x in (h.get("lugar"), h.get("anos")) if x))}</p></div>']
        for b in h.get("blocos") or []:
            x = [rico(y, self.docs) for y in monta.lista(b.get("x")) if y]
            if b.get("t") == "cap":
                quando = " ".join(str(y) for y in (b.get("sub"), b.get("data")) if y)
                r.append(f"<h3>{f'<small>{t(quando)}</small>' if quando else ''}{t(b.get('tit'))}</h3>")
            elif b.get("t") == "p":
                r += [f"<p>{y}</p>" for y in x]
            elif b.get("t") == "cita":
                r.append(f'<div class="cita">{"<br>".join(x)}</div>' + (f"<p><small>{t(b['de'])}</small></p>" if b.get("de") else ""))
            elif b.get("t") == "saiba":
                r.append(f'<div class="saiba"><h4>{t(b.get("tit"))}</h4>{"".join(f"<p>{y}</p>" for y in x)}</div>')
            elif b.get("t") == "papel":
                r += [self.papel(self.docs[s]) for s in monta.lista(b.get("docs")) if s in self.docs]
            elif b.get("t") == "linha":
                r.append('<ol class="fatos">' + "".join(f"<li><b>{t(y.get('data'))}</b><span>{rico(y.get('x'), self.docs)} <small>{rico(y.get('como') or '', self.docs)}</small></span></li>" for y in monta.lista(b.get("l"))) + "</ol>")
            elif b.get("t") == "candidatos":
                r += [f"<p><b>{t(y.get('n'))}</b>{', ' + rico(y['f'], self.docs) if y.get('f') else ''}. {rico(y.get('x') or '', self.docs)} {rico(y.get('v') or '', self.docs)}</p>" for y in monta.lista(b.get("l"))]
            elif b.get("t") == "conta":
                r.append(f'<div class="saiba"><h4>{t(b.get("tit"))}</h4><ol class="fatos">' + "".join(f"<li><b>{t(y[1])}</b><span>{rico(y[0], self.docs)}</span></li>" for y in monta.lista(b.get("l")) if isinstance(y, list) and len(y) > 1) + f"</ol>{''.join(f'<p>{rico(y, self.docs)}</p>' for y in monta.lista(b.get('f')))}</div>")
        for k, rotulo in (("firme", "O que está provado"), ("lado", "O que é memória ou suposição"), ("falta", "O que falta achar"), ("fontes", "De onde veio")):
            if monta.lista(h.get(k)):
                r.append(f"<h3>{rotulo}</h3>" + "".join(f"<p>{rico(x, self.docs)}</p>" for x in monta.lista(h[k])))
        return "".join(r) + "</article>"

    def tempo(self):
        l = {}
        for q, p in self.p.items():
            if p.get("vivo") or self.dono(q) != q:
                continue
            for f in p.get("fatos") or []:
                if f.get("ano") and f.get("texto"):
                    l.setdefault(f["ano"], []).append((q, f["texto"]))
        linhas = "".join(f"<li><b>{a}</b><span>{'<br>'.join(f'{self.chama(q)}: {rico(x, self.docs)}' for q, x in v)}</span></li>" for a, v in sorted(l.items()))
        return f'<section class="folha tempo" id="tempo"><div class="abre"><h2>Ano a ano</h2><p>A família inteira na mesma linha do tempo.</p></div><ol class="fatos">{linhas}</ol></section>' if l else ""

    def nomes(self):
        onde = {}

        def poe(x, q):
            if x.get("nome") and x["nome"] != VIVA:
                onde.setdefault(x["nome"], set()).add(self.dono(q))
            for k in ("pares", "filhos", "irmaos"):
                for y in monta.fichas_de(x, k):
                    poe(y, q)
        for q, p in self.p.items():
            poe(p, q)
        linhas = "".join(f'<li>{t(n)}, {", ".join(f"""<a href="#n{q}">{q}</a>""" for q in sorted(v))}</li>' for n, v in sorted(onde.items(), key=lambda x: nomes.limpo(x[0])))
        return f'<section class="folha" id="nomes"><div class="abre"><h2>Índice de nomes</h2><p>O número é o do antepassado em que a pessoa aparece.</p></div><ul class="nomes">{linhas}</ul></section>'

    def monta(self, titulo=None, autor=None):
        titulo = titulo or self.d["familia"].get("titulo") or "Nossa família"
        por = {}
        for q in sorted(self.p):
            por.setdefault(ger(q), []).append(q)
        geracoes, historias = sorted(por.items()), self.d.get("historias") or []
        corpo = [self.capa(titulo, autor), self.sumario(geracoes, historias), self.quadro()]
        for g, l in geracoes:
            conta = f"Foram achados {len(l)} de {2 ** g}." if g > 1 and len(l) > 1 else ""
            corpo.append(f'<section class="folha" id="g{g}"><div class="abre"><h2>{t(self.titulo_geracao(g))}</h2>{f"<p>{conta}</p>" if conta else ""}</div>{"".join(self.pessoa(q) for q in l)}</section>')
        if historias:
            corpo += [f'<section class="folha"{" id=" + chr(34) + "historias" + chr(34) if not i else ""}>{self.historia(h)}</section>' for i, h in enumerate(historias)]
        corpo += [self.tempo(), self.nomes()]
        return f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{t(titulo)}</title><style>{CSS}</style></head>
<body><div class="barra"><button type="button" onclick="print()">Imprimir ou salvar em PDF</button></div>
{chr(10).join(corpo)}
</body></html>
'''


def peso(texto, fotos, fotos_max):
    """O tamanho do arquivo e, se ele ficou pesado, o que dá para fazer."""
    n = len(texto.encode())
    l = [f"Tamanho: {n / 1048576:.1f} MB.".replace(".", ",", 1)]
    if fotos and (fotos_max or n > PESADO) and not monta.redimensionador():
        l.append("As fotos entraram no tamanho original: não achei programa para encolher. Instale o ImageMagick ou o ffmpeg e rode de novo.")
    elif fotos and n > PESADO:
        l.append(f"Ficou pesado para mandar. Tente com fotos menores: --fotos-max {max(300, fotos_max * 3 // 4) if fotos_max else 1100}")
    return l


def lado(x):
    if not x.isdigit() or not 300 <= int(x) <= 10000:
        raise argparse.ArgumentTypeError("use um número de 300 a 10000, como 1100")
    return int(x)


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados")
    ap.add_argument("--fotos", type=Path, default=None, help="o normal é a pasta fotos, ao lado dos dados")
    ap.add_argument("--saida", type=Path, help="o normal é minha-familia/livro.html, ou livro-sem-vivos.html com --sem-vivos")
    ap.add_argument("--titulo", help="o nome na capa (o normal é o da página da árvore)")
    ap.add_argument("--autor", help="uma linha embaixo do título, como \"Pesquisa de Rita Curió\"")
    ap.add_argument("--sem-vivos", action="store_true", help='quem está vivo vira "Pessoa viva"')
    ap.add_argument("--fotos-max", type=lado, metavar="PONTOS", help="o lado maior de cada foto, como 1100. As suas fotos não mudam, só a cópia que vai no livro")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei a árvore em {o.dados}. Comece por ferramentas/arvore/README.md")
    livro = Livro(o.dados, o.fotos or o.dados.parent / "fotos", o.sem_vivos, hoje, o.fotos_max)
    if not livro.p:
        sys.exit("A árvore ainda não tem ninguém.")
    texto = livro.monta(o.titulo, o.autor)
    o.saida = o.saida or CASA / ("livro-sem-vivos.html" if o.sem_vivos else "livro.html")  # uma não apaga a outra
    o.saida.parent.mkdir(parents=True, exist_ok=True)
    o.saida.write_text(texto, "utf-8")
    print(f"Livro com {len(livro.p)} antepassados em {o.saida}")
    print(*peso(texto, livro.d["fotos"], o.fotos_max), sep="\n")
    print('Abra no navegador e toque em "Imprimir ou salvar em PDF".')
    if not o.sem_vivos and any(p.get("vivo") for p in livro.p.values()):
        print("Ele tem o nome de quem está vivo. Para mandar para fora da família, use --sem-vivos.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
