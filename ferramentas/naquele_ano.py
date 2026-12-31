#!/usr/bin/env python3
"""Quem da família estava vivo em um ano, com que idade, e onde.

Serve quando você acha uma lista de época (eleitores, jurados, moradores, passageiros, anúncio de jornal) e quer saber
quem pode estar nela. E para imaginar a família em um dia da História.

  python3 ferramentas/naquele_ano.py 1876
  python3 ferramentas/naquele_ano.py 1876 --lugar "Ouro Preto"    só quem pode ter estado lá

Lê minha-familia/arvore/dados/, com os irmãos anotados em cada ficha. Quem está vivo hoje não aparece. Não muda nenhum
arquivo e não acessa a internet.
"""
import argparse
import datetime
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import auditar  # noqa: E402
import faltam  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"
VELHO = 100  # sem o ano da morte, ninguém é contado como vivo depois desta idade


def limites(p, tipo):
    """(o ano mais cedo, o mais tarde, é aproximado?) do nascimento ou da morte. "Antes de 1907" não tem o mais cedo."""
    _, aprox, _, de, ate = auditar._limites_data(p.get(tipo), str(p.get("anos") or ""), tipo)
    return de, ate, aprox


def passos(a, pos):
    """[(ano, lugar)] em que a pessoa esteve, em ordem: nasceu, casou, batizou filho, morreu."""
    p, r = a.p[pos], []
    for tipo in ("nasc", "morte"):
        b = p.get(tipo) if isinstance(p.get(tipo), dict) else {}
        r.append((faltam.ano(b)[0], b.get("lugar")))
    r += [(monta.ano_de(f.get("ano")), f.get("lugar")) for f in faltam.fatos_da_ficha(p)]
    filho = a.p.get(pos >> 1) if pos > 1 and pos >> 1 not in a.vivas else None
    if filho and isinstance(filho.get("nasc"), dict):  # onde o filho nasceu, os pais estavam
        r.append((faltam.ano(filho["nasc"])[0], filho["nasc"].get("lugar")))
    return sorted(((ano, a.lugar(l)) for ano, l in r if ano and isinstance(l, str) and l), key=lambda x: x[0])


def onde(lugares, ano):
    """A frase do lugar, e os nomes possíveis: o último antes daquele ano e o primeiro depois."""
    antes, depois = [x for x in lugares if x[0] <= ano], [x for x in lugares if x[0] > ano]
    perto = [*antes[-1:], *depois[:1]]
    if not perto:
        return "não se sabe onde", []
    if antes and antes[-1][0] == ano or len({l["nome"] for _, l in perto}) == 1:
        ultimo = antes[-1] if antes else depois[0]
        return f"em {ultimo[1]['nome']}" + ("" if ultimo[0] == ano else f" ({' e '.join(str(x[0]) for x in perto)})"), perto[:1] if ultimo[0] == ano else perto
    return "entre " + " e ".join(f"{l['nome']} ({n})" for n, l in perto), perto


def vivo_em(nasc, morte, ano, indicio=()):
    """"sim", "talvez" ou "" (não), pelos limites das duas datas. indicio: anos em que a pessoa aparece viva em um papel."""
    (n_de, n_ate, _), (m_de, m_ate, _) = nasc, morte
    if n_de is not None and n_de > ano or m_ate is not None and m_ate < ano:
        return ""
    visto = [x for x in indicio if x]
    if visto and min(visto) <= ano <= max(visto):
        return "sim"
    if n_de is None and n_ate is None:
        # sem o nascimento, só dá para dizer algo perto dos anos em que ela aparece
        return "talvez" if visto and min(visto) - 50 <= ano <= max(visto) + 50 else ""
    nasceu = n_ate if n_ate is not None else n_de
    if m_de is None and m_ate is None and ano - nasceu > VELHO:
        return ""
    certo = n_ate is not None and n_ate <= ano and m_de is not None and m_de >= ano
    return "sim" if certo else "talvez"


def meio(nasc):
    anos = [x for x in nasc[:2] if x is not None]
    return sum(anos) / len(anos) if anos else 0


def idade(nasc, ano):
    de, ate, aprox = nasc
    if de is None or ate is None:
        return ""
    if aprox:
        return f"uns {max(ano - (de + ate) // 2, 0)} anos"
    if ano == de:
        return "nasceu nesse ano"
    return f"{ano - de - 1} ou {ano - de} anos"


