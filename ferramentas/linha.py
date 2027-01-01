#!/usr/bin/env python3
"""A linha direta até um antepassado: que papel há de cada pessoa e onde o nome dela está escrito de outro jeito.

Quem junta papel para um pedido (cidadania, inventário, correção de registro) precisa da linha sem buraco e da lista de
diferenças. O script segue a linha da árvore, diz se há nascimento, casamento e óbito de cada um e compara o nome da ficha
com o que está na transcrição de cada papel guardado.

  python3 ferramentas/linha.py "Simão Jatobá"            a linha inteira até ele
  python3 ferramentas/linha.py "Simão Jatobá" --tabela   a mesma coisa em tabela, para guardar em minha-familia/
  python3 ferramentas/linha.py "Guido Aroeira" --dados exemplo/arvore/dados

Lê minha-familia/arvore/dados/, arquivos.csv e buscas.csv. Não muda nenhum arquivo e não acessa a internet. De gente viva,
nem o nome. Só vê a grafia de papel com transcrição, e não diz se a diferença atrapalha: isso é o órgão que decide.
"""
import argparse
import datetime
import difflib
import itertools
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import arquivos  # noqa: E402
import buscas  # noqa: E402
import faltam  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402
import provas  # noqa: E402

CASA = AQUI.parent / "minha-familia"
ESTADO = {"tem": "em casa", "indice": "só o índice", "achado": "achado, falta guardar", "metade": "busca pela metade", "zero": "procurado, não achado", "nunca": "falta", "": "falta"}


# ---------- o nome no papel ----------

def como_esta(texto, achado):
    """O pedaço do texto com o acento e a letra do papel. A busca trabalha sem acento."""
    partes, alvo = texto.split(), nomes.limpo(achado).strip(" ,.;:")
    n = len(achado.split())
    for i in range(len(partes) - n + 1):
        t = " ".join(partes[i:i + n]).strip(" ,;:()[]\"")
        if nomes.limpo(t).strip(" ,.;:") == alvo:
            return t.rstrip(".") if "." not in t[:-1] else t
    return achado


def escritos(a, pos, d):
    """Os jeitos como o nome da pessoa está escrito na transcrição de um papel que a cita."""
    texto = str(d.get("transcricao") or "")
    if not texto:
        return []
    p, par = a.p[pos], pos ^ 1
    casada = a.nome(par) if pos > 1 and par in a.p and a.dono(par) not in a.vivas else ""
    pessoa = nomes.Pessoa(nomes.linha(a.nome(pos), sexo=p.get("sexo"), conjuge=casada, outras_formas="|".join(a.nomes(pos)[1:])))
    if not pessoa.formas:
        return []
    achados, _ = nomes.procurar([(1, texto)], [pessoa], monta.ano_de(d.get("ano")))
    fortes = [x for x in achados[id(pessoa)] if x["forca"] >= 2 or x["inteiro"] == 1]
    return list(dict.fromkeys(como_esta(texto, x["escrito"]) for x in sorted(fortes, key=lambda x: x["ini"])))


def diferenca(escrito, nome):
    """O que muda entre o nome do papel e o da ficha, em palavras. "" quando só muda acento, título ou partícula."""
    la, ca = nomes.palavras(escrito), nomes.palavras(nome)
    sobra, falta, r = [x for x in la if x not in ca], [x for x in ca if x not in la], []
    for x in list(sobra):
        abreviado = next((y for y in falta if "." in x and (nomes.abrevia(x, y) or nomes.GRUPO.get(x, -1) == nomes.GRUPO.get(y))), None)  # "M.el" é Manuel
        y = abreviado or next(iter(difflib.get_close_matches(x, falta, 1, 0.6)), None)
        if y:
            sobra.remove(x)
            falta.remove(y)
            if not abreviado:
                r.append(f"{x.capitalize()} no lugar de {y.capitalize()}")
    r += [f"{x.capitalize()} a mais" for x in sobra] + [f"sem {x.capitalize()}" for x in falta]
    if not r and la != ca and sorted(la) == sorted(ca):
        r.append("em outra ordem")
    return ", ".join(r)


