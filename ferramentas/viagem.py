#!/usr/bin/env python3
"""Vai à cidade dos avós? A lista do que procurar lá, para levar no bolso.

  python3 ferramentas/viagem.py                     as cidades da família, e quantos papéis faltam em cada uma
  python3 ferramentas/viagem.py "Juiz de Fora"      o que pedir no cartório, na igreja e o que ver no cemitério
  python3 ferramentas/viagem.py "Juiz de Fora" > minha-familia/juiz-de-fora.txt

Junta por lugar o que ferramentas/faltam.py diz de cada pessoa. Lê minha-familia/arvore/dados/, arquivos.csv e buscas.csv. Não
muda nenhum arquivo e não acessa a internet. Gente viva fica de fora.
"""
import argparse
import datetime
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import arquivos  # noqa: E402
import buscas  # noqa: E402
import faltam  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"


def palpites(nome):
    """"talvez em Campinas ou São Paulo" são duas cidades, e nenhuma certa."""
    return ([x for x in nome[len("talvez em "):].split(" ou ") if x], True) if nome.startswith("talvez em ") else ([nome] if nome else [], False)


def cidades(a, papeis):
    """{cidade: {nome, regiao, papeis: [(papel, é palpite?)], tumulos: [(nome, ano)]}}"""
    regiao = {nomes.limpo(l["nome"]): l["regiao"] for l in map(a.lugar, a.lugares) if l}
    r = {}

    def de(nome):
        return r.setdefault(nomes.limpo(nome), {"nome": nome, "regiao": regiao.get(nomes.limpo(nome), ""), "papeis": [], "tumulos": []})
    for i in papeis:
        achadas, talvez = palpites(i["lugar"])
        for nome in achadas:
            de(nome)["papeis"].append((i, talvez))
    for pos in a.mortos():
        morte = a.p[pos].get("morte")
        lugar = a.lugar(morte.get("lugar")) if isinstance(morte, dict) else None
        if lugar:
            de(lugar["nome"])["tumulos"].append((a.nome(pos), faltam.ano(morte, a.p[pos].get("anos"), morte=True)[0]))
    return r


def linha(i, talvez):
    quando = faltam.quando(i)
    ja = {"zero": " Já procurado sem achar: confira o que foi lido, no diário.", "indice": " Já visto em índice: peça a imagem.", "metade": " A busca ficou pela metade."}.get(i["situacao"], "")
    return f"  [ ] {i['titulo']} ({quando}).{' O lugar é palpite.' if talvez else ''}{ja}"


def roteiro(c):
    """A folha de uma cidade: cartório, igreja e cemitério, cada um na sua parte, em ordem de ano."""
    papeis = sorted(c["papeis"], key=lambda x: (x[1], x[0]["de"] or 9999, x[0]["titulo"]))
    brasil = faltam.no_brasil(c)
    r = [f"{c['nome']}{', ' + c['regiao'] if c['regiao'] and c['regiao'] != c['nome'] else ''}: o que procurar lá", ""]
    # o cartório do Brasil começa em 1889. Antes disso, só a igreja. Fora do Brasil a data é outra, e vai tudo junto
    grupos = [("NO ARQUIVO, NO CARTÓRIO OU NA IGREJA", papeis)] if brasil is None else [
        ("NO CARTÓRIO DE REGISTRO CIVIL", [x for x in papeis if not x[0]["ate"] or x[0]["ate"] >= faltam.CIVIL]),
        ("NA IGREJA, OU NO ARQUIVO DA DIOCESE", [x for x in papeis if not x[0]["de"] or x[0]["de"] < faltam.CIVIL])]
    for titulo, lista in grupos:
        if lista:
            r += [titulo, *(linha(*x) for x in lista), ""]
    if brasil is not None and papeis:
        r += ["O papel é de 1889 em diante? A igreja continuou batizando, casando e enterrando: pergunte lá também.", ""]
    if c["tumulos"]:
        r += ["NO CEMITÉRIO, quem morreu lá", *(f"  [ ] {nome}{f', {ano}' if ano else ''}" for nome, ano in sorted(c["tumulos"], key=lambda x: (x[1] or 9999, x[0]))), "  Fotografe a lápide inteira e as vizinhas: parente costuma ficar perto. A administração tem livro de sepultamento.", ""]
    r += ["ANTES DE IR", "  Ligue: pergunte o horário, se é preciso marcar, o preço e até que ano os livros estão ali.",
          "  Veja se o livro já está na internet: python3 ferramentas/links.py --pessoa \"NOME\"",
          "  Vai pedir certidão? metodos/07-certidoes.md diz como, e quando vale o inteiro teor."]
    return r + (["  O município era outro naquele ano? python3 ferramentas/lugar.py diz a que cidade o lugar pertencia."] if brasil is not None else [])


def resumo(titulo, r):
    linhas = [f"{titulo}: as cidades da família", ""]
    ordem = sorted(r.values(), key=lambda c: (-sum(not t for _, t in c["papeis"]), -len(c["papeis"]), c["nome"]))
    for c in ordem:
        certos = sum(not t for _, t in c["papeis"])
        talvez = len(c["papeis"]) - certos
        partes = [f"{certos} {'papel' if certos == 1 else 'papéis'} para procurar"] if certos else []
        partes += [f"{talvez} talvez"] if talvez else []
        partes += [f"{len(c['tumulos'])} {'pessoa morreu' if len(c['tumulos']) == 1 else 'pessoas morreram'} lá"] if c["tumulos"] else []
        linhas.append(f"  {c['nome']}{' (' + c['regiao'] + ')' if c['regiao'] and c['regiao'] != c['nome'] else ''}: {', '.join(partes)}")
    return linhas + ["", f"A folha de uma cidade: python3 ferramentas/viagem.py \"{ordem[0]['nome']}\""]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cidade", nargs="?", help="a cidade, como está na árvore")
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    o = ap.parse_args(argv)
    hoje = hoje or datetime.date.today().year
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    indice, diario = (arquivos.ler(CASA), buscas.ler(buscas.DIARIO)) if da_casa else ((), ())
    a = faltam.Arvore(o.dados, hoje)
    r = cidades(a, faltam.da_arvore(o.dados, indice, diario, hoje)["papeis"])
    if not r:
        sys.exit("Nenhuma pessoa da árvore tem lugar anotado ainda.")
    if not o.cidade:
        print("\n".join(resumo(a.titulo, r)))
        return
    alvo = nomes.limpo(o.cidade)
    achadas = [r[alvo]] if alvo in r else [c for k, c in r.items() if alvo and alvo in k]
    if len(achadas) != 1:
        sys.exit(f"\"{o.cidade}\" {'pode ser mais de uma' if achadas else 'não está na árvore'}. As que estão: {', '.join(sorted(c['nome'] for c in achadas or r.values()))}.")
    print("\n".join(roteiro(achadas[0])))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
