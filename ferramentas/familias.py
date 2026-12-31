#!/usr/bin/env python3
"""Junta os batismos de um índice por casal: de uma lista solta de nomes saem as famílias inteiras do lugar.

  python3 ferramentas/familias.py minha-familia/livros/batismos.csv
  python3 ferramentas/familias.py batismos.csv --nome "Jatobá"        só os casais com esse nome
  python3 ferramentas/familias.py batismos.csv --saida familias.csv   grava uma linha por filho, com o número do casal

A tabela é a que você montou lendo as folhas, ou a de um índice que o arquivo oferece: uma linha por batismo, em .csv ou .tsv, com
as colunas criança, pai, mãe, data (ou ano) e, se tiver, lugar. O nome das colunas pode variar ("filho", "nome do pai", "mae").

O mesmo casal aparece com grafia diferente a cada filho ("Ignacio de Souza" e "Inácio Sousa"), e a mãe ora vem com sobrenome,
ora sem. O script junta pelo som e avisa quando a conta não fecha: dois filhos em menos de nove meses, ou filhos por mais de 32
anos, costumam ser dois casais de nome igual. É pista: confira na folha antes de anotar.

Não muda a tabela e não acessa a internet. Batismo de menos de 110 anos fica de fora, porque a pessoa pode estar viva.
"""
import argparse
import csv
import datetime
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buscas  # noqa: E402
import datas  # noqa: E402
import nomes  # noqa: E402
import tabela_csv  # noqa: E402

COLUNAS = {"crianca": ("crianca", "filho", "filha", "batizado", "batizada", "batizando", "nome", "nome da crianca", "nome do batizado", "registrado"),
           "pai": ("pai", "nome do pai", "pae", "father"), "mae": ("mae", "nome da mae", "mother"),
           "data": ("data", "data do batismo", "batismo", "nascimento", "data de nascimento", "nasceu", "ano", "date"),
           "lugar": ("lugar", "local", "paroquia", "freguesia", "cidade", "place"), "folha": ("folha", "pagina", "imagem", "livro", "fl", "link")}
MAIOR = 32  # anos entre o primeiro e o último filho da mesma mãe
SAIDA = ["casal", "pai", "mae", "crianca", "data", "lugar", "folha", "aviso"]


def ler(caminho):
    bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("cp1252", errors="replace")
    primeira = texto.split("\n", 1)[0]
    linhas = list(csv.reader(io.StringIO(texto, newline=""), delimiter=max(";\t,", key=primeira.count)))
    titulos = [nomes.limpo(x) for x in (linhas[0] if linhas else [])]
    onde = {k: next((titulos.index(n) for n in aceitos if n in titulos), None) for k, aceitos in COLUNAS.items()}
    if onde["mae"] is None or onde["crianca"] is None:
        sys.exit(f"Não achei as colunas da criança e da mãe em {caminho}. A primeira linha precisa ter: criança;pai;mãe;data;lugar")
    return [{k: (x[i].strip() if i is not None and i < len(x) else "") for k, i in onde.items()} for x in linhas[1:] if any(c.strip() for c in x)]


def quando(texto):
    """(data ou None, ano ou None)"""
    m = re.fullmatch(r"\s*(\d{4})-(\d\d)-(\d\d)\s*", texto)
    try:
        if m:
            d = datetime.date(*map(int, m.groups()))
            return d, d.year
        x = next((x for x in datas.ler(texto) if x["de"] and x["de"] == x["ate"]), None)
        if x:
            return x["de"], x["de"].year
    except ValueError:
        pass
    return None, nomes.ano_de(texto)


def sons(nome):
    p = nomes.palavras(re.sub(r"\b(?:inc[óo]gnit\w*|n[ãa]o consta|desconhecid\w*|ignorad\w*)\b|\?", "", nome or "", flags=re.I))
    return tuple(buscas.som(w) for w in p[:1]) + tuple(buscas.som(w, familia=False) for w in p[1:])