# ---------- a linha ----------

def sem_dizer(a, doc, pos):
    """O papel cita a pessoa e não diz o que ela é nele: nem noivo, nem falecido, nem pai, nem testemunha."""
    dela = [str(x.get("papel") or "") for x in doc.get("papeis") or [] if isinstance(x, dict) and isinstance(x.get("pos"), int) and a.dono(x["pos"]) == pos]
    return bool(dela) and all(nomes.limpo(x).strip() in ("", "citado", "citada") for x in dela)


def linha(prov, alvo, papeis):
    """[{pos, nome, anos, viva, papeis: {fato: estado}, grafias: [{papel, escrito, muda}], lidos, sem_texto}], de quem pesquisa até o antepassado."""
    a, r = prov.a, []
    for q in [1, *alvo]:
        if q not in a.p:
            r.append({"pos": q, "nome": "", "buraco": True})
            continue
        d = a.dono(q)
        if d in a.vivas:
            r.append({"pos": q, "nome": "Pessoa viva", "viva": True})
            continue
        docs = sorted(prov.citam.get(d, {}).values(), key=lambda x: monta.ano_de(x.get("ano")) or 9999)
        grafias = [{"papel": prov.titulo(x), "lido": provas.leitura(x)[0], "escrito": n, "muda": diferenca(n, a.nome(d))} for x in docs for n in escritos(a, d, x) if prov.sem_vivo(n) == n]  # o neto vivo com o nome do avô não é outra grafia dele
        r.append({"pos": q, "nome": a.nome(d), "anos": str(a.p[d].get("anos") or ""), "papeis": papeis.get(d, {}), "grafias": grafias, "docs": len(docs),
                  "sem_dizer": sum(sem_dizer(a, x, d) for x in docs),
                  "sem_texto": sum(not x.get("transcricao") for x in docs), "anotados": [n for n in a.nomes(d)[1:] if diferenca(n, a.nome(d))], "nivel": a.p[q].get("nivel") if q > 1 else None})
    return r


def mostra(titulo, pessoas):
    falta = sum(e != "tem" for p in pessoas for e in p.get("papeis", {}).values())
    muda = sum(bool(g["muda"]) for p in pessoas for g in p.get("grafias", []))
    r = [f"LINHA ATÉ {titulo}: {len(pessoas)} pessoas. {'Nenhum papel falta' if not falta else f'Falta fechar {falta} ' + ('papel' if falta == 1 else 'papéis')}, "
         f"{'e nenhum nome diferente apareceu' if not muda else f'e {muda} ' + ('nome está escrito' if muda == 1 else 'nomes estão escritos') + ' de outro jeito'}.", ""]
    for n, p in enumerate(pessoas, 1):
        if p.get("buraco"):
            r += [f"{n}. FALTA UMA PESSOA. A posição {p['pos']} não está na árvore, e a linha para aqui.", ""]
            continue
        if p.get("viva"):
            r += [f"{n}. Pessoa viva. A certidão quem tem, ou pede, é ela.", ""]
            continue
        r.append(f"{n}. {p['nome']}" + (f" ({p['anos']})" if p["anos"] else ""))
        if p["nivel"] in ("provavel", "familia", "pista"):
            r.append(f"   Atenção: o passo até aqui é só {provas.NIVEL[p['nivel']]}. Prove antes de gastar com certidão.")
        r.append("   Papéis: " + "; ".join(f"{fato} {ESTADO[e]}" for fato, e in p["papeis"].items()) + ".")
        if p["sem_dizer"] and any(e != "tem" for e in p["papeis"].values()):
            um = p["sem_dizer"] == 1
            r.append(f"   Antes de pedir certidão: {p['sem_dizer']} {'papel guardado cita' if um else 'papéis guardados citam'} esta pessoa sem dizer o que ela é {'nele' if um else 'neles'}. "
                     "Se for o registro dela, escreva o \"papel\" no documentos.json.")
        diferentes = [g for g in p["grafias"] if g["muda"]]
        r += [f"   \"{g['escrito']}\" em {g['papel']} ({g['lido']}): {g['muda']}." for g in diferentes]
        if p["anotados"]:
            r.append(f"   A ficha já anota também: {', '.join(p['anotados'])}.")
        if not p["grafias"]:
            r.append("   Nome no papel: não deu para comparar" + (". Nenhum papel guardado cita esta pessoa." if not p["docs"] else ", porque nenhum papel dela tem o nome inteiro na transcrição."))
        elif not diferentes:
            r.append(f"   Nome no papel: igual ao da ficha {'no papel' if len(p['grafias']) == 1 else 'nos papéis'} que deu para comparar.")
        if p["sem_texto"] and p["grafias"]:
            r.append(f"   Sem transcrição: {p['sem_texto']} {'papel' if p['sem_texto'] == 1 else 'papéis'}. Leia na imagem.")
        r.append("")
    return r + ["O que falta de cada um, e onde procurar: python3 ferramentas/faltam.py --pessoa \"NOME\".", "A transcrição pode ter erro de quem copiou. Confira a letra na imagem antes de contar como diferença."]


