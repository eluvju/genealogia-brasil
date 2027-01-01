#!/usr/bin/env python3
"""Sugere grafias de um nome para pesquisar em documentos e índices.

O programa ordena as trocas mais comuns, como s por z, i por y ou ph por f.
Também gera consultas com os curingas ? e * e uma expressão regular para
buscar_texto.py. Use --duas para combinar duas trocas no mesmo nome.

Uso:
    python3 grafias.py Menezes
    python3 grafias.py Moraes --duas
    python3 grafias.py Menezes --ou --com Bento      uma linha só, pronta para colar
    python3 grafias.py Pereira --mal-lido             o que a máquina pode ter lido no lugar

Com --mal-lido, a troca não é de som, é de desenho: na letra de mão, "ri" parece
"n", "n" parece "u" e o S grande parece L. Serve quando o índice foi feito por
máquina ou por quem não conhecia a família, e a busca pelo nome certo deu zero.

Com --ou sai "Bento Menezes" OR "Bento Meneses" OR ..., para buscador que aceita
aspas e OR. Vão as 8 mais comuns: linha comprida demais, muito site corta ou
recusa. Mude com --max.
"""

from __future__ import annotations

import argparse
import itertools
import re
import unicodedata

# (pedaço, trocas). Vale a primeira linha que casar, então o mais longo vem
# antes.
TROCAS = [
    (r"aens$|aes$|ais$", ["aes", "ais", "aens"]),
    (r"oens$|oes$|oez$", ["oes", "oens", "oez"]),
    (r"ao$|am$", ["ao", "am", "an"]),
    (r"(?:mp|m|n)(?=[çc]a[om]$)", ["n", "mp", "m", "nn"]),
    (r"es$|ez$", ["es", "ez", "is"]),
    (r"ph|ff|f", ["f", "ph", "ff"]),
    (r"pt|t(?=ista)", ["t", "pt", "tt", "th", "ct"]),
    (r"th|tt|ct|t", ["t", "th", "tt", "ct"]),
    (r"ch", ["ch", "x", "c"]),
    (r"qu", ["qu", "cu", "gu", "co"]),
    (r"sc(?=[eiy])", ["sc", "c", "s", "ss"]),
    (r"(?<=[aeiou])c(?=[eiy])", ["c", "s", "z", "ss", "sc"]),
    (r"ss|ç|c(?=[eiy])|s|z", ["s", "z", "ss", "c"]),
    (r"cc|c|k|q", ["c", "cc", "k", "q", "g"]),
    (r"g(?=[eiy])|j", ["g", "j", "i"]),
    (r"gu(?=[eiy])", ["gu", "g"]),
    (r"g", ["g", "q", "c"]),
    (r"x", ["x", "ch", "s"]),
    (r"ll|l", ["l", "ll", "r"]),
    (r"rr|r", ["r", "rr", "l"]),
    (r"nn|n", ["n", "nn", "m"]),
    (r"mm|m", ["m", "mm", "n"]),
    (r"pp|p", ["p", "pp"]),
    (r"dd|d", ["d", "dd"]),
    (r"ei?a(?=s?$)", ["eia", "ea", "eya"]),
    (r"y|i", ["i", "y", "e"]),
    (r"e[iy](?=[jrx])", ["ei", "ey", "e"]),
    (r"a[iy](?=x)", ["ai", "ay", "a"]),
    (r"e", ["e", "i"]),
    (r"ou", ["ou", "o", "oi", "u", "ov"]),
    (r"o", ["o", "u"]),
    (r"v|w", ["v", "w", "u", "b"]),
    (r"u", ["u", "o", "v"]),
    (r"b", ["b", "v"]),
    (r"h", ["h", ""]),
]
# Letras que se parecem na escrita de mão, da confusão mais fácil para a mais
# rara. Não é conta de quantas vezes acontece: é o desenho da letra.
PARECIDAS = [
    ("ss", "rr"), ("n", "u"), ("u", "n"), ("ri", "n"), ("m", "ni"), ("ni", "m"),
    ("in", "m"), ("m", "nn"), ("rn", "m"), ("e", "c"), ("c", "e"), ("a", "o"), ("o", "a"),
    ("ss", "fs"), ("s", "r"), ("r", "s"), ("l", "t"), ("t", "l"), ("l", "b"),
    ("b", "l"), ("h", "k"), ("h", "b"), ("cl", "d"), ("d", "cl"), ("v", "r"),
    ("r", "v"), ("v", "u"), ("g", "y"), ("y", "g"), ("q", "g"), ("z", "r"),
    ("a", "u"), ("i", "e"), ("m", "n"), ("f", "p"),
]
# A maiúscula tem voltas, e as confusões são outras.
PARECIDAS_NO_COMECO = {
    "a": "ch", "b": "rp", "c": "eg", "d": "o", "e": "c", "f": "t", "g": "cy",
    "h": "nk", "i": "j", "j": "ift", "k": "h", "l": "s", "m": "n", "n": "m",
    "o": "d", "p": "rb", "q": "g", "r": "pb", "s": "l", "t": "fj", "u": "v",
    "v": "u", "y": "g", "z": "l",
}
PADROES = tuple((re.compile(padrao), trocas) for padrao, trocas in TROCAS)
VOGAIS = tuple(
    "aeiouy"
)  # antes delas o escrivão às vezes põe um H que não existe


