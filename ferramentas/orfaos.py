#!/usr/bin/env python3
"""Quem perdeu o pai ou a mãe antes dos 21 anos, e por isso pode ter deixado inventário e tutela.

  python3 ferramentas/orfaos.py
  python3 ferramentas/orfaos.py --dados exemplo/arvore/dados

Herdeiro menor costumava levar a família ao juiz, e o papel diz os filhos com a idade, a viúva e o tutor, que muitas vezes
é tio ou avô. O script compara a morte de cada pai e mãe com o nascimento dos filhos da árvore e diz de quem procurar o
inventário, em que ano e em que lugar. Como ler o processo: metodos/08-inventarios-e-escrituras.md.

Por que 21: era a idade em que acabava a menoridade no decreto de 31/10/1831
(https://www2.camara.leg.br/legin/fed/decret_sn/1824-1899/decreto-37648-31-outubro-1831-564741-publicacaooriginal-88677-pl.html)
e no Código Civil de 1916, artigo 9º (https://www.planalto.gov.br/ccivil_03/leis/l3071.htm).

É pista, e não prova de que o processo existe: família sem bens às vezes não abria inventário. Só enxerga os filhos que
estão na árvore. Lê minha-familia/arvore/dados/, não muda nenhum arquivo e não acessa a internet. Gente viva fica de fora.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import auditar  # noqa: E402
import faltam  # noqa: E402
import monta  # noqa: E402

CASA = AQUI.parent / "minha-familia"
MAIOR = 21
DA_HERANCA = re.compile(r"invent[áa]ri|tutel|testament|partilha|[óo]rf[ãa]", re.I)


def ja_tem(a, pos):
    """O papel de herança em que a pessoa já está citada, se a árvore tiver algum."""
    for d in a.docs:
        if DA_HERANCA.search(str(d.get("tipo") or "")) and any(isinstance(x, dict) and isinstance(x.get("pos"), int) and a.dono(x["pos"]) == pos for x in monta.lista(d.get("papeis"))):
            return str(d.get("titulo") or d.get("slug") or "sem título")
    return ""


def limites(p, qual):
    """(de, até, é aproximado?). "Antes de" vem sem o primeiro, e "depois de", sem o último. "Por volta de" fica no ano escrito."""
    ano, aprox, _, de, ate = auditar._limites_data(p.get(qual), p.get("anos"), qual)
    return (ano, ano, aprox) if ano and (de, ate) == (ano - 5, ano + 5) else (de, ate, aprox)


def orfaos(a):
    """[{pos, de, morte, aprox, lugar, filhos: [(posição, idade, como dizer a idade)], papel}] de quem morreu com filho menor, do mais antigo ao mais novo.

    Em data com limite, vale o último ano possível da morte e a maior idade possível do filho."""
    r, mortos = {}, set(a.mortos())
    for filho in mortos:
        nasceu, n_ate, n_aprox = limites(a.p[filho], "nasc")
        morreu, _ = faltam.ano(a.p[filho].get("morte"), a.p[filho].get("anos"), morte=True)
        if not nasceu:  # sem data, ou "antes de": não dá para dizer que era menor
            continue
        for q in {a.dono(2 * filho), a.dono(2 * filho + 1)} & mortos:
            m_de, ficou, m_aprox = limites(a.p[q], "morte")  # "depois de" vem sem o último ano, e sai da conta
            # -1: o pai pode ter morrido antes de o filho nascer. Quem morreu antes do pai não foi herdeiro
            if not ficou or not -1 <= ficou - nasceu < MAIOR or morreu and morreu < ficou:
                continue
            slug = a.p[q]["morte"].get("lugar") if isinstance(a.p[q].get("morte"), dict) else None
            x = r.setdefault(q, {"pos": q, "de": m_de, "morte": ficou, "aprox": m_aprox, "lugar": a.lugar(slug) if isinstance(slug, str) else None, "filhos": [], "papel": ja_tem(a, q)})
            mais = max(ficou - nasceu, 0)
            menos = max(m_de - n_ate, 0) if m_de and n_ate else 0
            x["filhos"].append((filho, mais, a_idade(menos, mais, n_aprox or m_aprox)))
            if not m_de:  # "antes de": ele ainda vivia quando o filho mais novo nasceu
                x["desde"] = max(x.get("desde", 0), nasceu)
    for x in r.values():
        x["filhos"].sort(key=lambda f: (f[1], f[0]))
    return sorted(r.values(), key=lambda x: (x["morte"], x["pos"]))


def a_idade(menos, mais, talvez):
    anos = "menos de 1 ano" if not mais else f"{mais} ano" if mais == 1 else f"{mais} anos"
    if menos != mais:
        return f"entre {menos} e {anos}" if menos else f"no máximo {anos}"
    return ("mais ou menos " if talvez else "") + anos


def mostra(a):
    lista = orfaos(a)
    if not lista:
        return [f"{a.titulo}: com as datas que há, ninguém perdeu o pai ou a mãe antes dos {MAIOR} anos na linha direta. Os irmãos não entram na conta: veja a data deles também. Falta data? Veja python3 ferramentas/faltam.py"]
    r = [f"{a.titulo}: morreram com filho menor: {len(lista)}", ""]
    for x in lista:
        morte = f"até {x['morte']}" if not x["de"] else f"entre {x['de']} e {x['morte']}" if x["de"] != x["morte"] else f"{'por volta de' if x['aprox'] else 'em'} {x['morte']}"
        r.append(f"  {a.nome(x['pos'])}, morte {morte}" + (f", {x['lugar']['nome']}" if x["lugar"] else ", lugar não anotado"))
        for filho, _, idade in x["filhos"]:
            r.append(f"      {a.nome(filho)} tinha {idade}")
        r.append(f"      já na árvore: {x['papel']}" if x["papel"] else f"      procure inventário ou tutela de {x['de'] or x['desde']} em diante, na comarca do lugar da morte")
    r += ["", "É pista: família sem bens às vezes não abria inventário. A conta é por ano, e pode errar em um.",
          "Que folhas ler primeiro: metodos/08-inventarios-e-escrituras.md"]
    if any(x["morte"] < 1831 for x in lista):
        r.append("Antes de 31/10/1831 a lei era outra, e não conferimos com que idade acabava a menoridade.")
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    print("\n".join(mostra(faltam.Arvore(o.dados, hoje or datetime.date.today().year))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
