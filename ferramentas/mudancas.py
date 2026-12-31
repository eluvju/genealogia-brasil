#!/usr/bin/env python3
"""Por onde a família passou: entre que anos cada um mudou de cidade, e quando chegou ao Brasil.

  python3 ferramentas/mudancas.py                           as chegadas ao Brasil e as mudanças de cidade
  python3 ferramentas/mudancas.py --pessoa "Bento Jatobá"   o caminho de uma pessoa, com o que prova cada parada
  python3 ferramentas/mudancas.py --dados exemplo/arvore/dados

Quase ninguém deixou escrito o dia em que mudou. Mas o último papel em um lugar e o primeiro no outro fecham o período, e o
nascimento dos filhos ajuda muito: onde nasceu o filho, ali estava a mãe. O script junta tudo o que tem ano e lugar na
árvore, põe em ordem e mostra cada troca de cidade com o período mais curto que os papéis permitem.

Para que serve: o período da chegada diz que listas de navio e de hospedaria abrir. O da mudança diz em que cidade procurar
cada filho e o casamento. Período largo mostra onde falta papel.

Lê minha-familia/arvore/dados/, não muda nenhum arquivo e não acessa a internet. Gente viva fica de fora.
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
# quem é só citado não estava lá: o pai do noivo podia morar em outra cidade
NAO_ESTAVA = re.compile(r"^(?:[oa]s? )?(?:pai|m[ãa]e|av[óô]s?|sogr[oa]|vi[úu]v[oa]|herdeir[oa])\b|j[áa] falecid|citad|procurador|destinat", re.I)
DEPOIS = re.compile(r"invent[áa]ri|testament|partilha|missa|jornal|escritura", re.I)
FATO_DEPOIS = re.compile(r"invent[áa]rio|partilha|missa|ex[ée]quia", re.I)  # acontece sem a pessoa. Quem faz o testamento está vivo


def ordem(data, ano):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", str(data or ""))
    return (int(m[3]), int(m[2]), int(m[1])) if m and int(m[3]) == ano else (ano, 0, 0)


def ultimo_dia(p):
    """O último dia em que a pessoa podia estar viva, na forma de ordem(). Só com o ano, vale o fim dele. Sem notícia da morte, None."""
    _, aprox, dia, _, ate = auditar._limites_data(p.get("morte"), p.get("anos"), "morte")
    return None if not ate else (dia.year, dia.month, dia.day) if dia and not aprox else (ate, 12, 32)


def paradas(a, q):
    """[(ordem, lugar, o que aconteceu, é certo que estava lá?)] de uma pessoa, na ordem do tempo."""
    p, r = a.p[q], []
    fim = ultimo_dia(p)

    def poe(ano, slug, oque, data=None, firme=True, falecido=False):
        if ano and isinstance(slug, str) and slug:
            dia = ordem(data, ano)
            r.append((min(dia, fim) if falecido and fim else dia, slug, f"{oque} ({ano})", firme))  # o registro do óbito é de um dia depois

    if isinstance(p.get("nasc"), dict):
        ano, aprox = faltam.ano(p["nasc"], p.get("anos"))
        poe(ano, p["nasc"].get("lugar"), "nasceu", None if aprox else p["nasc"].get("texto"), not aprox)
    for f in faltam.fatos_da_ficha(p):
        texto = str(f.get("texto") or "").rstrip(". ")
        if not re.match(r"(?:nasce|nasceu|morre|morreu|falece)\b(?! (?:o|a) )", texto, re.I) and not FATO_DEPOIS.search(texto):
            poe(monta.ano_de(f.get("ano")), f.get("lugar"), texto[:1].lower() + texto[1:], f.get("data"))
    for d in a.docs:
        for x in monta.lista(d.get("papeis")):
            papel = str(x.get("papel") or "") if isinstance(x, dict) else ""
            if not papel or not isinstance(x.get("pos"), int) or a.dono(x["pos"]) != q or DEPOIS.search(str(d.get("tipo") or "")):
                continue
            batismo = re.search(r"batis|nasc", str(d.get("tipo") or ""), re.I)
            if not NAO_ESTAVA.search(papel) or batismo and re.match(r"(?:[oa] )?(?:pai|m[ãa]e)\b", papel, re.I) and not re.search("falecid", papel, re.I):
                poe(monta.ano_de(d.get("ano")), d.get("lugar"), f"{papel} em {d.get('titulo')}", d.get("data"), not batismo or q % 2 == 1 or papel[:1].lower() != "p", bool(faltam.FATOS["óbito"][1].search(papel)))
    for filho in {f for f in a.p if f in a.p and f not in a.vivas and (a.dono(2 * f) == q or a.dono(2 * f + 1) == q)}:
        x = a.p[filho]
        if isinstance(x.get("nasc"), dict):
            ano, aprox = faltam.ano(x["nasc"], x.get("anos"))
            poe(ano, x["nasc"].get("lugar"), f"nasceu {a.nome(filho)}, {'filha' if filho % 2 else 'filho'}", x["nasc"].get("texto"), q % 2 == 1 and not aprox)
    # ninguém muda de cidade depois de morto: o que veio depois sai, e a morte é a última parada
    r = [x for x in r if not fim or x[0] <= fim]
    if isinstance(p.get("morte"), dict):
        ano, aprox = faltam.ano(p["morte"], p.get("anos"), True)
        lugar, dia = p["morte"].get("lugar"), fim if fim and not aprox else (ano, 12, 32)
        if ano and isinstance(lugar, str) and lugar and all(x[0] <= dia for x in r):  # data em dúvida, com notícia mais nova da pessoa, não serve de ponta
            r.insert(0, (dia, lugar, f"morreu ({ano})", not aprox))
    # o mesmo acontecimento, dito na ficha, no papel e no filho, conta uma vez
    vistos, unicas = set(), []
    for x in sorted(r, key=lambda x: (x[0], not x[3])):
        if (x[0][0], x[1]) not in vistos:
            vistos.add((x[0][0], x[1]))
            unicas.append(x)
    return unicas


def trocas(lista):
    """[(antes, depois)]: as duas paradas que fecham cada mudança de lugar."""
    return [(x, y) for x, y in zip(lista, lista[1:]) if x[1] != y[1]]


def pais(a, slug):
    """O nome do país de fora, ou "" quando é no Brasil ou não se sabe."""
    lugar = a.lugar(slug)
    return lugar["regiao"].split(",")[-1].strip() if faltam.no_brasil(lugar) is None else ""


def no_brasil(a, slug):
    return bool(faltam.no_brasil(a.lugar(slug)))


def nome(a, slug):
    lugar = a.lugar(slug)
    return f"{lugar['nome']} ({lugar['regiao']})" if lugar["regiao"] else lugar["nome"]


def quando(x, y):
    de, ate = x[0][0], y[0][0]
    return f"em {de}" if de == ate else f"entre {de} e {ate}" + (f", {ate - de} anos para procurar" if ate - de > 1 else "")


def junta(a):
    """(chegadas, mudanças). O casal que fez a mesma troca aparece junto."""
    chegadas, mudou = {}, {}
    for q in a.mortos():
        for x, y in trocas(paradas(a, q)):
            onde = chegadas if pais(a, x[1]) and no_brasil(a, y[1]) else mudou
            onde.setdefault((x[1], y[1], x[0][0], y[0][0]), []).append((q, x, y))
    por = lambda d: sorted(d.values(), key=lambda g: (g[0][1][0], g[0][2][0], g[0][0]))
    return por(chegadas), por(mudou)


def conta(a, g):
    _, x, y = g[0]
    r = [f"  {', '.join(a.nome(q) for q, _, _ in g)}", f"      de {nome(a, x[1])} para {nome(a, y[1])}, {quando(x, y)}", f"      última notícia lá: {x[2]}. Primeira aqui: {y[2]}"]
    if not all(z[3] for _, *par in g for z in par):
        r.append("      uma das pontas é mais fraca: data aproximada, ou pai que podia estar em outro lugar quando o filho nasceu")
    return r


def sem_vivos(a, pasta):
    """A regra da página: o nome de quem pode estar vivo não sai em nenhum texto."""
    vivos, mortos = monta.quem_vive(pasta, a.hoje)
    lugares = {str(v) for x in a.lugares.values() for v in (x.get("nome"), x.get("regiao")) if v}
    return monta.Esconde({n: s for n, s in vivos.items() if n not in mortos}, mortos, lugares).texto


def uma(a, pedido):
    r = []
    for q in a.mortos():
        if any(faltam.tem_nome([n], pedido) or faltam.tem_nome([pedido], n) for n in a.nomes(q)):
            lista = paradas(a, q)
            r.append(f"{a.nome(q)}" + ("" if lista else ": nenhum fato com ano e lugar na árvore"))
            antes = None
            for x in lista:
                if antes and antes[1] != x[1]:
                    r.append(f"      mudou {quando(antes, x)}")
                r.append(f"  {x[0][0]}  {nome(a, x[1])}: {x[2].rsplit(' (', 1)[0]}" + ("" if x[3] else " (ponta fraca)"))
                antes = x
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--pessoa", help="o caminho de uma pessoa")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    a = faltam.Arvore(o.dados, hoje or datetime.date.today().year)
    limpa = sem_vivos(a, o.dados)
    if o.pessoa:
        r = uma(a, o.pessoa)
        if not r:
            sys.exit(f'"{o.pessoa}" não está entre as pessoas que já morreram desta família.')
        print("\n".join(map(limpa, r)))
        return
    chegadas, mudou = junta(a)
    if not chegadas and not mudou:
        print(f"{a.titulo}: ninguém mudou de lugar, com o que há na árvore. A conta usa só fato e papel com ano e com lugar.")
        return
    r = [a.titulo]
    if chegadas:
        r += ["", f"Chegaram ao Brasil: {sum(map(len, chegadas))}. Abra as listas de navio e de hospedaria desse período (metodos/11-imigrantes.md)"]
        for g in chegadas:
            r += conta(a, g)
    if mudou:
        r += ["", "Mudaram de lugar"]
        for g in mudou:
            r += conta(a, g)
    r += ["", "Os papéis dizem onde a pessoa estava naquele dia, e não onde morava: um casamento podia ser na terra da noiva."]
    print("\n".join(map(limpa, r)))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