# Letras que não são "letra com acento": a normalização não mexe nelas, e a palavra se partia ali (Spieß virava "spie").
LETRAS = str.maketrans({"ß": "ss", "ẞ": "SS", "ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ı": "i", "ſ": "s"})


def limpo(texto: str, trocar: bool = True) -> str:
    """Minúsculas e sem acento, mas guarda o ç para saber que tem som de s. Sem trocar, ß e ł também ficam."""
    fora = []
    for letra in texto.lower():
        if letra == "ç":
            fora.append("ç")
            continue
        fora += [
            c
            for c in unicodedata.normalize("NFD", letra)
            if not unicodedata.combining(c)
        ]
    return "".join(fora).translate(LETRAS if trocar else {})


def pedacos(nome: str, trocar: bool = True) -> list[tuple[str, list[str]]]:
    """Quebra o nome em pedaços: [(o que está escrito, [trocas])]."""
    nome, i = limpo(nome, trocar), 0
    saida: list[tuple[str, list[str]]] = []
    while i < len(nome):
        for padrao, trocas in PADROES:
            m = padrao.match(nome, i)
            if m and m.group():
                atual = "c" if m.group() == "ç" else m.group()
                # letra dobrada no começo do nome quase não existe; H que
                # cai (troca vazia) existe
                saida.append(
                    (
                        atual,
                        [
                            t
                            for t in trocas
                            if t != atual and (i or not t or t[:1] != t[1:2])
                        ],
                    )
                )
                i = m.end()
                break
        else:
            saida.append((nome[i], []))
            i += 1
    return saida


def escritas(nome: str) -> list[list[tuple[str, list[str]]]]:
    """Os pedaços do nome. Com ß, ł ou ø são duas escritas: a trocada (weiss) e a do livro (weiß)."""
    trocada, do_livro = pedacos(nome), pedacos(nome, trocar=False)
    return [trocada] if trocada == do_livro else [trocada, do_livro]


def peso(pedaco: str) -> int:
    """Atribui pesos menores às trocas mais comuns."""
    if pedaco in (
        "s",
        "ss",
        "z",
        "c",
        "es",
        "ez",
        "aes",
        "ais",
        "aens",
        "oes",
        "oens",
        "i",
        "y",
        "ph",
        "th",
    ):
        return 0
    return 2 if pedaco in ("e", "o", "u") else 1


def variantes(nome: str, duas: bool = False) -> list[str]:
    """Sugere grafias alternativas em ordem de prioridade para pesquisa.

    Args:
        nome: Nome ou sobrenome a pesquisar.
        duas: Inclui combinações das trocas mais comuns em duas posições.

    Returns:
        Uma lista de grafias alternativas sem a forma original.
    """
    p = pedacos(nome)
    base = [x for x, _ in p]
    vistos = {"".join(base)}
    saida: list[str] = []
    # Primeiro a troca mais comum de cada pedaço, depois a segunda mais
    # comum...
    uma = sorted(
        (
            (ordem, i, t)
            for i, (_, ts) in enumerate(p)
            for ordem, t in enumerate(ts)
        ),
        key=lambda x: (x[0] + peso(base[x[1]]), x[1]),
    )
    grupos = [[(i, t)] for _, i, t in uma]
    if duas:
        comuns = [(i, t) for ordem, i, t in uma if ordem == 0]
        grupos += [
            list(par)
            for par in itertools.combinations(comuns, 2)
            if par[0][0] != par[1][0]
        ]
    for grupo in grupos:
        novo = list(base)
        for i, t in grupo:
            novo[i] = t
        novo = "".join(novo)
        if novo not in vistos:
            vistos.add(novo)
            saida.append(novo)
    if base and base[0] in VOGAIS:
        saida.append(
            "h" + "".join(base)
        )  # "Hermida" por "Ermida": é a mais rara, vai no fim
    return saida


def mal_lidas(nome: str) -> list[str]:
    """O que se pode ler no lugar do nome, com um erro de cada vez.

    Começa pelas trocas no meio do nome, da mais fácil para a mais rara. As
    da maiúscula entram no meio da lista, para não ficarem fora das primeiras.
    """
    base = limpo(nome).replace("ç", "c")
    # o começo de cada palavra: em "Vaz Curió" há duas maiúsculas
    comeco = {m.start() for m in re.finditer(r"[a-z]+", base)}
    meio = [
        base[:i] + para + base[i + len(de) :]
        for de, para in PARECIDAS
        for i in range(len(base))
        if base.startswith(de, i) and i not in comeco
    ]
    grandes = [
        base[:i] + t + base[i + 1 :]
        for i in sorted(comeco)
        for t in PARECIDAS_NO_COMECO.get(base[i], "")
    ]
    return [
        x
        for x in dict.fromkeys(meio[:4] + grandes + meio[4:])
        if x != base
    ]


