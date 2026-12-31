#!/usr/bin/env python3
"""Quanto da árvore já se sabe, geração por geração, e onde cada linha para.

  python3 ferramentas/geracoes.py                 o placar e as linhas que param mais perto de você
  python3 ferramentas/geracoes.py --quantos 30    mais linhas

Todo mundo tem 2 pais, 4 avós, 8 bisavós, 16 trisavós. O script conta quantos já têm nome e quantos têm o passo provado ou
certo (metodos/02-prova.md), e mostra em quem cada linha parou. Quem a família pediu para não pesquisar não conta como falta.
Lê minha-familia/arvore/dados/. Não muda nenhum arquivo e não acessa a internet. Gente viva entra só na conta, sem nome.
"""
import argparse
import datetime
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import faltam  # noqa: E402

CASA = AQUI.parent / "minha-familia"
NOMES = ["você", "pais", "avós", "bisavós", "trisavós", "tetravós"]
FIRME = {"provado", "certo"}


def geracao(n):
    """Da sexta geração em diante cada família chama de um jeito: aqui vale o número."""
    return NOMES[n] if n < len(NOMES) else f"{n}ª geração"


def placar(a):
    """[{geracao, nomes, firmes, total}], até a última geração com alguém. Implexo conta nas duas posições, porque preenche as duas."""
    r, conhecidas = [], [q for q in a.p if a.p[q].get("nome")]
    acima = {q: a.dono(q) for q in conhecidas}
    fundo = max((q.bit_length() for q in conhecidas), default=1)
    # quem aparece em dois ramos tem os pais em uma posição só: eles valem para as duas
    ha = set(conhecidas)
    for g in range(1, fundo):
        ha |= {q for f in range(2 ** (g - 1), 2 ** g) if f in ha for q in (2 * f, 2 * f + 1) if a.dono(q) in acima} if g < 16 else set()
    for g in range(1, fundo):
        nesta = [q for q in ha if q.bit_length() == g + 1 and not a.e_fora(q)]
        fora = sum(2 ** (g + 1 - f.bit_length()) for f in a.fora if f.bit_length() <= g + 1 and not any(a.e_fora(f >> i) for i in range(1, f.bit_length())))
        firmes = sum(a.dono(q) in a.p and (a.dono(q) in a.vivas or a.p[a.dono(q)].get("nivel") in FIRME) for q in nesta)
        r.append({"geracao": g, "nomes": len(nesta), "firmes": firmes, "total": 2 ** g - fora, "fora": fora})
    return r


def paradas(a):
    """[(posição, [quem falta])] de quem está na árvore sem pai, sem mãe ou sem os dois, do mais perto para o mais longe."""
    r = []
    for q in sorted(a.p):
        if a.dono(q) != q or not a.p[q].get("nome"):
            continue
        falta = [t for t, x in (("o pai", 2 * q), ("a mãe", 2 * q + 1)) if not a.e_fora(x) and not (a.p.get(a.dono(x)) or {}).get("nome")]
        if falta:
            r.append((q, falta))
    return sorted(r, key=lambda x: (x[0].bit_length(), -len(x[1]), x[0]))


def barra(parte, total, largura=20):
    cheio = parte * largura // total if total else 0
    return "#" * max(cheio, bool(parte)) + "." * (largura - max(cheio, bool(parte)))


def lado(q):
    return "" if q < 4 else "lado do pai" if bin(q)[3] == "0" else "lado da mãe"


def mostra(a, quantos):
    p = placar(a)
    if not p:
        return [f"{a.titulo}: só há a primeira pessoa. Comece pelos pais e pelos avós."]
    r = [f"{a.titulo}: quanto já se sabe", ""]
    for x in p:
        fora = f", e {x['fora']} que a família pediu para não pesquisar" if x["fora"] else ""
        if x["total"]:
            r.append(f"  {geracao(x['geracao']):<12} {barra(x['nomes'], x['total'])} {x['nomes']} de {x['total']} com nome, {x['firmes']} com o passo firme{fora}")
    cheias = next((x["geracao"] - 1 for x in p if x["nomes"] < x["total"]), p[-1]["geracao"])
    if cheias:
        r += ["", f"Completa até {'os' if cheias < len(NOMES) else 'a'} {geracao(cheias)}."]
    linhas = paradas(a)
    if linhas:
        r += ["", f"ONDE AS LINHAS PARAM: {len(linhas)}"]
        for q, falta in linhas[:quantos]:
            g = q.bit_length() - 1
            nome = "uma pessoa viva: pergunte a ela" if q in a.vivas else a.nome(q)
            r.append(f"  {' e '.join(falta)} de {nome} ({', '.join(x for x in (geracao(g), lado(q)) if x)})")
        if len(linhas) > quantos:
            r.append(f"  e mais {len(linhas) - quantos}. Para ver: --quantos {len(linhas)}")
        r += ["", "As de cima são as mais perto de você, e destravam mais gente. O papel de cada uma: python3 ferramentas/faltam.py --pessoa \"NOME\""]
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--quantos", type=int, default=10, help="quantas linhas paradas mostrar (10)")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    print("\n".join(mostra(faltam.Arvore(o.dados, hoje or datetime.date.today().year), max(o.quantos, 1))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
