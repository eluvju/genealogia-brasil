#!/usr/bin/env python3
"""Quanto era: alqueire, tarefa, légua, braça e contos de réis do inventário, em medida de hoje.

  python3 ferramentas/medidas.py "3 alqueires" --uf MG              em hectares, com cada tipo que se usava no estado
  python3 ferramentas/medidas.py "meia légua" "150 braças"          em metros
  python3 ferramentas/medidas.py '2:450$000' "3 patacas"            o que está escrito, em réis
  python3 ferramentas/medidas.py soma '1:200$000' '350$500' '80$'   soma os bens de uma lista. Com --total, confere
  python3 ferramentas/medidas.py "uma sorte de terras com 40 braças de frente e meia legua de fundo"

Valor com cifrão vai entre aspas simples: entre aspas duplas, o terminal come o pedaço depois do $.

A mesma palavra valia coisas diferentes em cada lugar: o alqueire paulista tem metade do mineiro. Por isso o script dá todos os
tipos registrados para o estado, e não um número só. A escritura às vezes diz qual era: "alqueire de cem braças por cem".

Não diz quanto o dinheiro valeria hoje: não há conta séria para isso. Para saber se a família tinha pouco ou muito, compare com
outros inventários do mesmo lugar e da mesma década.

De onde vêm os números, conferidos em 30/12/2026:
- terra: Tabela de medidas agrárias não decimais (https://www.ipeadata.gov.br/doc/TABELA_MEDIDA_AGRARIA_NAO_DECIMAL.pdf), feita com
  os dados do Serviço de Estatística da Produção, do Ministério da Agricultura, de 1946. Só entram aqui as linhas em que a conta fecha;
- pataca de 320 réis e cruzado de 400: Banco Central (https://www.bcb.gov.br/content/acessoinformacao/museudocs/pub/Cartilha_Dinheiro_no_Brasil.pdf);
- cruzeiro no lugar do mil-réis, em 1942: Senado (https://www12.senado.leg.br/manualdecomunicacao/guia-de-economia/unidades-monetarias-brasileiras);
- légua de sesmaria, de 3.000 braças: é a dos papéis antigos de terra, e a da data de sesmaria da mesma tabela (uma légua por três);
- palmo, vara, vintém e tostão: uso corrente, sem fonte oficial conferida.
Não acessa a internet e não grava nada.
"""
import argparse
import re
import sys
import unicodedata
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datas  # noqa: E402

# nome; braças de um lado x do outro; estados. "todos" é o país inteiro. A área sai da conta, com a braça de 2,20 m
TERRA = [x.split(";") for x in """
alqueire;50x50;SP MG
alqueire;50x75;MG MT
alqueire;75x75;todos
alqueire;80x80;ES SP MG
alqueire;75x100;RJ MG
alqueire;100x150;MG
alqueire;100x200;MG MT
alqueire;200x200;MG BA GO
alqueire paulista;50x100;MA ES RJ SP MG PE SC RS MT GO PB
alqueire mineiro;100x100;AC RN BA ES RJ SP SC RS MT GO TO MG
cinquenta;50x50;AM PA MA PI CE RN PB PE AL SP SC RS
geira;20x20;SP SC
linha;25x25;MA PI PE
litro;5x25;SP PR SC GO TO MG
litro;4x25;SP SC PR GO TO MG
quadra;12x12;PE SP MG
quadra;60x60;AC AM PA PI CE PE AL ES RJ SP SC RS MT MG
quadra;100x100;AM PA PI CE PB PE AL ES MT GO MG
quarta;50x25;SP PR SC RS MT MG
quarta;50x50;ES RJ RS MT GO MG
quarta;40x40;MG
tarefa;12x12;SP MT MG
tarefa;15x15;SP MT MG
tarefa;20x20;MG
tarefa;25x25;todos
tarefa baiana;30x30;PB PE BA SP GO MG
data de sesmaria;3000x9000;PI
""".strip().split("\n")]
SO_AREA = {"tarefa": [("CE", 3630), ("AL SE", 3053)], "quadra de sesmaria": [("MG", 10890000)]}
COMPRIDO = {"braca": [("todos", 2.2)], "palmo": [("todos", 0.22)], "vara": [("todos", 1.1), ("AC AM MA CE PB PE SE BA PR GO MG", 2.2)],
            "legua": [("todos", 6000), ("CE RN", 5280), ("RS MA", 6600)]}