def estado(a, pos, ano, nasc):
    """Criança pequena não precisa de estado civil."""
    if nasc[0] is not None and ano - nasc[0] < 14:
        return ""
    casou = [monta.ano_de(f.get("ano")) for f in faltam.fatos_da_ficha(a.p[pos]) if faltam.CASOU.search(str(f.get("texto") or ""))]
    casou = [x for x in casou if x]
    return "" if not casou else f"já era casad{'a' if a.p[pos].get('sexo') == 'F' else 'o'}" if min(casou) < ano else "casou nesse ano" if min(casou) == ano else "ainda sem casar, pelo que se sabe"


def familia_em(a, ano):
    """[{certeza, nome, idade, lugar, lugares, estado, quem}] de quem vivia naquele ano, dos mais velhos para os mais novos."""
    r, vistos = [], set()
    for pos in a.mortos():
        p, lugares = a.p[pos], passos(a, pos)
        nasc, morte = limites(p, "nasc"), limites(p, "morte")
        indicio = [monta.ano_de(f.get("ano")) for f in faltam.fatos_da_ficha(p) if str(f.get("texto") or "") and not auditar.POS_MORTE_OK.search(str(f["texto"]))] + faltam.filhos(a, pos)
        certeza = vivo_em(nasc, morte, ano, indicio)
        if certeza:
            texto, perto = onde(lugares, ano)
            r.append({"certeza": certeza, "nome": a.nome(pos), "idade": idade(nasc, ano), "onde": texto, "lugares": [l for _, l in perto], "estado": estado(a, pos, ano, nasc), "quem": "", "ordem": meio(nasc)})
        for i in monta.lista(p.get("irmaos")):
            if not isinstance(i, dict) or i.get("vivo") is True or not i.get("nome"):
                continue
            nasc, morte = limites(i, "nasc"), limites(i, "morte")
            if morte == (None, None, False) and (nasc[1] is None or nasc[1] > a.hoje - nomes.VIVO):
                continue  # sem óbito e com menos de 110 anos, ou sem data: pode estar vivo
            certeza, chave = vivo_em(nasc, morte, ano), (nomes.limpo(i["nome"]), nasc[:2])
            if certeza and chave not in vistos:
                vistos.add(chave)
                r.append({"certeza": certeza, "nome": str(i["nome"]), "idade": idade(nasc, ano), "onde": "", "lugares": [l for _, l in onde(lugares, ano)[1]], "estado": "", "quem": f"irmã{'' if i.get('sexo') == 'F' else 'o'} de {a.nome(pos)}", "ordem": meio(nasc)})
    return sorted(r, key=lambda x: (x["ordem"], x["nome"]))


def no_lugar(x, lugar):
    alvo = nomes.limpo(lugar)
    return any(alvo in nomes.limpo(f"{l['nome']}, {l['regiao']}") for l in x["lugares"])


def linha(x):
    return f"  {x['nome']}: " + ", ".join(t for t in (x["quem"], x["idade"], x["estado"], x["onde"]) if t)


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ano", type=int)
    ap.add_argument("--lugar", help="só quem pode ter estado neste lugar, ou neste estado")
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    o = ap.parse_args(argv)
    hoje = hoje or datetime.date.today().year
    if not 1400 <= o.ano <= hoje:
        sys.exit(f"Diga um ano entre 1400 e {hoje}.")
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    a = faltam.Arvore(o.dados, hoje)
    todos = familia_em(a, o.ano)
    gente = [x for x in todos if no_lugar(x, o.lugar)] if o.lugar else todos
    print(f"{a.titulo} em {o.ano}{f', em {o.lugar}' if o.lugar else ''}\n")
    for certeza, titulo in (("sim", "ESTAVAM VIVOS"), ("talvez", "PODEM TER ESTADO VIVOS (falta uma das datas, ou ela é aproximada)")):
        grupo = [x for x in gente if x["certeza"] == certeza]
        if grupo:
            print("\n".join([f"{titulo}: {len(grupo)}", *map(linha, grupo), ""]))
    if not gente:
        print("Ninguém que se saiba.\n")
    sem = sum(not x["lugares"] for x in todos) if o.lugar else 0
    if sem:
        print(f"De mais {sem} não se sabe o lugar. Sem --lugar, eles aparecem.")
    print("O lugar é o do papel mais perto daquele ano: a pessoa pode ter estado em outro. Quem está vivo hoje não entra.")
    print("Achou a lista? Passe a família por ela: python3 ferramentas/nomes.py texto ARQUIVO")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
