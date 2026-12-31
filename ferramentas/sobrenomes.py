#!/usr/bin/env python3
"""Os sobrenomes da árvore, e quem é o mais antigo de cada um.

  python3 ferramentas/sobrenomes.py                    todos, do que mais aparece ao que menos aparece
  python3 ferramentas/sobrenomes.py --quantos 10

O mais antigo com o sobrenome é onde a busca dele continua: o ano e o lugar dizem em que livro procurar os pais. Grafias
que soam igual contam juntas (Jathobá e Jatobá), e as formas vistas aparecem ao lado, para você usar todas na busca.
Lê minha-familia/arvore/dados/. Não muda nenhum arquivo e não acessa a internet. Gente viva fica de fora.
"""
import argparse
import datetime
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import buscas  # noqa: E402
import faltam  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"


def quando_e_onde(a, pos):
    """(ano, texto) da notícia mais antiga da pessoa: o nascimento ou, sem ele, a morte."""
    p = a.p[pos]
    for campo, verbo in (("nasc", "nasceu"), ("morte", "morreu")):
        ano, aprox = faltam.ano(p.get(campo), p.get("anos"), campo == "morte")
        if ano:
            slug = p[campo].get("lugar") if isinstance(p.get(campo), dict) else None
            lugar = a.lugar(slug) if isinstance(slug, str) else None
            return ano, f"{verbo} {'por volta de' if aprox else 'em'} {ano}" + (f", {lugar['nome']}" if lugar else "")
    return None, "sem data"


def sobrenomes(a):
    """[{nome, formas, pessoas: [posições], antigo}], do sobrenome que mais aparece ao que menos aparece."""
    grupos = {}
    for pos in a.mortos():
        s = monta.sobrenome(a.p[pos].get("nome"))
        if s:
            grupos.setdefault(buscas.som(nomes.limpo(s), familia=False), []).append((pos, s))
    r = []
    for gente in grupos.values():
        formas = [f for f, _ in Counter(s for _, s in gente).most_common()]
        # sem ano nenhum, a mais antiga é a que está mais acima na árvore
        antigo = min((pos for pos, _ in gente), key=lambda q: (quando_e_onde(a, q)[0] or 9999, -q.bit_length(), q))
        r.append({"nome": formas[0], "formas": formas[1:], "pessoas": [pos for pos, _ in gente], "antigo": antigo})
    return sorted(r, key=lambda x: (-len(x["pessoas"]), x["nome"]))


def lado(posicoes):
    lados = {bin(q)[3] for q in posicoes if q > 1}
    return "dos dois lados" if len(lados) > 1 else "do lado do pai" if lados == {"0"} else "do lado da mãe" if lados else ""


def mostra(a, quantos):
    lista = sobrenomes(a)
    if not lista:
        return [f"{a.titulo}: ainda não há antepassado falecido com sobrenome na árvore."]
    r = [f"{a.titulo}: {len(lista)} {'sobrenome' if len(lista) == 1 else 'sobrenomes'}", ""]
    for x in lista[:quantos]:
        n = len(x["pessoas"])
        r.append(f"  {x['nome']}: {n} {'pessoa' if n == 1 else 'pessoas'}" + (f", {l}" if (l := lado(x["pessoas"])) else "") + (f". Também {', '.join(x['formas'])}" if x["formas"] else ""))
        comum = " Sobrenome muito comum: junte o lugar ou o cônjuge na busca." if nomes.limpo(x["nome"]) in nomes.COMUNS else ""
        r.append(f"      {'mais antigo' if n > 1 else 'só'}: {a.nome(x['antigo'])}, {quando_e_onde(a, x['antigo'])[1]}.{comum}")
    if len(lista) > quantos:
        r.append(f"  e mais {len(lista) - quantos}. Para ver: --quantos {len(lista)}")
    return [*r, "", "Vale o último nome de cada um. Mulher anotada com o nome de casada entra no sobrenome do marido.",
            "Mais grafias de um sobrenome: python3 ferramentas/grafias.py SOBRENOME"]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--quantos", type=int, default=40, help="quantos sobrenomes mostrar (40)")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    print("\n".join(mostra(faltam.Arvore(o.dados, hoje or datetime.date.today().year), max(o.quantos, 1))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