def tabela(pessoas):
    """A tabela do guia, com uma linha para cada papel. O que o script não sabe fica em branco."""
    def cel(x):
        return str(x or "").replace("|", "/")
    r = ["| Pessoa | Papel | Situação | Nome como está escrito | Diferença |", "|---|---|---|---|---|"]
    for p in pessoas:
        if p.get("viva") or p.get("buraco"):
            r.append(f"| {'pessoa viva' if p.get('viva') else 'falta na árvore'} | | | | |")
            continue
        r += [f"| {cel(p['nome'])} | {fato} | {ESTADO[e]} | | |" for fato, e in p["papeis"].items()]
        r += [f"| {cel(p['nome'])} | {cel(g['papel'])} | {g['lido']} | {cel(g['escrito'])} | {g['muda'] or 'igual'} |" for g in p["grafias"]]
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ate", help="o antepassado onde a linha termina")
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--tabela", action="store_true", help="em tabela, uma linha para cada papel")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    fontes = (arquivos.ler(CASA), buscas.ler(buscas.DIARIO)) if da_casa else ()
    hoje = hoje or datetime.date.today().year
    prov = provas.Provas(o.dados, hoje, *fontes)
    a = prov.a
    quem = [q for q in a.mortos() if q > 1 and faltam.tem_nome([o.ate], " ".join(a.nomes(q)))]
    if not quem:
        sys.exit(f"\"{o.ate}\" não está entre os antepassados que já morreram desta família.")
    papeis = {p["pos"]: p["papeis"] for p in faltam.da_arvore(o.dados, *(fontes or ((), ())), hoje)["pessoas"]}
    for d, p in papeis.items():  # o casamento é um papel só: a mulher aponta para o do marido
        if "casamento" in p and not p["casamento"]:
            p["casamento"] = papeis.get(d ^ 1, {}).get("casamento", "")
    for k, d in enumerate(quem):
        caminhos = sorted(itertools.islice(prov.caminhos(d), 50), key=len)
        if not caminhos:
            continue
        pessoas = linha(prov, caminhos[0], papeis)
        print(("\n" if k else "") + "\n".join(tabela(pessoas) if o.tabela else mostra(a.nome(d), pessoas)))
        if len(caminhos) > 1 and not o.tabela:
            print(f"\nEle está em {len(caminhos)} ramos. Esta é a linha mais curta. As outras: python3 ferramentas/provas.py --ate \"{a.nome(d)}\".")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