def curingas(nome: str) -> list[str]:
    """Uma busca por letra duvidosa. Mantém ao menos três letras certas."""
    saida: list[str] = []
    for p in escritas(nome):
        for i, (atual, trocas) in enumerate(p):
            if not trocas or i == 0:
                continue
            # um "?" por letra do pedaço: "gom??" acha Gomes e Gomez, e "gom?" não acha nenhum dos dois
            sinal = "?" * len(atual) if all(len(t) == len(atual) for t in trocas[:2]) else "*"
            novo = "".join(sinal if j == i else x for j, (x, _) in enumerate(p))
            if len(re.sub(r"[?*]", "", novo)) >= 3 and novo not in saida:
                saida.append(novo)
    return saida


def expressao(nome: str) -> str:
    """Pega o nome certo e qualquer mistura das trocas, em texto sem acento."""
    formas = [
        ("h?" if p and p[0][0] in VOGAIS else "")
        + "".join(
            re.escape(a)
            if not ts
            else "(?:"
            + "|".join(re.escape(x) for x in [a, *ts] if x)
            + ")"
            + ("?" if "" in ts else "")
            for a, ts in p
        )
        for p in escritas(nome)
    ]
    return formas[0] if len(formas) == 1 else f"(?:{'|'.join(formas)})"


def linha_ou(
    nome: str, com: str = "", duas: bool = False, quantas: int = 8, lido: bool = False
) -> str:
    """Junta o nome e as grafias mais comuns em uma busca só, com aspas e OR.

    Args:
        nome: Nome ou sobrenome a pesquisar, que abre a linha como foi escrito.
        com: Prenome que vai antes, dentro das aspas.
        duas: Inclui combinações de duas trocas.
        quantas: Quantas formas pôr na linha, contando o próprio nome.
        lido: Usa os erros de leitura no lugar das grafias.
    """
    outras = mal_lidas(nome) if lido else variantes(nome, duas)
    formas = [nome, *(x.title() if lido else x.capitalize() for x in outras)]
    return " OR ".join(
        f'"{" ".join(f"{com} {x}".split())}"' for x in formas[: max(quantas, 1)]
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("nome", nargs="+", help="um ou mais nomes ou sobrenomes")
    ap.add_argument(
        "--duas", action="store_true", help="inclui duas trocas ao mesmo tempo"
    )
    ap.add_argument(
        "--mal-lido",
        action="store_true",
        help="o que a máquina pode ter lido errado, pelo desenho da letra",
    )
    ap.add_argument(
        "--max",
        type=int,
        help="quantas grafias mostrar (padrão: 40, ou 8 com --ou)",
    )
    ap.add_argument(
        "--ou",
        action="store_true",
        help='só a linha pronta: "Menezes" OR "Meneses" OR ...',
    )
    ap.add_argument(
        "--com",
        default="",
        metavar="PRENOME",
        help="com --ou, o prenome que vai antes, dentro das aspas",
    )
    args = ap.parse_args()
    if args.com and not args.ou:
        ap.error("--com só vale junto com --ou")
    if args.mal_lido and args.duas:
        ap.error("--duas é para grafia, e não funciona com --mal-lido")
    if args.ou:
        for nome in args.nome:
            print(linha_ou(nome, args.com, args.duas, args.max or 8, args.mal_lido))
        return
    args.max = 40 if args.max is None else args.max
    if args.mal_lido:
        for nome in args.nome:
            v = mal_lidas(nome)
            print(f"\n{nome}")
            print(
                "  Mal lido: "
                + ", ".join(x.title() for x in v[: args.max])
                + (" ..." if len(v) > args.max else "")
            )
        print("\nAchou com um destes? Abra a imagem e leia: pode ser outra família.")
        return
    for nome in args.nome:
        v = variantes(nome, args.duas)
        print(f"\n{nome}")
        print(
            "  Grafias:  "
            + ", ".join(x.capitalize() for x in v[: args.max])
            + (" ..." if len(v) > args.max else "")
        )
        print(
            "  Curinga:  " + ", ".join(x.capitalize() for x in curingas(nome))
        )
        print("  Regex:    " + expressao(nome))
    print(
        "\nTeste também: o sobrenome no lugar do nome, nome "
        "parecido no lugar do certo,"
    )
    print("com e sem 'de', 'da', 'dos', e só o primeiro nome com o dos pais.")


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
