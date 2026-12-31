#!/usr/bin/env python3
"""Acha nos guias o caminho para o seu problema, com as suas palavras.

São mais de 150 caminhos e dezenas de guias. O mesmo truque pode estar escrito com outras palavras: quem procura "morte"
precisa achar "óbito". O script lê metodos/ e fontes/ e mostra o que mais combina, com o arquivo e a linha.

  python3 ferramentas/caminhos.py "óbito sem data"
  python3 ferramentas/caminhos.py "viúvo casou de novo e não diz os pais"
  python3 ferramentas/caminhos.py "registro de terras" --em minas-gerais   só os arquivos com este nome

Serve também antes de mandar uma ideia nova: se ela já está aqui, aparece. Não acessa a internet e não muda nada.
"""
import argparse
import functools
import math
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from nomes import limpo  # noqa: E402

RAIZ = AQUI.parent
PASTAS = ("metodos", "fontes")
# Palavras que não dizem o assunto
VAZIAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para pra com sem e ou que se eu ele ela eles elas meu minha
seu sua dele dela isso este esta esse essa aquele aquela como qual quais quando onde quem foi era ser sao esta estao tem ter ha nao mais mas ja so ao aos
muito muita tambem ainda ate depois antes entre sobre quero preciso procurar procuro procurando buscar busca achar acho achei sei saber dizer diz fala fazer
posso pode vou the""".split())
# Jeitos diferentes de dizer a mesma coisa, pelo começo da palavra
SINONIMOS = [re.compile(rf"(?:{x})") for x in (
    r"obit|morte$|mortes$|morto|morta|morr|falec|defunt|sepult|enterr|cemiter", r"nasc|batis|batiz|baptis", r"casam|casou|casar|casad|casal|matrimon|noiv|nupci|conjug|espos|marid|mulher",
    r"pais$|pai$|mae$|maes$|filiac|genitor", r"avo$|avos$|neto|neta", r"viuv", r"padrinh|madrinh|compadr|testemunh", r"padrast|madrast|enteado|enteada|meio-?irm|meioirm",
    r"irma|irmao", r"tio|tia", r"imigr|navio|vapor$|vapores|desembarq|embarq|hospedar|passageir", r"escrav|libert|alforri|cativ", r"indigen|indio|india$|aldeament",
    r"jorna|hemerotec|gazeta|noticia", r"invent[ao]ri|heranc|herdeir|partilh|espolio", r"terra|sitio|fazend|sesmari|imovel|imoveis", r"foto|imagem|imagens|digitaliz",
    r"fechad|cadead|trancad|restric|restrit|bloque", r"cartori|registro civil|certid", r"igrej|paroqui|freguesi|vigari|diocese|curia", r"sobrenom|apelido|grafia",
    r"homonim|mesmo nome", r"acident|desastr|afogad|soterrad|violen|assassin|crime|crimin|inquerit", r"indice|indexa", r"margem|averbac", r"adotiv|adoc|adotad",
    r"militar|soldad|reservist|alistament|quartel", r"cidade|municipi|vila$|povoad|distrit", r"idade|anos de|velho", r"zero|nada$|nenhum|vazi")]
FRASE = re.compile(r"(?<=[.?!:]) +")
TITULO, ITEM, MARCA = re.compile(r"^#{1,6} +(.+)"), re.compile(r"^(\d+)\. +(.+)"), re.compile(r"\[([^\]]*)\]\([^)]*\)|[*`_]{1,2}")


@functools.lru_cache(maxsize=None)
def raiz(palavra):
    """"viúvos" e "viúva" são a mesma palavra para a busca."""
    p = palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra
    return p[:-1] if len(p) > 4 and p[-1] in "aeo" else p


def palavras(texto):
    return [x for x in re.findall(r"[a-z0-9]+", limpo(texto)) if x not in VAZIAS and (len(x) > 1 or x.isdigit())]


@functools.lru_cache(maxsize=None)
def ideia(palavra):
    """O número do grupo de sinônimos da palavra, ou None."""
    return next((n for n, rx in enumerate(SINONIMOS) if rx.match(palavra)), None)


class Trecho:
    """Um caminho numerado, uma seção de guia ou uma linha de tabela."""

    def __init__(self, arquivo, linha, titulo, texto="", secao=""):
        self.arquivo, self.linha, self.titulo, self.partes, self.secao = arquivo, linha, titulo, [texto], secao

    def fecha(self):
        self.texto = " ".join(x for x in self.partes if x)
        self.corrido = " ".join(re.findall(r"[a-z0-9]+", limpo(self.titulo + " " + self.texto)))
        self.no_titulo = {raiz(x) for x in palavras(self.titulo)}
        self.ideias_titulo = {ideia(x) for x in palavras(self.titulo)} - {None}
        frases = [palavras(x) for x in FRASE.split(self.texto)]
        self.janelas = []  # três frases por vez: numa seção comprida, as palavras precisam estar perto umas das outras
        for k in range(max(len(frases) - 2, 1)):
            perto = [x for frase in frases[k:k + 3] for x in frase]
            self.janelas.append(({raiz(x) for x in perto} | self.no_titulo, {ideia(x) for x in perto} - {None} | self.ideias_titulo))
        self.raizes, self.ideias = (set().union(*(j[n] for j in self.janelas)) for n in (0, 1))
        return self


def limpa(texto):
    return re.sub(r"\s+", " ", MARCA.sub(lambda m: m[1] or "", texto)).strip()


def trechos(texto, arquivo):
    """Corta um guia em pedaços que se leem sozinhos. Exemplo de comando e cabeçalho de tabela ficam de fora."""
    r, atual, bloco, linhas = [], None, False, texto.split("\n")
    numerados = "caminhos" in Path(arquivo).name
    secao = Path(arquivo).stem
    for n, linha in enumerate(linhas, 1):
        if linha.startswith("```"):
            bloco = not bloco
        if bloco or re.match(r"^\s*(```|\|[\s:|-]+\|?$)", linha):
            continue
        titulo, item = TITULO.match(linha), numerados and ITEM.match(linha)
        if titulo:
            secao = limpa(titulo[1])
            atual = Trecho(arquivo, n, secao)
            r.append(atual)
        elif item:
            r.append(Trecho(arquivo, n, f"Caminho {item[1]}", limpa(item[2])))
            atual = None
        elif linha.startswith("|"):
            if n < len(linhas) and re.match(r"^\|[\s:|-]+\|?$", linhas[n]):  # os nomes das colunas
                continue
            celulas = [limpa(x) for x in linha.strip().strip("|").split("|")]
            if len(celulas) > 1 and any(celulas[1:]):
                r.append(Trecho(arquivo, n, celulas[0] or secao, ". ".join(x for x in celulas[1:] if x), secao))
        elif atual:
            atual.partes.append(limpa(linha))
    return [x for x in (t.fecha() for t in r) if x.texto]


def le_guias(base=RAIZ, em=""):
    r = []
    for f in sorted(f for p in PASTAS for f in (Path(base) / p).glob("*.md")):
        if limpo(em) in limpo(f.stem) or limpo(em).replace(" ", "") in limpo(f.stem).replace(" ", "").replace("-", ""):
            r += trechos(f.read_text("utf-8"), f.relative_to(base).as_posix())
    return r


def procura(pergunta, guias):
    """[(nota, trecho)], do que mais combina para o que menos combina, e as palavras que não estão em guia nenhum."""
    termos = {raiz(x): ideia(x) for x in palavras(pergunta)}
    if not termos:
        return [], []
    n = max(len(guias), 1)

    def raro(quantos):
        return math.log(1 + n / (1 + quantos))
    peso = {t: raro(sum(t in g.raizes for g in guias)) for t in termos}
    peso_ideia = {i: raro(sum(i in g.ideias for g in guias)) for i in termos.values() if i is not None}
    faltam = [t for t, i in termos.items() if i is None and not any(t in g.raizes for g in guias)]
    total = sum(peso[t] if i is None else peso_ideia[i] for t, i in termos.items())
    ditas = re.findall(r"[a-z0-9]+", limpo(pergunta))
    pares = [f"{a} {b}" for a, b in zip(ditas, ditas[1:]) if a not in VAZIAS or b not in VAZIAS]  # "sem data" vale mais que "data"
    achados = []
    for g in guias:
        melhor = 0
        for k, (raizes, ideias) in enumerate(g.janelas) if termos.keys() & g.raizes or set(termos.values()) & g.ideias else ():
            soma, bateu = 0, 0
            for t, i in termos.items():
                vale = peso[t] if i is None else peso_ideia[i]
                parte = 1 if t in raizes else 0.8 if i is not None and i in ideias else 0
                bateu += vale * parte
                soma += vale * parte * (1.4 if t in g.no_titulo or i in g.ideias_titulo else 1)
            if bateu >= total / 2:  # metade da pergunta, pesando mais a palavra rara
                melhor = max(melhor, soma * bateu / total * (1 if k else 1.2))  # o começo é onde o guia diz para que serve
        if melhor and pares:
            melhor *= 1 + 0.4 * sum(x in g.corrido for x in pares) / len(pares)
        if melhor:  # primeiro o jeito de procurar, que serve para todo mundo, e depois a fonte de um lugar
            achados.append((melhor * (1.3 if g.titulo.startswith("Caminho ") else 1 if g.arquivo.startswith("metodos") else 0.7), g))
    achados.sort(key=lambda x: (-x[0], x[1].arquivo, x[1].linha))
    vistas, um_por_tabela = set(), []
    for nota, g in achados:  # dez linhas iguais da mesma tabela tomariam o lugar das outras respostas
        if not g.secao or (g.arquivo, g.secao) not in vistas:
            um_por_tabela.append((nota, g))
        if g.secao:
            vistas.add((g.arquivo, g.secao))
    achados = um_por_tabela
    return achados, faltam


def recorte(g, pergunta, largura=260):
    """O pedaço do texto em que a pergunta mais aparece."""
    termos = {raiz(x) for x in palavras(pergunta)}
    ideias = {ideia(x) for x in palavras(pergunta)} - {None}
    if len(g.texto) <= largura:
        return g.texto
    frases = FRASE.split(g.texto)

    def nota(frase):
        p = palavras(frase)
        return len({raiz(x) for x in p} & termos) * 2 + len({ideia(x) for x in p} & ideias)
    melhor = max(range(len(frases)), key=lambda k: (nota(frases[k]), -k))
    texto = " ".join(frases[0 if g.titulo.startswith("Caminho") and melhor < 2 else melhor:])
    return texto if len(texto) <= largura else texto[:largura].rsplit(" ", 1)[0] + "..."


def main(argv=None, base=RAIZ):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pergunta", nargs="+", help="o que você procura, com as suas palavras")
    ap.add_argument("--em", default="", help="só nos guias com este nome: bahia, imigrantes, caminhos")
    ap.add_argument("--quantos", type=int, default=6, help="quantos mostrar (6)")
    o = ap.parse_args(argv)
    pergunta, guias = " ".join(o.pergunta), le_guias(base, o.em)
    if not guias:
        sys.exit(f"Nenhum guia com \"{o.em}\" no nome. Veja as pastas metodos/ e fontes/.")
    if not palavras(pergunta):
        sys.exit("Diga o assunto: \"óbito sem data\", \"padrinho\", \"livro fechado\".")
    achados, faltam = procura(pergunta, guias)
    if not achados:
        print(f"Nada parecido com \"{pergunta}\". Tente com menos palavras. Continuou assim? Pode ser novo: veja CONTRIBUTING.md.")
        return
    for k, (_, g) in enumerate(achados[:max(o.quantos, 1)], 1):
        print(f"{k}. {g.titulo}{f' ({g.secao})' if g.secao and g.secao != g.titulo else ''}\n   {recorte(g, pergunta)}\n   {g.arquivo}:{g.linha}\n")
    if faltam:
        print(f"Não está em guia nenhum: {', '.join(x for x in dict.fromkeys(palavras(pergunta)) if raiz(x) in faltam)}.")
    if len(achados) > o.quantos:
        print(f"Há mais {len(achados) - o.quantos}, cada vez menos parecidos. Veja com --quantos.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
