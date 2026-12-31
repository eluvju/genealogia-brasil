#!/usr/bin/env python3
"""É a mesma pessoa? Põe dois registros lado a lado e diz o que bate, o que pesa contra e que papel resolve.

  python3 ferramentas/mesma.py                                 quem tem nome repetido na sua árvore, e se pode ser um só
  python3 ferramentas/mesma.py "Bento Jatobá"                  os que têm o nome dele
  python3 ferramentas/mesma.py "Bento Jatobá" "Bento Jathobá"  duas pessoas da árvore. Serve o nome, o nome e o ano, ou a posição
  python3 ferramentas/mesma.py "Bento Jatobá" "Bento Jatobá; casou 1878 com Rita Curió; pai Simão Jatobá"

O último compara com um papel que você acabou de achar. Escreva o nome e, separado por ponto e vírgula, o que o papel diz:
nasceu 1850 | idade 30 em 1880 | pai NOME | mãe NOME | casou 1875 com NOME | solteiro em 1870 | viúvo de NOME em 1890 |
filho NOME 1880 | morreu 12/05/1910 | em LUGAR | ofício lavrador. Os dois lados podem ser papéis assim, sem árvore nenhuma.

Segue a regra de metodos/02-prova.md: nome igual não basta, e só dois dados raros que combinem apontam para uma pessoa só.
Ele nunca junta ninguém: quem decide é você, com o papel aberto. Gente viva fica de fora. Não muda nenhum arquivo e não
acessa a internet.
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
import buscas  # noqa: E402
import comparar  # noqa: E402
import faltam  # noqa: E402
import gedcom  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402

REGUA = 5  # dois papéis da mesma pessoa costumam errar até isto: metodos/02-prova.md
NOVO = 12  # antes desta idade ninguém casava nem tinha filho
COMUNS = {buscas.som(x) for x in nomes.COMUNS}
# do mais parecido para o menos
VEREDITO = {
    "indica": "TUDO INDICA QUE É A MESMA PESSOA. Falta só ver os papéis",
    "briga": "MUITA COISA BATE, MAS ALGO PESA CONTRA. Não junte antes de resolver",
    "pode": "PODE SER A MESMA. Ainda não dá para dizer",
    "nome": "SÓ O NOME BATE, OU O NOME E O ANO. Isso não junta ninguém",
    "outra": "PARECE OUTRA PESSOA",
    "nao": "SÃO DUAS PESSOAS, se os dados abaixo estiverem certos",
}


# ---------- um registro, venha da árvore ou do que a pessoa digitou ----------

def quando(ev):
    """{de, ate, dia, texto} de uma data. "Cerca de 1850" vai de 1845 a 1855; "antes de 1850" não tem começo."""
    if not comparar.ano(ev):
        return None
    ano, _, _, de, ate = auditar._limites_data(ev)
    dia = ev.get("data") or ""
    return {"ano": ano, "de": de, "ate": ate, "dia": dia if len(dia) == 10 else "", "texto": comparar.data(ev)}


def registro(nome, outros=(), sexo=""):
    return {"nome": nome, "nomes": [nome, *outros], "sexo": sexo, "nasc": None, "morte": None, "pai": [], "mae": [], "conjuges": [],
            "filhos": [], "estado": [], "lugares": [], "oficio": "", "k": None}


def mulher(r):
    """Sem o sexo escrito, vale o fim do primeiro nome. Serve para o texto e para o sobrenome do marido, e não para dizer que são dois."""
    return r["sexo"] == "F" or not r["sexo"] and (nomes.palavras(r["nome"]) or [""])[0].endswith("a")


def fecha(r):
    """As chaves do nome. Mulher que assina o sobrenome do marido não fica com ele: não prova nem derruba."""
    dele = {s for c in r["conjuges"] for n in c["nomes"] for s in comparar.chave(n)[1]} if mulher(r) else set()
    r["chaves"] = [(p, tuple(s for s in s_ if s not in dele)) for p, s_ in map(comparar.chave, r["nomes"])]
    return r


def da_arvore(a, k):
    """O registro de uma pessoa da árvore. Do parente que pode estar vivo não vem nada."""
    x = a.p[k]
    r = registro(x["nome"], x["outros_nomes"], x["sexo"])
    r.update(k=k, nasc=quando(x["nasc"]), morte=quando(x["morte"]), lugares=[e["lugar"] for e in (x["nasc"], x["morte"]) if e and e.get("lugar")])
    for campo in ("pai", "mae"):
        r[campo] = a.p[x[campo]]["nomes"] if x[campo] and x[campo] not in a.vivas else []
    for q in dict.fromkeys(x["conjuges"]):
        if q not in a.vivas:
            r["conjuges"].append({"nomes": a.p[q]["nomes"], "ano": comparar.ano(x["casou"].get(q)), "morte": quando(a.p[q]["morte"])})
            r["lugares"] += filter(None, [(x["casou"].get(q) or {}).get("lugar")])
    r["filhos"] = [{"nomes": a.p[q]["nomes"], "ano": comparar.ano(a.p[q]["nasc"]), "data": quando(a.p[q]["nasc"])} for q in dict.fromkeys(x["filhos"]) if q not in a.vivas]
    return fecha(r)


def digitado(texto):
    """"Bento Jatobá; nasceu 1850; pai Simão Jatobá": o que um papel diz, como a pessoa escreve."""
    nome, *resto = [" ".join(x.split()) for x in texto.split(";")]
    if not nomes.palavras(nome):
        sys.exit("Comece pelo nome: \"Bento Jatobá; nasceu 1850; pai Simão Jatobá\".")
    r = registro(nome)

    def data(t):
        t, _, onde = t.partition(" em ") if re.search(r"\d.* em \D", t) else (t, "", "")  # "nasceu 1850 em Vila do Ipê"
        r["lugares"] += [onde] if onde else []
        t = re.sub(r"^c\.? ?(?=\d{4})", "por volta de ", re.sub(r"^(?:em|no dia|a) ", "", t))
        ano, dia, txt = gedcom.parse_data_ged(gedcom.para_data_ged(texto=t) or "")
        if not ano:
            sys.exit(f"Não entendi a data \"{t}\". Escreva 1850, 12/05/1850, cerca de 1850 ou antes de 1850.")
        return {"ano": ano, "data": dia, "texto": txt}

    def conjuge(nome, ano=None):
        r["conjuges"].append({"nomes": [nome], "ano": ano, "morte": None})
    for parte in filter(None, resto):
        chefe, _, valor = parte.partition(" ")
        chefe, valor = nomes.limpo(chefe).strip(":= "), valor.strip(":= ")
        ano = re.search(r"(?:\b(?:em|(?:(?:cerca|por volta) )?de) )?(?:\b\d{1,2}/\d{1,2}/|\b)(1[4-9]\d\d|20\d\d)\b", valor)
        sem_ano = " ".join((valor[:ano.start()] + valor[ano.end():]).split()) if ano else valor
        ano = int(ano[1]) if ano else None
        if re.match(r"(?:nasc|batiz|batis)", chefe):
            r["nasc"] = quando({**data(valor), "tag": "CHR" if chefe.startswith("bat") else "BIRT"})
        elif re.match(r"(?:morr|falec|obito|morte|enterrad|sepultad)", chefe):
            r["morte"] = quando({**data(valor), "tag": "DEAT"})
        elif chefe == "idade" and ano and re.match(r"\d{1,3}(?:$| )", valor):
            r["nasc"] = r["nasc"] or quando({"ano": ano - int(valor.split()[0]), "data": None, "texto": f"cerca de {ano - int(valor.split()[0])}"})
        elif chefe in ("pai", "mae") and valor:
            r[chefe] = [valor]
        elif re.match(r"(?:cas(?:ou|ada?o?|amento)|solteir|viuv)", chefe):
            com = re.search(r"\b(?:com|de) (.+)", sem_ano)
            estado = "solteiro" if chefe.startswith("solt") else "viúvo" if chefe.startswith("viu") else "casado"
            r["sexo"] = r["sexo"] or {"solteira": "F", "viuva": "F", "casada": "F", "solteiro": "M", "viuvo": "M", "casado": "M"}.get(chefe, "")
            if com and estado != "solteiro":
                conjuge(com[1], ano if re.match(r"casou|casamento", chefe) else None)
            elif re.match(r"casou|casamento", chefe) and ano:
                r["conjuges"].append({"nomes": [], "ano": ano, "morte": None})
            if ano and not re.match(r"casou|casamento", chefe):
                r["estado"].append((ano, estado))
        elif chefe in ("marido", "mulher", "esposa", "esposo", "conjuge") and valor:
            conjuge(sem_ano, ano)
            r["sexo"] = {"marido": "F", "esposo": "F", "mulher": "M", "esposa": "M"}.get(chefe, r["sexo"])
        elif chefe in ("filho", "filha") and sem_ano:
            r["filhos"].append({"nomes": [sem_ano], "ano": ano, "data": {"de": ano, "ate": ano} if ano else None})
        elif chefe in ("em", "lugar", "morava", "natural") and valor:
            r["lugares"].append(re.sub(r"^(?:em|de|n[ao]) ", "", valor))
        elif chefe in ("oficio", "profissao") and valor:
            r["oficio"] = valor
        elif chefe == "sexo" and valor[:1].upper() in "MF" and valor:
            r["sexo"] = valor[0].upper()
        else:
            sys.exit(f"Não entendi \"{parte}\". Comece por: nasceu, idade, pai, mãe, casou, solteiro, viúvo, filho, morreu, em ou ofício. Veja os exemplos com --help.")
    return fecha(r)


def pode_viver(r, hoje):
    """None quando não há ano nenhum. Sem óbito e sem um ano que ponha o nascimento a mais de 110 anos, pode estar viva."""
    if r["morte"]:
        return False
    if r["nasc"] and not r["nasc"]["ate"] and r["nasc"]["ano"] + 200 > hoje:
        return True  # "nasceu depois de 1900" não tem fim
    limites = [r["nasc"]["ate"] or r["nasc"]["ano"]] if r["nasc"] else [c["ano"] - NOVO for c in r["conjuges"] + r["filhos"] if c["ano"]] + [a for a, _ in r["estado"]]
    return min(limites) > hoje - nomes.VIVO if limites else None


# ---------- a comparação ----------

def raros(chaves_a, chaves_b):
    """Os dois nomes têm em comum um sobrenome que pouca gente tem, ou dois sobrenomes?"""
    juntos = [set(x) & set(y) for p, x in chaves_a for q, y in chaves_b if set(p) & set(q)]
    return any(j - COMUNS or len(j) > 1 for j in juntos)


def parente(a, b, ela=False):
    """O pai, a mãe ou o cônjuge de um e de outro: "igual", "metade" (não prova nem derruba) ou "outro"."""
    x, y = [comparar.chave(n) for n in a], [comparar.chave(n) for n in b]
    n = comparar.bate(x, y)
    if n == 3 or n == 2 and raros(x, y):
        return "igual"
    if n or ela and any(set(p) & set(q) for p, _ in x for q, _ in y):  # Rita Curió, casada, vira Rita Jatobá ou Rita de Jesus
        return "metade"
    return "outro"


def distancia(p, q):
    """Quantos anos, no mínimo, separam duas datas. 0 quando uma cabe na outra."""
    return max(0, *(x["de"] - y["ate"] for x, y in ((p, q), (q, p)) if x["de"] is not None and y["ate"] is not None), 0)


def anos_de_vida(r):
    """[(ano, o que fez vivo)] do registro."""
    return [(c["ano"], "casou" + (f" com {c['nomes'][0]}" if c["nomes"] else "")) for c in r["conjuges"] if c["ano"]] + [(a, f"era {flexao(e, r)}") for a, e in r["estado"]]


def flexao(estado, r):
    return estado[:-1] + "a" if mulher(r) else estado


def sufixo(r):
    return next((p for n in r["nomes"] for p in nomes.palavras(n)[-1:] if p in gedcom.SUFIXOS_NOME), "")


def compara(a, b, arvore=None, repetido=0):
    """{veredito, sim, nao, irmaos}. sim: [(peso, texto)], com 1 para dado raro. nao: [(força, texto)], com 3 para a conta que não fecha e 4 para o que não pode ser."""
    sim, nao = [], []
    lado = {id(a): "A", id(b): "B"}
    n = comparar.bate(a["chaves"], b["chaves"])
    if not n and a["sexo"] == b["sexo"] == "F" and any(p[0] == q[0] for p, _ in a["chaves"] for q, _ in b["chaves"] if p and q):
        nao.append((1, "o sobrenome é outro. Em mulher isso acontece: solteira, casada, ou só o nome de devoção"))
    elif not n:
        nao.append((2, "os nomes não combinam"))
    elif n > 1:
        raro = raros(a["chaves"], b["chaves"])
        cabe = any(set(x) <= set(y) or set(y) <= set(x) for p, x in a["chaves"] for q, y in b["chaves"] if set(p) & set(q))
        if not cabe:  # Bento Ipê Jatobá e Bento Cedro Jatobá
            sim.append((.5, "o nome, em parte"))
            nao.append((1, "cada um tem um sobrenome que o outro não tem. O escrivão variava, e também podem ser dois"))
        elif raro and repetido < 3:
            sim.append((1, "o nome, com sobrenome pouco comum. Era comum naquele lugar? Então vale menos"))
        else:
            sim.append((0, f"o nome, mas há {repetido} com ele nesta árvore" if raro else "o nome, que muita gente tinha"))
    else:
        sim.append((0, "só o primeiro nome: um dos dois está sem sobrenome"))
    if a["sexo"] and b["sexo"] and a["sexo"] != b["sexo"]:
        nao.append((4, "um é homem e o outro é mulher"))
    if sufixo(a) != sufixo(b):
        nao.append((1, f"só um dos dois assina \"{(sufixo(a) or sufixo(b)).capitalize()}\": pode ser pai e filho, ou tio e sobrinho"))

    # os pais
    pais = {c: parente(a[c], b[c], c == "mae") for c in ("pai", "mae") if a[c] and b[c]}
    chama = {"pai": "o pai", "mae": "a mãe"}
    mesmos_pais = list(pais.values()) == ["igual", "igual"]
    if mesmos_pais:
        raro = any(raros([comparar.chave(x) for x in a[c]], [comparar.chave(x) for x in b[c]]) for c in pais)
        sim.append((1 if raro else .5, f"os pais: {a['pai'][0]} e {a['mae'][0]}" + ("" if raro else ", dois nomes comuns")))
    for c, r in pais.items():
        if r == "igual" and not mesmos_pais:
            sim.append((.5, f"{chama[c]}: {a[c][0]}"))
        elif r == "metade":
            sim.append((0, f"{chama[c]}, em parte: {a[c][0]} (A) e {b[c][0]} (B)"))
        elif r == "outro" and nomes.palavras(a[c][0])[:1] == nomes.palavras(b[c][0])[:1]:
            nao.append((1, f"{chama[c]} tem o mesmo primeiro nome e outro sobrenome: {a[c][0]} (A) e {b[c][0]} (B). O escrivão variava, e também podem ser dois"))
        elif r == "outro":
            nao.append((2, f"{chama[c]} é outr{'o' if c == 'pai' else 'a'}: {a[c][0]} (A) e {b[c][0]} (B)"))

    # o nascimento e a morte
    longe = distancia(a["nasc"], b["nasc"]) if a["nasc"] and b["nasc"] else None
    if longe is not None:
        datas = f"{a['nasc']['texto']} (A) e {b['nasc']['texto']} (B)"
        if a["nasc"]["dia"] and a["nasc"]["dia"] == b["nasc"]["dia"]:
            sim.append((1, f"o dia do nascimento: {a['nasc']['dia']}"))
        elif longe <= 1:
            sim.append((.5, f"o nascimento: {datas}"))
        elif longe <= REGUA:
            sim.append((0, f"o nascimento, por perto: {datas}. Até uns {REGUA} anos não descarta"))
        else:
            nao.append((1, f"{longe} anos entre os nascimentos: {datas}. A idade no óbito e no casamento erra muito: veja de que papel saiu cada data"))
    if a["morte"] and b["morte"]:
        d, datas = distancia(a["morte"], b["morte"]), f"{a['morte']['texto']} (A) e {b['morte']['texto']} (B)"
        if a["morte"]["dia"] and a["morte"]["dia"] == b["morte"]["dia"]:
            sim.append((1, f"o dia da morte: {a['morte']['dia']}"))
        elif not d:
            sim.append((.5, f"a morte: {datas}"))
        else:
            nao.append((2 if d > 1 else 1, f"duas mortes: {datas}"))

    # quem casou com quem
    pares = [(x, y, parente(x["nomes"], y["nomes"], True)) for x in a["conjuges"] for y in b["conjuges"] if x["nomes"] and y["nomes"]]
    mesmo = next((x for x, y, r in pares if r == "igual"), None)
    if mesmo:
        raro = any(r == "igual" and raros([comparar.chave(z) for z in x["nomes"]], [comparar.chave(z) for z in y["nomes"]]) for x, y, r in pares)
        sim.append((1 if raro else .5, f"o cônjuge: {mesmo['nomes'][0]}" + ("" if raro else ", um nome comum")))
    elif pares:
        x, y, r = next((p for p in pares if p[2] == "metade"), pares[0])
        if r == "metade":
            sim.append((0, f"o cônjuge, em parte: {x['nomes'][0]} (A) e {y['nomes'][0]} (B)"))
        else:
            nao.append((1, f"o cônjuge é outro: {x['nomes'][0]} (A) e {y['nomes'][0]} (B). Pode ser um segundo casamento"))
    comuns = [x["nomes"][0] for x in a["filhos"] if any(parente(x["nomes"], y["nomes"]) == "igual" and (not x["data"] or not y["data"] or distancia(x["data"], y["data"]) <= REGUA) for y in b["filhos"])]
    comuns = list({comparar.chave(n): n for n in comuns}.values())  # o mesmo filho escrito duas vezes conta uma
    if comuns:
        sim.append((1 if len(comuns) > 1 else .5, f"{'os filhos' if len(comuns) > 1 else 'um filho'}: {', '.join(comuns[:4])}"))

    # a linha do tempo de um tem que caber na do outro
    for x, y in ((a, b), (b, a)):
        X, Y = lado[id(x)], lado[id(y)]
        fim = x["morte"] and x["morte"]["ate"]
        if fim:
            if y["nasc"] and y["nasc"]["de"] is not None and y["nasc"]["de"] > fim:
                nao.append((3, f"{X} morreu em {fim}, antes de {Y} nascer ({y['nasc']['texto']})"))
            depois = [(ano, f) for ano, f in anos_de_vida(y) if ano > fim] + [(f["ano"], f"teve {f['nomes'][0]}") for f in y["filhos"] if f["ano"] and f["ano"] > fim + (y["sexo"] != "F")]
            if depois:
                nao.append((3, f"{X} morreu em {fim}, e {Y} {min(depois)[1]} em {min(depois)[0]}"))
        nasc = x["nasc"]
        if nasc and nasc["de"] is not None:
            cedo = [(c["ano"], "casou") for c in y["conjuges"] if c["ano"] and c["ano"] - nasc["de"] < NOVO] + [(f["ano"], f"teve {f['nomes'][0]}") for f in y["filhos"] if f["ano"] and f["ano"] - nasc["de"] < NOVO]
            if cedo:
                ano, f = min(cedo)
                idade = ano - nasc["de"]
                nao.append((3, f"{Y} {f} em {ano}, " + (f"quando {X} tinha no máximo {idade} ano{'s' * (idade != 1)}" if idade >= 0 else f"antes de {X} nascer ({nasc['texto']})")))
        if nasc and nasc["ate"] is not None and x["sexo"] == "F":
            tarde = max((f["ano"] for f in y["filhos"] if f["ano"]), default=0)
            if tarde - nasc["ate"] > 55:
                nao.append((3, f"{Y} teve filho em {tarde}, quando {X} tinha pelo menos {tarde - nasc['ate']} anos"))
        soltos = [ano for ano, e in y["estado"] if e == "solteiro"]
        casados = [(ano, f) for ano, f in anos_de_vida(x) if "solteir" not in f]
        if soltos and casados and max(soltos) > min(casados)[0]:
            nao.append((3, f"{X} {min(casados)[1]} em {min(casados)[0]}, e {Y} ainda era {flexao('solteiro', y)} em {max(soltos)}"))
        if not mesmo:
            for c in x["conjuges"]:
                outro = next((d for d in y["conjuges"] if c["ano"] and d["ano"] and c["nomes"] and d["nomes"] and c["morte"] and c["morte"]["de"] and c["ano"] < d["ano"] < c["morte"]["de"] and parente(c["nomes"], d["nomes"], True) == "outro"), None)
                if outro:
                    nao.append((2, f"{Y} casou com {outro['nomes'][0]} em {outro['ano']}, e {c['nomes'][0]}, com quem {X} casou, só morreu em {c['morte']['ano']}"))
    if arvore and a["k"] and b["k"]:
        for x, y in ((a, b), (b, a)):
            p = arvore.p[x["k"]]
            if y["k"] in (p["pai"], p["mae"]):
                nao.append((4, f"na árvore, {lado[id(y)]} é {'pai' if y['k'] == p['pai'] else 'mãe'} de {lado[id(x)]}"))

    onde = next(((x, y) for x in a["lugares"] for y in b["lugares"] if nomes.limpo(x.split(",")[0]) == nomes.limpo(y.split(",")[0]) != ""), None)
    if onde:
        sim.append((.25, f"o lugar: {onde[0]}"))
    if a["oficio"] and nomes.limpo(a["oficio"]) == nomes.limpo(b["oficio"]):
        sim.append((.25, f"o ofício: {a['oficio']}"))

    raro, forca = sum(p == 1 for p, _ in sim), max((f for f, _ in nao), default=0)
    # morria um filho, e o seguinte ganhava o nome: os pais só contam se a data, o cônjuge ou um filho também combinar
    aprox = any(x["nasc"] and x["nasc"]["de"] != x["nasc"]["ate"] for x in (a, b))  # "uns 30 anos" cabe em mais de um irmão
    irmaos = mesmos_pais and not mesmo and not comuns and (longe is None or longe > 0 or aprox) and not any("o dia" in t for _, t in sim)
    if irmaos:
        nao.append((max(1, 2 * bool(longe and longe > 1)), "com os mesmos pais, podem ser dois irmãos: morria um filho, e o seguinte ganhava o nome dele"))
        forca = max(forca, nao[-1][0])
    if forca == 4 or forca == 3 and (raro < 2 or irmaos):
        v = "nao"
    elif raro > 1:  # mesmos pais e mesmo cônjuge, e a conta não fecha? A data errada é mais provável que duas pessoas
        v = "briga" if forca else "indica"
    elif forca == 2:
        v = "outra"
    else:
        v = "pode" if any(p and not t.startswith(("o nome", "o nascimento")) for p, t in sim) else "nome"
    return {"veredito": v, "sim": sorted(sim, key=lambda x: -x[0]), "nao": sorted(nao, key=lambda x: -x[0]), "irmaos": irmaos, "pares": pares, "mesmo": mesmo, "pais": pais, "longe": longe}


# ---------- o papel que resolve ----------

def papeis(a, b, c):
    """Os papéis que tiram a dúvida, do que mais ajuda para o que menos ajuda."""
    r = []

    def por_volta(x):
        return f", de {x['nasc']['texto']}" if x["nasc"] else ""
    if c["irmaos"] and c["longe"]:
        velho, novo = sorted((a, b), key=lambda x: x["nasc"]["ano"])
        L = "A" if velho is a else "B"
        if not velho["morte"]:
            r.append(f"O óbito de criança de {velho['nome']} ({L}), de {velho['nasc']['ano']} a {novo['nasc']['ano']}. Se existir, são dois irmãos.")
    outros = [(x, y) for x, y, s in c["pares"] if s != "igual"]
    if outros and not c["mesmo"]:
        x, y = outros[0]
        if x["ano"] and y["ano"] and x["ano"] != y["ano"]:
            antes, depois = sorted((x, y), key=lambda z: z["ano"])
            r.append(f"O casamento com {depois['nomes'][0]}, de {depois['ano']}. Se diz \"{flexao('viúvo', a)} de {antes['nomes'][0]}\", é uma pessoa só. Se diz \"{flexao('solteiro', a)}\", são duas.")
        else:
            r.append(f"Os casamentos com {x['nomes'][0]} e com {y['nomes'][0]}. O segundo deve dizer de quem a pessoa enviuvou, e os dois costumam dizer os pais.")
    for x, L in ((a, "A"), (b, "B")):
        falta = [t for k, t in (("pai", "o pai"), ("mae", "a mãe")) if not x[k]]
        if falta:
            par = next((z for z in x["conjuges"] if z["nomes"]), None)
            qual = f"O casamento de {x['nome']} com {par['nomes'][0]} ({L}){', de ' + str(par['ano']) if par['ano'] else ''}" if par else f"O batismo ou o registro de nascimento de {x['nome']} ({L}){por_volta(x)}"
            r.append(f"{qual}. Costuma dizer {' e '.join(falta)}, que aqui {'falta' if len(falta) == 1 else 'faltam'}.")
    if "outro" in c["pais"].values():
        r.append("O registro de um irmão de cada um. O escrivão erra o nome dos pais, e o irmão mostra se o erro foi esse.")
    for x, y, L in ((a, b, "A"), (b, a, "B")):
        if y["conjuges"] and not x["conjuges"]:
            r.append(f"O óbito de {x['nome']} ({L}){', de ' + x['morte']['texto'] if x['morte'] else ''}. Costuma dizer com quem casou e os filhos que deixou.")
    if a["morte"] and b["morte"] and distancia(a["morte"], b["morte"]):
        r.append("Os dois óbitos, na imagem. A idade, o cônjuge e os filhos dizem se é de um só.")
    if c["longe"] and c["longe"] > REGUA:
        r.append("O batismo de cada um. Vale a data do papel feito mais perto do nascimento.")
    return list(dict.fromkeys(r))[:3] or ["A imagem dos papéis de cada um. Confira na margem com quem casou, e compare padrinhos, testemunhas e assinatura."]


# ---------- o que a pessoa lê ----------

def apresenta(r):
    n, m = (r[x] and r[x]["texto"] for x in ("nasc", "morte"))
    return r["nome"] + (f" ({n or '?'} a {m or '?'})" if n or m else "") + (f" [{codigo(r['k'])}]" if r["k"] else "")


def codigo(k):
    """@I12@ é a posição 12. Irmão não tem posição, e fica com o código do arquivo."""
    k = k.strip("@")
    return k[1:] if re.fullmatch(r"I\d+", k) else k


def linha_do_tempo(a, b):
    r = []
    for x, L in ((a, "A"), (b, "B")):
        for campo, verbo in (("nasc", "nasce"), ("morte", "morre")):
            if x[campo]:
                r.append((x[campo]["ano"], campo == "morte", L, f"{verbo}: {x[campo]['texto']}" if x[campo]["texto"] != str(x[campo]["ano"]) else verbo))
        r += [(ano, False, L, re.sub("^casou", "casa", f)) for ano, f in anos_de_vida(x)]
        r += [(f["ano"], False, L, f"nasce {f['nomes'][0]}, da prole") for f in x["filhos"] if f["ano"]]
    return [f"  {ano}  {L}  {t}" for ano, _, L, t in sorted(r)]


def mostra(a, b, c):
    r = [f"A: {apresenta(a)}", f"B: {apresenta(b)}", "", VEREDITO[c["veredito"]] + ".", ""]
    for titulo, itens in (("O QUE BATE", [("[raro] " if p == 1 else "") + t for p, t in c["sim"]]), ("O QUE PESA CONTRA", [("[não fecha] " if f > 2 else "") + t for f, t in c["nao"]] or ["nada, no que está escrito aqui"])):
        r += [titulo, *(f"  {t}" for t in itens), ""] if itens else []
    r += ["O PAPEL QUE RESOLVE", *(f"  {n}. {t}" for n, t in enumerate(papeis(a, b, c), 1)), ""]
    tempo = linha_do_tempo(a, b)
    if len(tempo) > 1:
        r += ["A VIDA DOS DOIS, EM ORDEM", *tempo, ""]
    return [*r, "A conta usa só o que está escrito, e escrito errado dá conta errada. Nada foi juntado: abra a imagem dos papéis antes de decidir."]


def ja_decididos(dados):
    """Os pares que a família já disse que são duas pessoas, em "pessoas_distintas", no familia.json."""
    if not Path(dados).is_dir():
        return set()
    pares = [[q for q in monta.lista(par) if isinstance(q, int)] for par in monta.lista(monta.le(Path(dados), "familia.json", None, []).get("pessoas_distintas"))]
    return {frozenset((f"@I{x}@", f"@I{y}@")) for par in pares for x in par for y in par if x != y}


def repetidos(arvore, so=None):
    """[(a, b, comparação)] de quem tem o mesmo nome, e quantos pares não podem ser a mesma pessoa."""
    grupos, vistos, fichas, r, fora, decididos = {}, set(), {}, [], 0, ja_decididos(arvore.caminho)
    for k in arvore.mortos():
        fichas[k] = da_arvore(arvore, k)
        for prenomes, sobrenomes in fichas[k]["chaves"]:
            for s in sobrenomes:
                for p in prenomes:
                    grupos.setdefault((p, s), []).append(k)
    for g in grupos.values():
        g = list(dict.fromkeys(g))
        for n, x in enumerate(g):
            for y in g[n + 1:]:
                if (x, y) in vistos or so is not None and x not in so and y not in so:
                    continue
                vistos.add((x, y))
                a, b = fichas[x], fichas[y]
                if comparar.bate(a["chaves"], b["chaves"]) < 2 or frozenset((x, y)) in decididos:
                    continue
                c = compara(a, b, arvore, len(g))
                if c["veredito"] == "nao":
                    fora += 1
                else:
                    r.append((a, b, c))
    ordem = list(VEREDITO)
    return sorted(r, key=lambda t: (ordem.index(t[2]["veredito"]), -sum(p for p, _ in t[2]["sim"]))), fora


def lista(titulo, achados, fora, quantos, dados=""):
    r = [f"{titulo}: nomes que se repetem", ""]
    for a, b, c in achados[:quantos]:
        r += [f"  {apresenta(a)}", f"  {apresenta(b)}", f"     {VEREDITO[c['veredito']]}."]
        bate = [t.split(". ")[0] for p, t in c["sim"] if p and not t.startswith("o nome,")]
        r += [f"     Bate: {'; '.join(bate[:3])}"] if bate else []
        r += [f"     Contra: {c['nao'][0][1].split('. ')[0]}"] if c["nao"] else []
        r += [f"     Compare: python3 ferramentas/mesma.py {codigo(a['k'])} {codigo(b['k'])}{dados}", ""]
    if len(achados) > quantos:
        r += [f"  e mais {len(achados) - quantos}. Para ver: --quantos {len(achados)}", ""]
    if not achados:
        r += ["  Ninguém que possa ser a mesma pessoa em dois lugares.", ""]
    elif any(re.fullmatch(r"@I\d+@", x["k"]) for t in achados[:quantos] for x in t[:2]):
        r += ["Já viu que são duas pessoas? Ponha o par em \"pessoas_distintas\", no familia.json, e ele sai desta lista.", ""]
    if fora:
        r.append(f"Mais {fora} {'par tem' if fora == 1 else 'pares têm'} o nome parecido, mas as datas ou o parentesco dizem que são pessoas diferentes.")
    return [*r, "Isto é pista: nada foi juntado. Antes de decidir, abra a imagem dos papéis dos dois."]


def procura(arvore, pedido):
    """As pessoas mortas que atendem ao pedido: a posição, o nome, ou o nome e o ano."""
    k = pedido.strip("@")
    ficha = next((q for q in (f"@{k}@", f"@I{k}@") if q in arvore.p), None)
    if ficha:
        return [ficha] if ficha not in arvore.vivas else []
    ano = re.search(r"[ ,(]+(\d{4})\)?$", pedido)
    nome = pedido[:ano.start()] if ano else pedido
    if not nomes.palavras(nome):
        return []
    todos = [k for k in arvore.mortos() if faltam.tem_nome([nome], " ".join(arvore.p[k]["nomes"]))]
    if ano:
        return [k for k in todos if any(comparar.ano(arvore.p[k][e]) == int(ano[1]) for e in ("nasc", "morte"))]
    return [k for k in todos if any(nomes.limpo(n) == nomes.limpo(nome) for n in arvore.p[k]["nomes"])] or todos


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quem", nargs="*", help="nenhum, um ou dois: nome, posição ou \"nome; o que o papel diz\"")
    ap.add_argument("--dados", type=Path, help="pasta com pessoas.json, arquivo .ged ou nomes.csv (o normal é a sua árvore)")
    ap.add_argument("--quantos", type=int, default=10, help="quantos pares mostrar na lista (10)")
    o = ap.parse_args(argv)
    hoje = hoje or datetime.date.today().year
    if len(o.quem) > 2:
        ap.error("são no máximo duas pessoas. O nome tem espaço? Ponha entre aspas.")
    papel = [";" in q for q in o.quem]
    arvore = None
    if not o.quem or not all(papel):
        dados = o.dados or (comparar.DADOS if (comparar.DADOS / "pessoas.json").is_file() else nomes.LISTA)
        if not dados.exists():
            sys.exit(f"Não achei {o.dados or 'a sua árvore, em minha-familia/'}. Sem árvore, compare dois papéis: veja os exemplos com --help.")
        arvore = comparar.Arvore(dados, hoje)
    achados = []
    for q, solto in zip(o.quem, papel):
        if solto:
            r = digitado(q)
            vive = pode_viver(r, hoje)
            if vive is not False:
                sys.exit(f"{r['nome']}: " + ("pode estar viva, e gente viva não se pesquisa. Já morreu? Ponha o ano: \"morreu 1990\"." if vive else "falta um ano (nasceu, casou ou morreu). Sem ele não dá para saber se a pessoa está viva, nem comparar."))
            r["filhos"] = [f for f in r["filhos"] if not f["ano"] or f["ano"] <= hoje - nomes.VIVO]
            achados.append([r])
        else:
            ks = procura(arvore, q)
            if not ks:
                sys.exit(f"\"{q}\" não está entre as pessoas que já morreram desta árvore. É de um papel? Escreva o que ele diz: \"{q}; casou 1875 com NOME\".")
            achados.append(ks)
    if len(o.quem) < 2:
        if papel == [True]:
            sys.exit("Falta com quem comparar: ponha antes o nome de alguém da árvore, ou outro papel.")
        so = set(achados[0]) if achados else None
        print("\n".join(lista(o.quem[0] if o.quem else "Na árvore", *repetidos(arvore, so), max(o.quantos, 1), f" --dados \"{o.dados.as_posix()}\"" if o.dados else "")))
        return
    if achados[0] == achados[1] and len(achados[0]) == 2 and not any(papel):  # os dois têm o mesmo nome, e só há eles
        achados = [achados[0][:1], achados[0][1:]]
    for q, ks in zip(o.quem, achados):
        if len(ks) > 1:
            sys.exit("\n".join([f"Há {len(ks)} pessoas para \"{q}\". Use o que está entre colchetes:", *(f"  {apresenta(da_arvore(arvore, k))}" for k in ks[:20])]))
    a, b = (x[0] if isinstance(x[0], dict) else da_arvore(arvore, x[0]) for x in achados)
    if a["k"] and a["k"] == b["k"]:
        sys.exit(f"Os dois são a mesma ficha da árvore: {apresenta(a)}.")
    print("\n".join(mostra(a, b, compara(a, b, arvore))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
