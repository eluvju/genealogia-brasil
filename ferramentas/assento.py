#!/usr/bin/env python3
"""Tira do texto do assento quem é quem: a criança ou os noivos, os pais, os avós, os padrinhos, a data e o lugar.

  python3 ferramentas/assento.py "Aos tres de maio de mil oitocentos e setenta baptizei a Bento, filho legitimo de Simão Jatobá e de Rita Curió..."
  python3 ferramentas/assento.py minha-familia/transcricoes/batismo.txt
  python3 ferramentas/assento.py batismo.txt --conferir     diz quem do papel já está na lista de nomes e quem é novo
  python3 ferramentas/assento.py livro.txt --csv livro.csv  um assento por parágrafo: vira uma tabela que abre no Excel
  python3 ferramentas/assento.py batismo.txt --ano 1870     quando o assento não diz o ano ("do dito anno")

O padre escrevia sempre na mesma ordem, com as mesmas palavras. O script usa essa fórmula para separar cada pessoa e o papel
dela, em batismo, casamento e óbito, com a escrita da época ("f.o leg.mo", "baptizei", "receberam em matrimonio"). Os avós e os
padrinhos, que passam batido em uma leitura rápida, saem na lista.

É um rascunho para você conferir com a foto: o que ele não achou aparece como "não achei", e o que não encaixa fica de fora.
Transcrição ruim dá nome ruim. Não muda nenhum arquivo e não acessa a internet. O nome de quem pode estar vivo não sai: vale o ano
mais novo que aparece no texto, mesmo sem o dia, e assento de menos de 110 anos mostra só o aviso, também o de óbito. Sem ano
nenhum, o script não mostra nomes e pede o ano.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datas  # noqa: E402
import nomes  # noqa: E402
import tabela_csv  # noqa: E402

CAMPOS = ["tipo", "data", "nascimento", "lugar", "pessoa", "idade", "pai", "mae", "avo_paterno", "avo_paterna", "avo_materno", "avo_materna", "conjuge", "pai_do_conjuge", "mae_do_conjuge", "padrinhos", "testemunhas", "condicao"]
ROTULO = dict(zip(CAMPOS, ["Tipo", "Data", "Nascimento", "Lugar", "Pessoa", "Idade", "Pai", "Mãe", "Avô paterno", "Avó paterna", "Avô materno", "Avó materna", "Cônjuge", "Pai do cônjuge", "Mãe do cônjuge", "Padrinhos", "Testemunhas", "O que mais diz"]))
# o que se espera em cada tipo: só destes se diz "não achei"
ESPERA = {"batismo": ("data", "pessoa", "pai", "mae", "padrinhos"), "casamento": ("data", "pessoa", "pai", "mae", "conjuge", "pai_do_conjuge", "mae_do_conjuge", "testemunhas"), "óbito": ("data", "pessoa", "idade")}

# Um nome: começa com maiúscula ou abreviatura, e segue com partículas. "[rasgado]" e "[?]" também valem: mostram que há um nome ali
PALAVRA = r"(?:[A-ZÀ-Ý][\w'’-]*\.[a-zºª]{1,4}\b\.?|[A-ZÀ-Ý]\w?\.|[A-ZÀ-Ý][\w'’-]*)"
NOME = rf"(?:\[[^\]\n]{{1,30}}\]|(?:(?:D|Dr|Pe|P\.e|Cap\.?[a-z]*|Alf\.?[a-z]*|Ten\.?[a-z]*|Cor\.?[a-z]*|S(?:n)?r\.?a?|Dona|Dom|Padre|Capit[ãa]o|Alferes|Tenente|Coronel|Major|Doutor)\.?\s+)?{PALAVRA}(?:\s+(?:(?:de|da|do|das|dos|e|d[’'])\s+(?!sua\b|seu\b)){{0,1}}{PALAVRA}){{0,7}})"
SEM_E = NOME.replace("das|dos|e|d", "das|dos|d")  # "Simão Jatobá e Rita" são dois; "Silva e Souza" é raro
JUNTO = r"\s*(?:,|;)?\s*"
FILHO = r"(?:filh[oa]s?|f\.?[oa]s?)\b\.?"
LEG = r"(?:\s*,?\s*(?:leg[ií]tim[oa]s?|leg\.?[a-z]*|natura(?:l|es|is)|nat\.?[a-z]*|adulterin[oa]|expost[oa])\.?)?"
PAIS = rf"\s+(?:de\s+)?(?P<pai>{SEM_E})(?P<meio>[^;.]{{0,90}}?)\s*,?\s+e\s+(?:de\s+)?(?:(?:sua|s\.a|s\.)\s+(?:mulher|m\.?er|espoza|esposa)\s*,?\s*)?(?P<mae>{SEM_E})"
SO_MAE = rf"\s+(?:de\s+)?(?P<mae>{SEM_E})"
INCOGNITO = re.compile(r"pae?i?\s+(?:inc[óo]gnit|n[ãa]o\s+(?:declarad|sabid))", re.I)

TIPOS = [("casamento", re.compile(r"\b(?:receber[ãa]o|receberam|recebi|cazei|casei|casar[ãa]o|casaram|matrim[oô]nio|nubentes|contraentes|contrahentes)\b", re.I)),
         ("batismo", re.compile(r"\b(?:bapti[sz]\w*|bati[sz]\w*|bap\.?t?[a-z.]*|santos\s+[óo]leos|b[ae]pt\.?\w*)", re.I)),
         ("óbito", re.compile(r"\b(?:fal+ec\w*|sepult\w*|encommend\w*|encomend\w*|enterr\w*|faleceo|morreo|morreu)\b", re.I))]
DEPOIS_DO_BATISMO = re.compile(rf"\b(?:bapti[sz]\w*|bati[sz]\w*|bap\.?t?[a-z.]*|b[ae]pt\.?\w*)\.?(?:[^.;]{{0,80}}?\b(?:a|ao|o|innocente|inocente|p[áa]rvul[oa])\s+|[^.;]{{0,60}}?,\s*)(?:(?:innocente|inocente|p[áa]rvul[oa]|crian[çc]a)\s+)?(?P<p>{SEM_E})")
ANTES_DE_FILHO = re.compile(rf"(?P<p>{SEM_E})\s*(?:,[^;]{{0,140}}?)?,?\s+{FILHO}")
MORREU = re.compile(rf"\b(?:fal+ece[uo]?\w*|morreo|morreu|sepultou-se|sepultei|foi\s+sepultad[oa]|encommendei|encomendei)\b[^;]{{0,90}}?(?:\ba\s+|\bo\s+|,\s*|\s)(?P<p>(?!Senhor|Nosso|Santa|S[ãa]o|Igreja|Matriz)(?:{SEM_E}))")
IDADE = re.compile(r"(?:de\s+)?idade\s+(?:de\s+)?(?P<n>[^,;.]{1,40}?(?:annos?|anos?|mezes|meses|mez|m[êe]s|dias?))|(?:com|de|tendo)\s+(?P<m>(?:\w+\s+(?:e\s+)?){1,4}(?:annos?|anos?|mezes|meses|dias?))\b(?:\s+(?:de|mais|pouco))?", re.I)
PADRINHOS = re.compile(r"\b(?:for[ãa]o|foram|fora[õo]|sendo)?\s*(?:seus\s+)?(?:padrinhos?|padr\.?[a-z]*|p\.?p\.?)\b[:,]?\s*", re.I)
TESTEMUNHAS = re.compile(r"\b(?:for[ãa]o|foram|sendo|perante|presentes)?\s*(?:as\s+|por\s+)?(?:testemunhas|test\.?[a-z]*|teste\.?[a-z]*)\b[:,]?\s*(?:presentes\s*)?[:,]?\s*", re.I)
PARA = re.compile(r"\b(?:do que|de que|e para|para constar|p\.?a constar|que assign|que comigo|de tudo|todos? (?:d|morador)|morador|assign|e logo|natura|ambos|cazad|casad|solteir|vi[úu]v|receber)", re.I)
AVOS = re.compile(r"\b(?:net[oa]|n\.?t?[oa])\s+(?:pel[ao]\s+(?:parte|lado)\s+)?", re.I)
LUGAR = re.compile(r"\b(?:n[ae]sta|na|em\s+a)\s+(?:(?:egreja|igreja|capella|capela|matriz|parochial|paroquial|santa|filial|curada|desta|da|de|do|e|\s)+)?(?:freguezia|freguesia|freg\.?[a-z]*|villa|vila|matriz|parochia|par[óo]quia|capella|capela|cidade)\s+(?:de|do|da|dos|das)\s+(?P<l>(?:N(?:ossa|\.)\s*S(?:enhora|r\.?a|\.)\s+d[aoe]s?\s+)?[A-ZÀ-Ý][\w’'-]+(?:\s+(?:de|do|da|dos|das)?\s*[A-ZÀ-Ý][\w’'-]+){0,5})")
CONDICOES = [("escravizada", r"\bescrav[oa]\b"), ("liberta ou forra", r"\b(?:forr[oa]|libert[oa]|liber[oa])\b"), ("exposta", r"\b(?:expost[oa]|engeitad[oa]|enjeitad[oa])\b"), ("filha de mãe solteira", r"\bfilh[oa]\s+natural\b|\bpae?i?\s+inc[óo]gnit"), ("índia", r"\b[íi]ndi[oa]\b"),
             ("gêmea", r"\bg[êe]me[oa]s?\b"), ("viúva", r"\bvi[úu]v[oa]\b"), ("com dispensa de parentesco", r"\bdispens\w+"), ("em perigo de morte", r"\bem\s+perigo|in\s+periculo|articulo\s+mortis|sub\s+conditione")]


def arruma(nome):
    nome = re.sub(r"\s+", " ", nome or "").strip(" ,;.")
    return re.sub(r"\s+(?:de|da|do|das|dos|e)$", "", nome)


def pais(trecho):
    """(pai, mãe, onde acaba) de "filho legitimo de A e de B". A fórmula com um nome só dá a mãe, que é quem o padre sempre sabia."""
    m = re.search(FILHO + LEG + PAIS, trecho)
    so = re.search(FILHO + LEG + SO_MAE, trecho)
    if so and (INCOGNITO.search(trecho[so.start():so.end() + 60]) or re.match(FILHO + r"\s*,?\s*(?:nat|exp)", so.group(), re.I)) and not (m and m.start() < so.end() and re.search(r"leg", m.group()[:22], re.I)):
        return "", arruma(so["mae"]), so.end()
    if m and not re.search(rf"\b{FILHO}", m["meio"]):
        return arruma(m["pai"]), arruma(m["mae"]), m.end()
    if so:
        homem = re.match(FILHO + LEG + r"\s+(?:de\s+)?", so.group())
        nome = arruma(so["mae"])
        return (nome, "", so.end()) if homem and nomes.palavras(nome)[:1] and e_homem(nome) else ("", nome, so.end())
    return "", "", 0


def e_homem(nome):
    p = (nomes.palavras(nome) or [""])[0]
    return p.endswith(("o", "os", "el", "e")) or p in ("joaquim", "joao", "luis", "luiz", "thomas", "tomas", "gaspar", "lucas") if p else False


def lista(texto):
    """Os nomes de "foram padrinhos A e B, casados", até a frase mudar de assunto."""
    fim = re.search(r"[;\n]|\.(?=\s+[A-ZÀ-Ý][a-zà-ú]{3,}\s+[a-zà-ú]|\s*$)", texto)
    texto = texto[:fim.start()] if fim else texto
    para = PARA.search(texto)
    texto = texto[:para.start()] if para and para.start() > 3 else texto
    return [n for n in (arruma(x) for x in re.findall(SEM_E, texto)) if len(n) > 1][:6]


def avos(texto):
    """{avo_paterno, avo_paterna, avo_materno, avo_materna} de "neto paterno de A e B, e materno de C e D"."""
    r, m = {}, AVOS.search(texto)
    if not m:
        return r
    resto = texto[m.end():m.end() + 420]
    par = rf"\s*(?:av[óô]s\s+)?(?:de|:|,)?\s*(?P<a>{SEM_E})[^;.]{{0,70}}?\s*,?\s+e\s+(?:de\s+)?(?:(?:sua|s\.a)\s+(?:mulher|m\.?er|espo[sz]a)\s*,?\s*)?(?P<b>{SEM_E})"
    for lado, chaves in ((r"p(?:aterna?l?(?:mente)?|\.?a?te?r?n[oa])s?\b\.?", ("avo_paterno", "avo_paterna")), (r"m(?:aterna?l?(?:mente)?|\.?a?te?r?n[oa])s?\b\.?", ("avo_materno", "avo_materna"))):
        x = re.search(lado + par, resto)
        if x:
            r[chaves[0]], r[chaves[1]] = arruma(x["a"]), arruma(x["b"])
    return r


def le_datas(texto, tipo):
    achadas = [x for x in datas.ler(texto) if x["de"]]
    papel = next((x for x in achadas if x["de"] == x["ate"] and not re.match("nascimento", x["como"])), None)
    r = {"data": f"{papel['de']:%d/%m/%Y}" if papel else ""}
    anos = [n for n, _, _ in datas.Texto(texto).p if isinstance(n, int) and 1400 <= n <= 2100]  # "em maio de 1990" também conta
    if tipo == "batismo":
        plano = "".join(c for c, _ in datas.reta(texto))
        for x in achadas:
            onde = plano.find("".join(c for c, _ in datas.reta(x["trecho"])))
            if x is papel or onde < 0 or x["de"] != x["ate"]:
                continue
            if re.search(r"nas[cs]\w*[^.;]{0,30}$|\bnat[oa]\b[^.;]{0,20}$", plano[max(0, onde - 45):onde]):
                r["nascimento"] = f"{x['de']:%d/%m/%Y}"
                break
    return r, max(anos + [x["ate"].year for x in achadas], default=None)


def ler(texto, ano=None):
    """{campo: valor} de um assento. Os campos que não apareceram ficam de fora. ano: o do livro, quando o texto não diz."""
    texto = re.sub(r"[-=]\s*\n\s*(?=[a-zà-ú])", "", texto)
    plano = re.sub(r"\s+", " ", texto).strip()
    onde = [(m.start(), t) for t, rx in TIPOS if (m := rx.search(plano))]
    if not onde:
        return {}
    tipo = "casamento" if any(t == "casamento" for _, t in onde) and not re.search(r"\bpadrinhos\b", plano, re.I) else min(onde)[1]
    r = {"tipo": tipo}
    d, do_texto = le_datas(plano, tipo)
    r.update({k: v for k, v in d.items() if v})
    r["_ano"] = max(do_texto or 0, ano or 0)
    m = LUGAR.search(plano)
    if m:
        r["lugar"] = arruma(m["l"])
    if tipo == "batismo":
        m = DEPOIS_DO_BATISMO.search(plano)
        f = ANTES_DE_FILHO.search(plano)
        if m and not (f and m.start("p") > f.start()):
            r["pessoa"] = arruma(m["p"])
        elif f:
            r["pessoa"] = arruma(f["p"])
        pai, mae, fim = pais(plano)
        r.update(pai=pai, mae=mae, **avos(plano[fim:] if fim else plano))
        p = next((x for x in PADRINHOS.finditer(plano) if x.end() > fim), None)
        if p:
            r["padrinhos"] = "|".join(lista(plano[p.end():]))
    elif tipo == "casamento":
        # cada noivo vem com os pais logo depois: o segundo "filho de" é o do outro
        filhos = [x.start() for x in re.finditer(rf"\b{FILHO}(?=\s*,?\s*(?:leg|nat|exp|de\b))", plano)]
        partes = []
        for k, inicio in enumerate(filhos[:2]):
            antes = plano[(filhos[k - 1] if k else 0):inicio]
            pai, mae, fim = pais(plano[inicio:filhos[k + 1] if k + 1 < len(filhos) else None])
            limite = antes[pais(antes)[2]:] if k else antes
            candidatos = [x for x in re.findall(SEM_E, re.sub(r".*\b(?:receber[ãa]o|receberam|matrim[oô]nio|recebi|cazei|casei|contrahentes|contraentes|nubentes)\b", "", limite) if not k else re.split(r"\bcom\b", limite)[-1])
                          if not re.match(r"(?:Santa|S[ãa]o|Igreja|Matriz|Nosso|Nossa|Senhor|Madre|Trid|Conc)", x)]
            partes.append((arruma(candidatos[0]) if candidatos else "", pai, mae))
        for (nome, pai, mae), chaves in zip(partes, (("pessoa", "pai", "mae"), ("conjuge", "pai_do_conjuge", "mae_do_conjuge"))):
            r.update(zip(chaves, (nome, pai, mae)))
        t = max(TESTEMUNHAS.finditer(plano), key=lambda x: len(lista(plano[x.end():])), default=None)
        if t:
            r["testemunhas"] = "|".join(lista(plano[t.end():]))
    else:
        m = MORREU.search(plano)
        if m:
            r["pessoa"] = arruma(m["p"])
        i = IDADE.search(plano)
        if i:
            r["idade"] = re.sub(r"^(?:de|com|tendo)\s+", "", (i["n"] or i["m"]).strip())
        pai, mae, fim = pais(plano)
        r.update(pai=pai, mae=mae)
        c = re.search(rf"\b(?:ca[sz]ad[oa]|vi[úu]v[oa]|mulher|marido)\s+(?:que\s+(?:foi|ficou)\s+)?(?:com|de|do|da)\s+(?P<c>{SEM_E})", plano)
        if c:
            r["conjuge"] = arruma(c["c"])
    r["condicao"] = "|".join(rotulo for rotulo, rx in CONDICOES if re.search(rx, plano, re.I))
    return {k: v for k, v in r.items() if v}


def protegido(r, hoje):
    """O assento pode citar alguém vivo? Sem o ano não dá para saber, e vale o sim."""
    ano = r.get("_ano")
    return not ano or ano > hoje - nomes.VIVO


def confere(r, familia):
    """[(papel, nome no papel, quem da lista pode ser)]"""
    saida = []
    for k in CAMPOS[4:17]:
        for nome in (r.get(k) or "").split("|"):
            if not nome or k in ("idade",) or nome.startswith("["):
                continue
            p = nomes.palavras(nome)
            iguais = [x["nome"] for x in familia if x["tipo"] != "não é" and p and any(casa(p, nomes.palavras(f)) for f in [x["nome"], *nomes.partes(x["outras_formas"])])]
            saida.append((ROTULO[k], nome, iguais))
    return saida


def casa(p, q):
    """O nome do papel pode ser este da lista? O primeiro nome tem de ser o mesmo, e os sobrenomes de um cabem no outro."""
    if not q or nomes.GRUPO.get(p[0], p[0]) != nomes.GRUPO.get(q[0], q[0]):
        return False
    curto, longo = sorted((p[1:], q[1:]), key=len)
    leitor = nomes.Leitor(set(longo))
    return bool(curto) and all(leitor.formas(w) for w in curto)


def mostra(r, hoje, familia=None):
    if not r:
        return ["Não reconheci batismo, casamento nem óbito neste texto. Mande o assento inteiro, como está no papel."]
    if protegido(r, hoje):
        if not r.get("_ano"):
            return [f"{r['tipo'].capitalize()} sem o ano: sem ele não sei se alguém citado está vivo, e por isso não mostro os nomes. Diga o ano do livro: --ano 1870"]
        # nem o nome do morto: "falleceu em casa de Fulano" engana a leitura, e Fulano pode estar vivo
        return [f"{r['tipo'].capitalize()} de {r['_ano']}: pode citar alguém que está vivo, e por isso não mostro os nomes.",
                f"O assento é antigo, e {r['_ano']} é de um carimbo ou de uma nota? Tire esse número do texto e rode de novo."]
    linhas = [f"  {ROTULO[k]}: {r[k].replace('|', ', ')}" for k in CAMPOS if r.get(k)]
    falta = [ROTULO[k].lower() for k in ESPERA[r["tipo"]] if not r.get(k)]
    if falta:
        linhas.append(f"  Não achei: {', '.join(falta)}. Veja na foto se o papel diz.")
    if familia is not None:
        linhas.append("")
        for papel, nome, iguais in confere(r, familia):
            linhas.append(f"  {nome} ({papel.lower()}): " + (f"pode ser {', '.join(dict.fromkeys(iguais))}" if iguais else "não está na lista de nomes"))
    return linhas


def assentos(texto):
    """Um assento por parágrafo. Parágrafo que não é assento (número, nome na margem) fica de fora."""
    blocos = [b for b in re.split(r"\n\s*\n", texto) if b.strip()]
    return [b for b in blocos if len(b) > 60 and any(rx.search(b) for _, rx in TIPOS)] or [texto]


def main(argv=None, hoje=None):
    hoje = hoje or datetime.date.today().year
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("texto", help="o texto do assento, ou um arquivo .txt")
    ap.add_argument("--conferir", action="store_true", help="procura cada pessoa em minha-familia/nomes.csv")
    ap.add_argument("--csv", type=Path, help="grava uma tabela, com um assento por linha")
    ap.add_argument("--ano", type=int, help="o ano do livro, para o assento que não diz")
    o = ap.parse_args(argv)
    if o.ano is not None and not 1400 <= o.ano <= hoje:
        ap.error(f"--ano vai de 1400 a {hoje}")
    texto = o.texto
    if len(texto) < 260 and "\n" not in texto and Path(texto).is_file():
        from buscar_texto import ler_texto
        texto = ler_texto(Path(texto))
    elif texto.lower().endswith(".txt"):
        sys.exit(f"Não achei {texto}")
    lidos = [ler(b, o.ano) for b in assentos(texto)]
    if o.csv:
        if o.csv.exists():
            sys.exit(f"Já existe {o.csv}. Escolha outro nome.")
        livres = [r for r in lidos if r and not protegido(r, hoje)]
        tabela_csv.gravar(o.csv, [{k: r.get(k, "") for k in CAMPOS} for r in livres], CAMPOS)
        sem_ano = sum(1 for r in lidos if r and not r.get("_ano"))
        print(f"{len(livres)} assentos em {o.csv}" + (f". Ficaram de fora {len(lidos) - len(livres)}, recentes, sem o ano ou sem a fórmula do assento" if len(livres) < len(lidos) else ""))
        if sem_ano:
            print(f"Sem o ano: {sem_ano}. Diga o ano do livro com --ano, e eles entram.")
        return
    familia = nomes.ler() if o.conferir else None
    if o.conferir and not familia:
        print("Ainda não há lista de nomes em minha-familia/nomes.csv: mostro só o que o papel diz.\n")
        familia = None
    print("\n\n".join("\n".join(mostra(r, hoje, familia)) for r in lidos))
    print("\nConfira cada nome na foto antes de anotar.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