def parecidos(a, b):
    return a == b or a[:1] == b[:1] and min(len(a), len(b)) > 5 and bool(nomes.cortes(a) & nomes.cortes(b))  # Pereira e Ferreira só mudam na primeira letra


def mesmo(a, b):
    """2 = mesmo prenome e algum sobrenome em comum; 1 = mesmo prenome e um deles sem sobrenome; 0 = outra pessoa."""
    if not a or not b or not parecidos(a[0], b[0]):
        return 0
    if len(a) == 1 or len(b) == 1:
        return 1
    curto, longo = sorted((a[1:], b[1:]), key=len)
    comuns = sum(any(parecidos(x, y) for y in longo) for x in curto)
    # o último nome é o que mais identifica: "Rita de Jesus" e "Rita Curió de Jesus" combinam, "Rita Maria Curió" e "Rita Maria Umbu" não
    return 2 if comuns == len(curto) or comuns and any(parecidos(x, longo[-1]) for x in curto[-1:]) else 0


def casam(a, b):
    pai, mae = mesmo(a["_pai"], b["_pai"]), mesmo(a["_mae"], b["_mae"])
    if not a["_pai"] or not b["_pai"]:  # sem pai no papel, só a mãe com sobrenome serve, e os dois sem pai
        return not a["_pai"] and not b["_pai"] and mae == 2
    return pai + mae >= 3 and pai > 0 and mae > 0


def juntar(linhas, hoje):
    """([casal], quantos recentes, quantos sem ano, quantos sem os pais). Cada casal: {pai, mae, filhos, avisos}."""
    recentes = sem_ano = sem_pais = 0
    casais = []
    for x in linhas:
        x["_data"], x["_ano"] = quando(x["data"])
        if not x["_ano"]:
            sem_ano += 1
            continue
        if x["_ano"] > hoje - nomes.VIVO:
            recentes += 1
            continue
        x["_pai"], x["_mae"] = sons(x["pai"]), sons(x["mae"])
        if not x["_mae"] or not x["_pai"] and len(x["_mae"]) < 2:
            sem_pais += 1
            continue
        casais.append([x])
    # junta primeiro os mais completos: assim "Rita", sem sobrenome, entra no casal que tem o mesmo pai
    casais.sort(key=lambda c: (-len(c[0]["_pai"]) - len(c[0]["_mae"]), c[0]["_ano"]))
    prontos = []
    for (x,) in casais:
        # tem de combinar com todos os que já estão lá: um nome curto não pode costurar duas famílias diferentes
        serve = [c for c in prontos if all(casam(x, y) for y in c)]
        if serve:
            min(serve, key=lambda c: min(abs(x["_ano"] - y["_ano"]) for y in c)).append(x)
        else:
            prontos.append([x])
    saida = []
    for c in prontos:
        c.sort(key=lambda x: (x["_ano"], x["_data"] or datetime.date(x["_ano"], 1, 1)))
        maior = {k: max((x[k] for x in c), key=lambda n: (len(nomes.palavras(n)), "." not in n)) for k in ("pai", "mae")}
        saida.append({**maior, "filhos": c, "avisos": avisos(c)})
    return sorted(saida, key=lambda c: (-len(c["filhos"]), nomes.limpo(c["pai"]))), recentes, sem_ano, sem_pais


