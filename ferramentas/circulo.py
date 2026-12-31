#!/usr/bin/env python3
"""O círculo da família: quem aparece sempre por perto nos papéis e ainda não tem lugar na árvore.

Padrinho e testemunha que se repetem costumam ser tios ou cunhados (caminhos 13 e 86 de metodos/01-caminhos.md). O script
junta os padrinhos, as testemunhas e os vizinhos de todos os papéis guardados, também os que só estão na transcrição, e
mostra três grupos: quem tem sobrenome da família e não está nela, quem volta em mais de um papel, e o sobrenome de fora
que se repete com nomes diferentes.

  python3 ferramentas/circulo.py                          o círculo da família inteira
  python3 ferramentas/circulo.py --pessoa "Bento Jatobá"  só os papéis em que uma pessoa aparece
  python3 ferramentas/circulo.py --dados exemplo/arvore/dados

Lê minha-familia/arvore/dados/, arquivos.csv e nomes.csv. Não muda nenhum arquivo e não acessa a internet. Quem só aparece em
papel de menos de 110 anos fica de fora, porque pode estar vivo. É pista de onde procurar, e não prova de parentesco.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import arquivos  # noqa: E402
import faltam  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402
import provas  # noqa: E402

CASA = AQUI.parent / "minha-familia"
VIDA = 60  # o mesmo nome em papéis mais distantes que isto deve ser de duas pessoas
# Estes voltam em todo papel do lugar por causa do ofício
OFICIO = re.compile(r"\b(?:escriv|tabeli|vigari|paroc|coadjutor|celebrante|juiz|oficial|medic|delegad|notari|redator|padre\b|capelao)")
# O papel nem sempre foi anotado em "papeis": estas palavras abrem a lista de nomes na transcrição
CHAMA = re.compile(r"(?<!\w)(padrinhos?|madrinhas?|test[ei]munhas?|declarantes?|test\.[ae]s)(?!\w)", re.I)
NOME = re.compile(r"[^\W\d_][\w'’ºª-]*\.?[a-zºª]{0,3}", re.U)
# Nome com maiúscula que não é de gente
COISA = set("nossa senhora santo santa sao cartorio igreja matriz capela capella freguesia villa vila cidade rua fazenda sitio engenho comarca termo estado provincia brasil republica "
            "deus aos eu para foram foi sendo assento lugar bairro distrito arraial paroquia parochia janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split())
LUGAR = {"em", "na", "no", "nas", "nos", "desta", "deste", "dessa", "desse", "natural", "naturais"}
ACABA = {"que", "constar", "lavrei", "assinei", "assignei", "mandei", "fiz"}
PARENTE = re.compile(r"^(?:ti[oa]s?|av[oó]s?|irma[os]?|irmaos|prim[oa]s?|cunhad[oa]s?|sobrinh[oa]s?|genro|nora|sogr[oa]s?|compadre|comadre)$")

DEPOIS = re.compile(r"\s*(?:[,.;]|e\b|d[aeo]\b|$)")
DA_CASA = re.compile(r"mulher|viuv|companheir|afilhad|escrav|senhor")  # o papel já diz o que é


# ---------- os nomes que só estão no texto ----------

def do_texto(texto):
    """[(nome, papel, parentesco dito)] dos padrinhos, testemunhas e declarantes de uma transcrição."""
    r = []
    for m in CHAMA.finditer(texto):
        chamado = re.sub(r"^test.*", "testemunha", nomes.limpo(m[1]).rstrip("s"))
        nome, dito, fim, antes, ja = [], "", m.end(), "", len(r)

        def guarda():
            if len(nomes.palavras(" ".join(nome))) > 1:
                r.append((" ".join(nome), chamado, dito))
        for t in NOME.finditer(texto, m.end()):
            p, meio, w = t[0], texto[fim:t.start()], nomes.limpo(t[0]).strip(".")
            grande = p[0].isupper() or re.match(r"d['’][^\W\d_a-zà-ÿ]", p)  # "d'Almeida"
            curta = p.endswith(".") and len(w) <= 4 or "." in p[:-1]  # "Ant.", "M.el": abreviação, e não fim de frase
            if re.search(r"[;:]|\.\s", meio) and (nome or len(r) > ja) or t.start() - fim > 12 or w in ACABA or CHAMA.fullmatch(p):
                break
            separa = "," in meio or "\n" in meio or w == "e"
            if separa or not grande and w not in nomes.PARTICULAS:
                guarda()
                dito = "" if separa and nome else dito
                nome, antes = [], "" if separa else antes  # "natural de Ouro Preto, e Pedro": o "de" era do lugar
                if PARENTE.match(w) and "," in meio and len(r) > ja and DEPOIS.match(texto, t.end()):  # "Raul Cedro, primo, e"
                    r[-1] = (*r[-1][:2], w)
                elif PARENTE.match(w):  # "sua tia Maria"
                    dito = w
            if grande:
                if nome or antes not in LUGAR | nomes.PARTICULAS and w not in COISA:
                    nome.append(p if curta else p.rstrip("."))
            elif nome and w in nomes.PARTICULAS:
                nome.append(p)
            if w not in ("e",):
                antes = w if not grande or nome else antes
            fim = t.end()
            if p.endswith(".") and not curta:
                break
        guarda()
    return [(re.sub(r"(?: (?:d[aeo]s?|di|von|van))+$", "", n), c, d) for n, c, d in r]


# ---------- quem está em cada papel ----------

def chave(nome):
    """O primeiro e o último nome, pelo som: Honorio Páo-Brasil e Honório Pau-Brasil são um só."""
    s = faltam.sons(" ".join(nomes.palavras(nome)))
    return (s[0], s[-1]) if len(s) > 1 else None


def partes(nome):
    return frozenset(faltam.sons(" ".join(nomes.palavras(nome))))


def cabe(a, b):
    """"Honório Pau-Brasil" e "Honório da Costa Pau-Brasil" podem ser um só. Com sobrenomes do meio diferentes, são dois."""
    return a <= b or b <= a


def sobrenome(nome):
    p = nomes.palavras(nome)
    while len(p) > 2 and p[-1] in ("filho", "filha", "neto", "junior", "sobrinho", "segundo"):
        p.pop()
    return p[-1] if len(p) > 1 else ""


def raro(s):
    return len(s) > 2 and s not in nomes.COMUNS and s not in nomes.GRUPO


def conhecidos(pasta, lista, hoje=None):
    """{chave: [nomes]} de quem já tem lugar na família, dos irmãos aos descartados, e os sobrenomes dos antepassados."""
    gente, dela, casa = monta.le(Path(pasta), "pessoas.json", "pessoas", []), {}, set()

    def guarda(varios):
        for n in varios:
            dela.setdefault(chave(str(n)), []).append(partes(str(n)))

    def anota(x):
        if isinstance(x, dict):
            guarda(n for n in (x.get("nome"), *monta.lista(x.get("outros_nomes"))) if n)
            for k in ("irmaos", "pares", "filhos", "irmaos_e_filhos", "conjuge", "outro_lado"):
                for y in monta.lista(x.get(k)):
                    anota(y)
    for x in monta.lista(gente.get("pessoas")) + monta.lista(gente.get("descartados")):
        anota(x)
    for x in monta.lista(gente.get("pessoas")):
        if isinstance(x, dict) and x.get("nome") and x.get("nivel") != "pista":
            casa.add(sobrenome(str(x["nome"])))
    for quais in monta.quem_vive(pasta, hoje):  # e os de parentes.json e anotados.json
        guarda(quais)
    for x in lista:
        if nomes.limpo(x["tipo"]) != "ligado":  # os da família e os que já se viu que não são
            guarda([x["nome"], *nomes.partes(x["outras_formas"])])
    return dela, {faltam.sons(s)[0] for s in casa if raro(s) and faltam.sons(s)}


def presencas(prov, indice, dela):
    """[{nome, papel, dito, ano, lugar, titulo, gente, de}] de quem não tem lugar na árvore."""
    a, r = prov.a, []

    def anota(nome, papel, dito, d):
        k, p = chave(nome), partes(nome)
        if k and not any(cabe(p, q) for q in dela.get(k, ())) and not provas.SEM_NOME.search(nomes.limpo(nome)) and not OFICIO.search(nomes.limpo(papel)) and not any(x["chave"] == k and x["de"] == d["de"] and cabe(p, x["partes"]) for x in r):
            r.append({"nome": nome, "chave": k, "partes": p, "papel": papel, "dito": dito, **d})
    for d in a.docs:
        donos = provas.donos(d)
        do_papel = {"ano": monta.ano_de(d.get("ano")), "titulo": prov.titulo(d), "de": id(d), "lugar": a.lugar(d.get("lugar")) or {"nome": "", "regiao": ""}, "gente": {x["quem"] for x in d["papeis"] if x["quem"]},
                    "fato": next((f for f, rx in provas.FATOS if re.search(rx, nomes.limpo(str(d.get("tipo") or "")))), ""), "donos": {chave(n) for x in donos for n in prov.nomes(x)} - {None}}
        oficiais = {chave(x["nome"]) for x in d["papeis"] if OFICIO.search(nomes.limpo(x["papel"]))}
        for x in d["papeis"]:
            papel = re.sub(r"^[oa]s? ", "", nomes.limpo(x["papel"]))
            if not x["quem"] and x["nome"] and x["classe"] in ("outro", "") and not DA_CASA.match(papel):
                anota(x["nome"], x["papel"] or "citado", next((w for w in re.findall(r"\w+", papel) if PARENTE.match(w)), ""), do_papel)
        for nome, papel, dito in do_texto(str(d.get("transcricao") or "")):
            if chave(nome) not in oficiais:
                anota(nome, papel, dito, do_papel)
    for x in indice:  # em arquivos.csv, os primeiros nomes são os donos do papel
        gente = nomes.partes(x["pessoas"])
        fato = next((f for f, rx in provas.FATOS if re.search(rx, nomes.limpo(x["tipo"]))), "")
        n = 2 if fato == "casamento" else 1
        donos, ano = {chave(y) for y in gente[:n]} - {None}, nomes.ano_de(x["ano"])
        igual = next((y["de"] for y in r if fato and y["fato"] == fato and y["donos"] & donos and (not ano or not y["ano"] or abs(ano - y["ano"]) <= 2)), x["arquivo"])  # o mesmo papel, já ligado na árvore
        for nome in gente[n:]:
            anota(nome, "citado no índice de papéis", "", {"ano": ano, "titulo": prov.sem_vivo(x["resumo"] or x["arquivo"]), "de": igual, "lugar": {"nome": x["lugar"], "regiao": ""}, "gente": {q for q in a.p if faltam.tem_nome(a.nomes(q), x["pessoas"])}, "fato": fato, "donos": donos})
    return r


def junta(lista):
    """As presenças da mesma pessoa: o nome soa igual, e os papéis cabem em uma vida."""
    grupos = []
    for x in sorted(lista, key=lambda x: x["ano"] or 9999):
        g = next((g for g in grupos if g[0]["chave"] == x["chave"] and all(cabe(x["partes"], y["partes"]) for y in g) and (not x["ano"] or not g[0]["ano"] or x["ano"] - g[0]["ano"] <= VIDA)), None)
        if g:
            g.append(x)
        else:
            grupos.append([x])
    return grupos


def pode_viver(g, hoje):
    """Sem nenhum papel de mais de 110 anos, a pessoa pode estar viva. Sem ano, também."""
    return not any(x["ano"] and x["ano"] <= hoje - nomes.VIVO for x in g)


def circulo(prov, pasta, indice=(), lista=(), so=None):
    """{da_casa, repetem, sobrenomes, vivos}: os três grupos, do mais forte para o mais fraco, e quantos ficaram de fora."""
    hoje, (dela, casa) = prov.a.hoje, conhecidos(pasta, lista, prov.a.hoje)
    todas = [x for x in presencas(prov, indice, dela) if so is None or x["gente"] & so]
    grupos = junta(todas)
    vivos = sum(pode_viver(g, hoje) for g in grupos)
    grupos = [g for g in grupos if not pode_viver(g, hoje) and prov.sem_vivo(g[0]["nome"]) == g[0]["nome"]]

    def forca(g):
        return -len(g), -bool(any(x["dito"] for x in g)), not raro(sobrenome(g[0]["nome"])), g[0]["ano"] or 9999
    da_casa = sorted((g for g in grupos if g[0]["chave"][1] in casa), key=forca)
    repetem = sorted((g for g in grupos if g[0]["chave"][1] not in casa and (len(g) > 1 or any(x["dito"] for x in g))), key=forca)
    por_nome = {}
    for g in grupos:
        if g[0]["chave"][1] not in casa and raro(sobrenome(g[0]["nome"])):
            por_nome.setdefault(g[0]["chave"][1], []).append(g)
    sobrenomes = sorted((v for v in por_nome.values() if len(v) > 1 and len({x["de"] for g in v for x in g}) > 1), key=lambda v: (-len({x["de"] for g in v for x in g}), v[0][0]["ano"]))
    return {"da_casa": da_casa, "repetem": repetem, "sobrenomes": sobrenomes, "vivos": vivos}


# ---------- o que a pessoa lê ----------

def aspas(x):
    """O texto vem de papel e de arquivo alheio: não pode virar comando."""
    return '"' + " ".join(re.sub(r'["`$\\!]', "", str(x)).split()) + '"'


def comando(g):
    """A busca de quem é a pessoa. No papel mais antigo ela já era adulta, ou quase."""
    ano = next(x["ano"] for x in g if x["ano"])
    lugar = next((x["lugar"] for x in g if x["lugar"]["nome"]), None)
    onde = f" --lugar {aspas(', '.join(filter(None, [lugar['nome'], lugar['regiao']])))}" if lugar else ""
    return f"python3 ferramentas/links.py --nome {aspas(g[0]['nome'])} --nasceu {ano - 60}-{ano - 14}{onde}"


def linhas(g):
    r = []
    for x in g:
        dito = f". O papel diz: {x['dito']}" if x["dito"] else ""
        outro = f", como {x['nome']}" if x["nome"] != g[0]["nome"] else ""
        r.append(f"     {x['ano'] or 'sem ano'}, {x['papel']}{outro}: {x['titulo']}{dito}")
    return r


def mostra(titulo, c, quantos):
    r = [f"{titulo}: quem anda em volta e ainda não tem lugar na árvore.", ""]

    def lista(cabeca, itens, porque, um):
        if itens:
            r.extend([f"{cabeca}: {len(itens)}", f"  {porque}"])
            for g in itens[:quantos]:
                r.extend(um(g))
            r.extend([f"  e mais {len(itens) - quantos}. Para ver: --quantos {len(itens)}"] if len(itens) > quantos else [])
            r.append("")

    def pessoa(g):
        comum = "" if raro(sobrenome(g[0]["nome"])) else " (sobrenome comum: pode ser mais de uma pessoa)"
        return [f"  {g[0]['nome']}{comum}", *linhas(g), f"     Procure: {comando(g)}"]

    def familia(v):
        todos = [x for g in v for x in g]
        return [f"  {v[0][0]['nome'].split()[-1]}: {len(v)} pessoas em {len({x['de'] for x in todos})} papéis, de {min(x['ano'] for x in todos if x['ano'])} a {max(x['ano'] for x in todos if x['ano'])}",
                *(f"     {g[0]['nome']}, {g[0]['papel']}, {g[0]['ano']}: {g[0]['titulo']}" for g in v)]
    lista("TEM SOBRENOME DA FAMÍLIA E NÃO ESTÁ NELA", c["da_casa"], "Pode ser irmão, tio ou primo. O casamento e o óbito dele dizem os pais.", pessoa)
    lista("APARECE MAIS DE UMA VEZ, OU O PAPEL DIZ QUE É PARENTE", c["repetem"], "Quem volta costuma ser tio, cunhado ou compadre. Procure o casamento dele: a noiva pode ser da família.", pessoa)
    lista("O MESMO SOBRENOME DE FORA, COM NOMES DIFERENTES", c["sobrenomes"], "Duas famílias que andam juntas costumam ter um casamento entre elas. Pode ser o sobrenome da mãe ou da avó que falta.", familia)
    if len(r) == 2:
        r += ["Ninguém se repete nos papéis guardados.", "Anote padrinhos e testemunhas em \"papeis\", em documentos.json, ou guarde a transcrição: é dali que o círculo sai.", ""]
    if c["vivos"]:
        r.append(f"{c['vivos']} {'nome ficou' if c['vivos'] == 1 else 'nomes ficaram'} de fora: só {'aparece' if c['vivos'] == 1 else 'aparecem'} em papel sem ano ou de menos de {nomes.VIVO} anos, e pode ser gente viva.")
    return [*r, "Isto é pista, não prova: padrinho também era patrão, vizinho ou gente importante do lugar. Só entra na árvore com um papel que diga o parentesco."]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--pessoa", help="só os papéis em que uma pessoa aparece")
    ap.add_argument("--quantos", type=int, default=8, help="quantos mostrar em cada grupo (8)")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    indice, lista = (arquivos.ler(CASA), nomes.ler()) if da_casa else ((), ())
    prov, so = provas.Provas(o.dados, hoje or datetime.date.today().year), None
    if o.pessoa:
        so = {q for q in prov.a.mortos() if faltam.tem_nome([o.pessoa], " ".join(prov.a.nomes(q)))}
        if not so:
            sys.exit(f"\"{o.pessoa}\" não está entre as pessoas que já morreram desta família.")
    print("\n".join(mostra(o.pessoa or prov.a.titulo, circulo(prov, o.dados, indice, lista, so), max(o.quantos, 1))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
