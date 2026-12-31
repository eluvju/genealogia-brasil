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


def orfaos(a):
    """[{pos, morte, aprox, lugar, filhos: [(posição, idade)], papel}] de quem morreu com filho menor, do mais antigo ao mais novo."""
    r, mortos = {}, set(a.mortos())
    for filho in mortos:
        nasceu, n_aprox = faltam.ano(a.p[filho].get("nasc"), a.p[filho].get("anos"))
        morreu, _ = faltam.ano(a.p[filho].get("morte"), a.p[filho].get("anos"), morte=True)
        if not nasceu:
            continue
        for q in {a.dono(2 * filho), a.dono(2 * filho + 1)} & mortos:
            ficou, m_aprox = faltam.ano(a.p[q].get("morte"), a.p[q].get("anos"), morte=True)
            # -1: o pai pode ter morrido antes de o filho nascer. Quem morreu antes do pai não foi herdeiro
            if not ficou or not -1 <= ficou - nasceu < MAIOR or morreu and morreu < ficou:
                continue
            slug = a.p[q]["morte"].get("lugar") if isinstance(a.p[q].get("morte"), dict) else None
            x = r.setdefault(q, {"pos": q, "morte": ficou, "aprox": m_aprox, "lugar": a.lugar(slug) if isinstance(slug, str) else None, "filhos": [], "papel": ja_tem(a, q)})
            x["filhos"].append((filho, max(ficou - nasceu, 0), n_aprox or m_aprox))
    for x in r.values():
        x["filhos"].sort(key=lambda f: (f[1], f[0]))
    return sorted(r.values(), key=lambda x: (x["morte"], x["pos"]))


def mostra(a):
    lista = orfaos(a)
    if not lista:
        return [f"{a.titulo}: com as datas que há, ninguém perdeu o pai ou a mãe antes dos {MAIOR} anos na linha direta. Os irmãos não entram na conta: veja a data deles também. Falta data? Veja python3 ferramentas/faltam.py"]
    r = [f"{a.titulo}: morreram com filho menor: {len(lista)}", ""]
    for x in lista:
        r.append(f"  {a.nome(x['pos'])}, morte {'por volta de' if x['aprox'] else 'em'} {x['morte']}" + (f", {x['lugar']['nome']}" if x["lugar"] else ", lugar não anotado"))
        for filho, idade, talvez in x["filhos"]:
            r.append(f"      {a.nome(filho)} tinha {'mais ou menos ' if talvez else ''}{'menos de 1 ano' if not idade else f'{idade} ano' if idade == 1 else f'{idade} anos'}")
        r.append(f"      já na árvore: {x['papel']}" if x["papel"] else f"      procure inventário ou tutela de {x['morte']} em diante, na comarca do lugar da morte")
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