def avisos(c):
    r = []
    if c[-1]["_ano"] - c[0]["_ano"] > MAIOR:
        r.append(f"filhos por {c[-1]['_ano'] - c[0]['_ano']} anos: devem ser dois casais de nome igual, talvez pai e filho")
    for x, y in zip(c, c[1:]):
        if x["_data"] and y["_data"]:
            dias = (y["_data"] - x["_data"]).days
            if sons(x["crianca"]) == sons(y["crianca"]) and dias < 60:
                r.append(f"{y['crianca']} aparece duas vezes em poucos dias: pode ser o mesmo batismo anotado de novo")
            elif 5 < dias < 270:
                r.append(f"{x['crianca']} e {y['crianca']} com menos de nove meses entre eles: ou a data é do batismo atrasado, ou são gêmeos batizados em dias diferentes, ou são dois casais")
    vistos = {}
    for x in c:
        nome = sons(x["crianca"])[:2]
        if nome in vistos and x["_ano"] - vistos[nome] > 0:
            r.append(f"dois filhos com o nome {x['crianca']} ({vistos[nome]} e {x['_ano']}): o primeiro pode ter morrido pequeno, veja os óbitos entre os dois")
        vistos.setdefault(nome, x["_ano"])
    for k, papel in (("pai", "pai"), ("mae", "mãe")):
        escritas = list(dict.fromkeys(x[k] for x in c if x[k]))
        if len(escritas) > 1:
            r.append(f"o nome {'do' if k == 'pai' else 'da'} {papel} aparece como {', '.join(escritas[:5])}")
    return r


def main(argv=None, hoje=None):
    hoje = hoje or datetime.date.today().year
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tabela", type=Path, help="arquivo .csv ou .tsv, com um batismo por linha")
    ap.add_argument("--nome", help="só os casais em que o pai ou a mãe tem esse nome")
    ap.add_argument("--saida", type=Path, help="grava o resultado em uma tabela nova")
    ap.add_argument("--todos", action="store_true", help="mostra também os casais com um filho só")
    o = ap.parse_args(argv)
    if not o.tabela.is_file():
        sys.exit(f"Não achei {o.tabela}")
    if o.saida and o.saida.exists():
        sys.exit(f"Já existe {o.saida}. Escolha outro nome.")
    casais, recentes, sem_ano, sem_pais = juntar(ler(o.tabela), hoje)
    if o.nome:
        q = [buscas.som(w, familia=False) for w in nomes.palavras(o.nome)]
        grupo = [buscas.som(w) for w in nomes.palavras(o.nome)]
        casais = [c for c in casais if any(all(any(parecidos(w, z) or parecidos(g, z) for z in x[k]) for w, g in zip(q, grupo)) for x in c["filhos"] for k in ("_pai", "_mae"))]
    if o.saida:
        tabela_csv.gravar(o.saida, [{"casal": n, "pai": c["pai"], "mae": c["mae"], **{k: x[k] for k in ("crianca", "data", "lugar", "folha")}, "aviso": " | ".join(c["avisos"]) if x is c["filhos"][0] else ""}
                                    for n, c in enumerate(casais, 1) for x in c["filhos"]], SAIDA)
        print(f"{len(casais)} casais e {sum(len(c['filhos']) for c in casais)} filhos em {o.saida}")
    else:
        mostra = [c for c in casais if o.todos or o.nome or len(c["filhos"]) > 1]
        for c in mostra:
            print(f"{c['pai'] or '(sem o nome do pai)'} e {c['mae']}: {len(c['filhos'])} {'filho' if len(c['filhos']) == 1 else 'filhos'}")
            for x in c["filhos"]:
                print(f"  {x['data']}  {x['crianca']}" + (f", em {x['lugar']}" if x["lugar"] else "") + (f" ({x['folha']})" if x["folha"] else ""))
            print("".join(f"  Atenção: {a}.\n" for a in c["avisos"]))
        if not mostra:
            print("Nenhum casal com mais de um filho." if casais and not o.nome else "Não achei casal com esse nome." if o.nome else "Nenhum batismo antigo com os pais na tabela.")
        sozinhos = len(casais) - len(mostra)
        if sozinhos:
            print(f"Mais {sozinhos} {'casal' if sozinhos == 1 else 'casais'} com um filho só. Para ver, use --todos.")
    for n, um, varios in ((recentes, "batismo de menos de 110 anos ficou", "batismos de menos de 110 anos ficaram"), (sem_ano, "linha sem ano ficou", "linhas sem ano ficaram"), (sem_pais, "linha sem os pais ficou", "linhas sem os pais ficaram")):
        if n:
            print(f"{n} {um if n == 1 else varios} de fora.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