SESMARIA = 6600  # a légua de 3.000 braças. A de 6.000 metros é de uma tabela de 1946
DINHEIRO = {"conto": 1_000_000, "real": 1, "vintem": 20, "tostao": 100, "pataca": 320, "cruzado": 400}
UFS = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
BRACA = 2.2
PALAVRA = {"alqueires": "alqueire", "tarefas": "tarefa", "leguas": "legua", "bracas": "braca", "palmos": "palmo", "varas": "vara", "quartas": "quarta", "quadras": "quadra", "litros": "litro",
           "geiras": "geira", "linhas": "linha", "cinquentas": "cinquenta", "contos": "conto", "vintens": "vintem", "tostoes": "tostao", "patacas": "pataca", "cruzados": "cruzado", "reis": "real"}
CONHECIDAS = {*PALAVRA.values()}
MEIA = {"meia": Fraction(1, 2), "meio": Fraction(1, 2), "terca": Fraction(1, 3)}


def liso(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower().replace("ç", "c")) if not unicodedata.combining(c))


def le_reis(texto):
    """O valor escrito com o cifrão no meio: "2:450$000", "350$", "Rs. 1.200:000$000". None quando não é dinheiro."""
    m = re.fullmatch(r"(?:rs\.?\s*)?(?:([\d.]+)[:])?(\d{1,3}(?:\.\d{3})*|\d*)[$](\d{3}|\d{0})(?:\s*(?:rs|reis)\.?)?", liso(texto).strip())
    if not m or not any(m.groups()):
        return None
    contos, mil, reis = (int((x or "0").replace(".", "")) for x in m.groups())
    return contos * 1_000_000 + mil * 1000 + reis


def em_reis(n):
    """1200500 vira 1:200$500."""
    contos, resto = divmod(round(n), 1_000_000)
    return f"{contos}:{resto // 1000:03}${resto % 1000:03}" if contos else f"{resto // 1000}${resto % 1000:03}"


def por_extenso(n):
    contos, resto = divmod(round(n), 1_000_000)
    mil, reis = divmod(resto, 1000)
    partes = [f"{contos} conto{'s' if contos > 1 else ''}"] * bool(contos) + [f"{mil} mil"] * bool(mil) + [str(reis)] * bool(reis)
    if (contos, mil, reis) == (0, 1, 0):
        return "mil réis"
    r = " e ".join([", ".join(partes[:-1]), partes[-1]] if len(partes) > 1 else partes or ["0"])
    return r + (" de réis" if contos and not mil and not reis else " réis")


def numero(x):
    return f"{x:,.2f}".replace(",", " ").replace(".", ",").rstrip("0").rstrip(",").replace(" ", ".")


def valor(pedaco):
    """O número de um pedaço inteiro ("cento e vinte mil e quinhentos" é 120.500), ou None quando sobra palavra."""
    if "mil" in pedaco:
        k = pedaco.index("mil")
        antes, depois = pedaco[:k], pedaco[k + 1:]
        a = valor(antes) if antes else 1
        b = valor(depois[1:] if depois[:1] == ["e"] else depois) if depois else 0
        return a * 1000 + b if a and b is not None and b < 1000 else None
    if len(pedaco) == 1 and re.fullmatch(r"\d+", pedaco[0]):
        return int(pedaco[0])
    t = datas.Texto(" ".join(pedaco)).p if pedaco and pedaco[0] != "e" and not any(x.isdigit() for x in pedaco) else []
    return t[0][0] if len(t) == 1 and isinstance(t[0][0], int) else None


def quantos(palavras, i):
    """(quantidade, onde começa) do que vem antes da medida: "3", "meia", "duas", "tres e meio", "2,5"."""
    if i < 1:
        return Fraction(1), i
    p = palavras[i - 1]
    if p in MEIA:
        if i > 2 and palavras[i - 2] == "e":
            n, k = quantos(palavras, i - 2)
            return (n + MEIA[p], k) if k < i - 2 else (MEIA[p], i - 1)
        return MEIA[p], i - 1
    if p != "mil" and re.fullmatch(r"\d+(?:[.,]\d+)?", p):
        return Fraction(p.replace(".", "").replace(",", ".") if re.fullmatch(r"\d{1,3}(\.\d{3})+", p) else p.replace(",", ".")), i - 1
    k, achado = i, None
    while k > 0 and i - k < 12:  # "cento e vinte e cinco": o maior pedaço que é um número só
        k -= 1
        n = valor(palavras[k:i])
        if n is not None:
            achado = (Fraction(n), k)
    return achado or (Fraction(1), i)


def do_estado(estados, uf):
    return estados == "todos" or not uf or uf in estados.split()


def terra(nome, n, uf):
    """[(rótulo, metros quadrados)] de cada tipo daquela medida que se usava no estado."""
    r = []
    for tipo, lados, estados in TERRA:
        if (tipo == nome or tipo.split()[0] == nome and " de " not in tipo) and do_estado(estados, uf):
            a, b = map(int, lados.split("x"))
            r.append((f"{tipo} de {a} por {b} braças" + ("" if uf else f" ({estados.replace(' ', ', ')})"), float(n) * a * b * BRACA ** 2))
    for estados, m2 in SO_AREA.get(nome, []):
        if do_estado(estados, uf):
            r.append((f"{nome} de {numero(m2)} m²" + ("" if uf else f" ({estados.replace(' ', ', ')})"), float(n) * m2))
    return sorted(r, key=lambda x: x[1])


def le(texto, uf=""):
    """[linhas] do que o texto diz: cada medida e cada valor, na ordem."""
    r = []
    for m in re.finditer(r"(?:Rs\.?\s*)?[\d.]*:?[\d.]*\$(?:\d{3})?", texto):
        v = le_reis(m.group())
        if v is not None:
            r.append(f"{m.group().strip()}: {por_extenso(v)}")
    resto = liso(re.sub(r"(?:Rs\.?\s*)?[\d.]*:?[\d.]*\$(?:\d{3})?", " ", texto))
    p = re.findall(r"\d+(?:[.,]\d+)*|[a-z]+", resto)
    moedas = []
    for i, x in enumerate(p):
        x = PALAVRA.get(x, x)
        if x in ("sesmaria", "sesmarias") and p[i - 1:i] == ["de"]:
            continue
        n, k = quantos(p, i)
        fim = i + 1
        if p[i + 1:i + 2] == ["e"] and p[i + 2:i + 3] and p[i + 2] in MEIA and PALAVRA.get("".join(p[i + 3:i + 4]), "".join(p[i + 3:i + 4])) not in CONHECIDAS:
            n, fim = n + MEIA[p[i + 2]], i + 3  # "tres alqueires e meio"
        dito = " ".join(p[k:fim])
        quadrada = p[i + 1:i + 2] and p[i + 1].startswith("quadrad")
        if x in DINHEIRO:
            if x == "real" and p[i - 1:i] == ["de"]:  # o "de réis" de "dois contos de réis"
                continue
            if k < i:
                moedas.append((dito, n * DINHEIRO[x]))
        elif x in COMPRIDO:
            def tamanho(metros):
                return f"{numero(float(n) * metros ** 2 / 10000)} hectares" if quadrada else f"{numero(float(n) * metros)} metros"

            dito += " quadradas" if quadrada else ""
            de_sesmaria = x == "legua" and p[i + 1:i + 3] == ["de", "sesmaria"]
            for estados, metros in COMPRIDO[x] if not de_sesmaria else ():
                if do_estado(estados, uf) and not (uf and estados == "todos" and len(COMPRIDO[x]) > 1 and any(e != "todos" and uf in e.split() for e, _ in COMPRIDO[x]) and x == "legua"):
                    notas = ["tabela de 1946"] * (x == "legua") + [f"em {estados.replace(' ', ', ')}"] * (not uf and estados != "todos")
                    r.append(f"{dito}: {tamanho(metros)}" + (f" ({', '.join(notas)})" if notas else ""))
            if x == "legua" and (de_sesmaria or not do_estado("RS MA", uf) or not uf):  # nesses dois a da tabela já é a de sesmaria
                r.append(f"{dito}: {tamanho(SESMARIA)} (légua de sesmaria, de 3.000 braças, a dos papéis antigos de terra)")
        elif any(t.split()[0] == x for t, _, _ in TERRA):
            tipo = next((t for t, _, _ in TERRA if " " in t and " ".join(p[i:i + len(t.split())]).replace("alqueires", "alqueire").replace("tarefas", "tarefa").rstrip("s") == liso(t)), None)
            if x == "quadra" and p[i + 1:i + 3] == ["de", "sesmaria"]:
                tipo = "quadra de sesmaria"
            if x == "data" and not tipo or x == "cinquenta" or x in ("linha", "quarta", "litro") and k == i:
                continue  # "data" é dia, "quarta" é parte, "cinquenta" é número
            casos = terra(tipo or x, n, uf)
            r += [f"{dito}: não há {x} registrado para {uf} na tabela"] if not casos else [f"{dito}, {rotulo}: {numero(m2 / 10000)} hectares ({numero(m2)} m²)" for rotulo, m2 in casos]
    if moedas:
        r.append(" + ".join(d for d, _ in moedas) + f": {em_reis(sum(v for _, v in moedas))}, que se lê {por_extenso(sum(v for _, v in moedas))}")
    return r


def soma(valores, total=None):
    lidos = [(v, le_reis(v)) for v in valores]
    ruins = [v for v, n in lidos if n is None]
    if ruins:
        sys.exit(f"Não entendi {', '.join(ruins)}. Escreva como no papel, com o cifrão: 1:200$000, 350$500 ou 80$")
    n = sum(n for _, n in lidos)
    r = [f"{len(lidos)} valores: {em_reis(n)} ({por_extenso(n)})"]
    if total:
        t = le_reis(total)
        if t is None:
            sys.exit(f"Não entendi o total {total}. Escreva como no papel: 1:630$500")
        r.append("Bate com o total do papel." if t == n else f"O papel diz {em_reis(t)}: {'faltam' if t > n else 'sobram'} {em_reis(abs(t - n))}. Pode ser um valor lido errado, um bem que não entrou ou erro de quem somou.")
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("texto", nargs="+", help='uma medida, um valor ou o pedaço do papel. Comece por "soma" para somar valores')
    ap.add_argument("--uf", default="", help="o estado, em duas letras: a medida muda de um para outro")
    ap.add_argument("--total", help="com soma: o total escrito no papel, para conferir")
    o = ap.parse_args(argv)
    uf = o.uf.upper()
    if uf and uf not in UFS:
        sys.exit(f'Não conheço o estado "{o.uf}". Use a sigla: MG, SP, BA')
    if o.texto[0].lower() == "soma":
        if len(o.texto) < 3:
            sys.exit("Diga pelo menos dois valores, entre aspas simples: soma '1:200$000' '350$500'")
        print("\n".join(soma(o.texto[1:], o.total)))
        return
    r = [linha for t in o.texto for linha in le(t, uf)]
    if not r:
        sys.exit("Não achei medida nem valor antigo. Conheço alqueire, tarefa, quadra, quarta, litro, linha, geira, légua, braça, vara, palmo, réis, conto, pataca, cruzado, tostão e vintém.")
    print("\n".join(dict.fromkeys(r)))
    if any("hectares (" in x for x in r) and not uf:
        print("\nDiga o estado com --uf para ver só o que se usava ali.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
