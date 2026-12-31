#!/usr/bin/env python3
"""E agora? As poucas coisas que mais destravam a sua árvore, em ordem, com o motivo e o endereço.

O provas.py sabe o que já está em casa, o faltam.py o que falta, o buscas.py o que já foi tentado e o links.py onde clicar.
Este junta os quatro. Vem antes o que decide mais gente com menos trabalho, e dois papéis que tiram a mesma dúvida não
aparecem juntos: o segundo só volta se o primeiro falhar.

  python3 ferramentas/proximo.py                          as cinco coisas para fazer agora
  python3 ferramentas/proximo.py --pessoa "Bento Jatobá"  só o que ajuda uma pessoa: o passo dela e os pais
  python3 ferramentas/proximo.py --em-casa                só o que dá para resolver sem procurar nada
  python3 ferramentas/proximo.py --dados exemplo/arvore/dados

Lê minha-familia/arvore/dados/, arquivos.csv e buscas.csv. Não muda nenhum arquivo e não acessa a internet. Gente viva não
entra. A ordem é uma conta simples, não uma previsão: se a sua família sabe de um papel, comece por ele.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import arquivos  # noqa: E402
import buscas  # noqa: E402
import faltam  # noqa: E402
import links  # noqa: E402
import provas  # noqa: E402

CASA = AQUI.parent / "minha-familia"
# Quanto vale cada tipo de tarefa: a chance de responder, dividida pelo trabalho. O papel de casa se lê em minutos;
# o que está no índice é só abrir; e onde já deu zero, quase nada
FACIL = {"casa": 8, "achado": 6, "discorda": 4, "abre": 2, "indice": 2, "metade": 0.7, "nunca": 0.5, "zero": 0.1}
LARGO = 25     # procurar em mais anos que isto é ler livro demais
DEPOIS = 0.3   # abaixo dela há um passo fraco: a linha pode ser de outra família
NOVO = 3       # um pai ou mãe que já está escrito num papel guardado


# ---------- o que dá para fazer ----------

def em_casa(prov):
    """O que os papéis guardados já respondem. ganho: {posição que se decide: quanto vale}."""
    r = []
    for x in prov.fora_da_arvore():
        q = x["pos"]
        r.append({"tipo": "casa" if x["imagem"] else "abre", "ganho": {q: NOVO}, "pos": q >> 1, "antes": prov.a.caminho_fraco(q >> 1),
                  "titulo": f"{'Ponha na árvore' if x['imagem'] else 'Abra a imagem e ponha na árvore'}: {x['parente']} de {x['filho']}",
                  "porque": f"{x['nome'] or 'o nome'} já está escrito em um papel guardado ({x['titulo']}, {x['lido']})"})
    for p in map(prov.passo, prov.passos()):
        s = provas.situacao(p)
        if s not in ("discorda", "sobe", "abre"):
            continue
        papel = next((x for x in p["papeis"] if x["firme"] == (s == "sobe") and not x["ressalva"]), None)
        titulo, porque = {
            "discorda": ("Compare os papéis", f"os papéis discordam: {p['discorda'][0]}" if p["discorda"] else ""),
            "sobe": ("Confira o nível", f"está como {provas.NIVEL[p['nivel']]}, e um papel lido já diz isso: {papel['titulo'] if papel else ''}"),
            "abre": ("Abra a imagem", f"está como {provas.NIVEL[p['nivel']]}, e {papel['titulo'] if papel else ''} foi visto assim: {papel['lido'] if papel else ''}"),
        }[s]
        r.append({"tipo": {"sobe": "casa"}.get(s, s), "ganho": {p["pos"]: 2 + p["acima"]}, "pos": p["pos"], "antes": prov.a.caminho_fraco(p["pos"] >> 1), "titulo": f"{titulo}: {provas.fala(p)}", "porque": porque})
    return r


def ganho(a, i):
    """O que um papel que falta pode decidir. É a conta de faltam.resolve, posição por posição."""
    r = {}
    for q in faltam.nomeados(a, i["pos"], i["fato"], i["de"], i["ate"], faltam.janela(a, i["pos"], i["fato"])[3], i["extra"]):
        d = a.dono(q)
        if a.e_fora(q):
            continue
        if d not in a.p:
            r[d] = 1
        elif d in a.fracos and d not in a.vivas:
            r[d] = 2 + a.fracos[d]["pendurados"]
    return r


def fora_de_casa(a, papeis):
    """Os papéis do faltam.py, cada um com o que decide."""
    r = []
    for i in papeis:
        r.append({"tipo": i["situacao"], "ganho": ganho(a, i), "pos": i["pos"], "antes": a.caminho_fraco(i["pos"]), "papel": i,
                  "titulo": f"{'Abra a imagem' if i['situacao'] == 'indice' else 'Guarde o papel' if i['situacao'] == 'achado' else 'Procure'}: {i['titulo']} ({', '.join(x for x in (faltam.quando(i), i['lugar']) if x)})"})
    return r


def valor(t, feitos=()):
    """Quanto a tarefa ainda decide, vezes o quanto ela é fácil."""
    v = sum(n for q, n in t["ganho"].items() if q not in feitos) * FACIL[t["tipo"]]
    i = t.get("papel")
    if i and t["tipo"] in ("nunca", "zero") and (not i["de"] or i["ate"] - i["de"] > LARGO):
        v *= 0.5
    return v * (DEPOIS if t["antes"] and t["antes"] not in t["ganho"] else 1)


def escolhe(tarefas, quantos, de_casa=None):
    """A que decide mais, depois a que mais decide do que sobrou, e assim por diante. No máximo de_casa sem sair de casa."""
    r, feitos, restam = [], set(), list(tarefas)
    while len(r) < quantos:
        if de_casa is not None and sum("papel" not in t for t in r) >= de_casa:
            restam = [t for t in restam if "papel" in t]
        if not restam:
            break
        melhor = max(restam, key=lambda t: valor(t, feitos))  # no empate, vale a ordem de quem mandou
        if valor(melhor, feitos) <= 0:
            break
        restam.remove(melhor)
        r.append({**melhor, "decide": [q for q in melhor["ganho"] if q not in feitos], "valor": round(valor(melhor, feitos), 1)})
        feitos |= set(melhor["ganho"])
    return r


# ---------- o que a pessoa lê ----------

def no_mesmo_livro(i, papeis):
    """Outros papéis do mesmo tipo, lugar e época: quem já abriu o livro procura todos."""
    if not i["lugar"] or not i["de"] or i["lugar"].startswith("talvez"):
        return []
    return [f"{x['titulo']} ({faltam.quando(x)})" for x in papeis
            if x is not i and x["fato"] == i["fato"] and x["lugar"] == i["lugar"] and x["de"] and x["situacao"] not in ("indice", "achado") and x["de"] <= i["ate"] + 5 and x["ate"] >= i["de"] - 5]


def junta(nomes_deles):
    return " e ".join(filter(None, [", ".join(nomes_deles[:-1]), nomes_deles[-1]]))


def por_que(a, t):
    if "papel" not in t:
        return t["porque"]
    fracos, novos = [q for q in t["decide"] if q in a.p], [q for q in t["decide"] if q not in a.p]
    r = [f"pode confirmar {junta([a.nome(q) for q in fracos])}"] if fracos else []
    return " e ".join(r + ([f"pode dizer {len(novos)} {'nome que falta' if len(novos) == 1 else 'nomes que faltam'}"] if novos else []))


def pronto(a, t, papeis):
    """A tarefa com tudo o que se mostra dela."""
    i = t.get("papel")
    acima = sum(a.fracos[q]["pendurados"] for q in t["decide"] if q in a.fracos)
    r = {"faca": t["titulo"], "porque": por_que(a, t), "dependem": acima, "valor": t["valor"], "tipo": t["tipo"],
         "antes": a.nome(t["antes"]) if t["antes"] and t["antes"] not in t["ganho"] else "", "situacao": i["frase"] if i else "", "onde": "", "abra": "", "rotulo": "", "anote": "", "aproveite": []}
    if not i:
        return r
    r["onde"], r["aproveite"] = i["onde"], no_mesmo_livro(i, papeis)
    if t["tipo"] in ("nunca", "metade", "zero"):
        c = links.da_arvore(a, i["pos"], i["fato"])
        achados = links.links(c)
        # onde já deu zero, o primeiro endereço é o de um site ainda não usado
        novo = next((x for x in achados if links.onde_foi(x[2]) not in i["frase"]), None) if t["tipo"] == "zero" else None
        if achados:
            rotulo, _, url = novo or achados[0]
            r.update(rotulo=f"{links.onde_foi(url)}. {rotulo}", abra=url, anote=links.anota(c, url))
    return r


def mostra(titulo, prontos, sobram, em_casa=0, entrada=0):
    r = [f"{titulo}: {'nada para fazer agora com o que está na árvore.' if not prontos else 'comece por aqui.' if len(prontos) > 1 else 'uma coisa para fazer agora.'}", ""]
    if entrada:
        r += [f"Antes de tudo: há {entrada} {'papel' if entrada == 1 else 'papéis'} em minha-familia/entrada/ que ninguém guardou. A resposta pode estar ali: python3 ferramentas/arquivos.py ver", ""]
    for n, t in enumerate(prontos, 1):
        r.append(f"{n}. {t['faca']}")
        r.append(f"   Por quê: {t['porque']}." + (f" {t['dependem']} {'pessoa acima depende' if t['dependem'] == 1 else 'pessoas acima dependem'} disso." if t["dependem"] else ""))
        if t["antes"]:
            r.append(f"   Cuidado: o passo até {t['antes']} ainda é fraco, e isto vem depois dele.")
        if t["situacao"]:
            r.append(f"   Situação: {t['situacao']}.")
        if t["onde"]:
            r.append(f"   Onde: {t['onde']}.")
        if t["tipo"] == "zero":
            r.append("   Já deu zero: vá pelos irmãos e padrinhos. Veja metodos/22-pessoa-travou-lados.md.")
        if t["abra"]:
            r.append(f"   Abra: {t['rotulo']}\n      {t['abra']}")
        if t["aproveite"]:
            mais = len(t["aproveite"]) - 3
            r.append(f"   No mesmo livro, procure também: {'; '.join(t['aproveite'][:3])}" + (f"; e mais {mais}" if mais > 0 else "") + ".")
        if t["anote"]:
            r.append(f"   Depois, achando ou não: {t['anote']}")
        r.append("")
    if em_casa:
        r.append(f"Há mais {em_casa} {'coisa' if em_casa == 1 else 'coisas'} para resolver sem sair de casa: python3 ferramentas/proximo.py --em-casa --quantos {em_casa + len(prontos)}")
    if sobram:
        r.append(f"Há mais {sobram} {'papel que falta' if sobram == 1 else 'papéis que faltam'}. A lista inteira: python3 ferramentas/faltam.py --todos")
    return [*r, "Fez uma? Rode de novo: a ordem muda com cada resposta."] if prontos else r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--quantos", type=int, default=5, help="quantas coisas mostrar (5)")
    ap.add_argument("--pessoa", help="só o que ajuda uma pessoa")
    ap.add_argument("--em-casa", action="store_true", help="só o que os papéis guardados já respondem")
    ap.add_argument("--posicoes", action="store_true", help="inclui posições priorizadas no JSON")
    ap.add_argument("--json", action="store_true", help="imprime em JSON")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md. Só com a lista de nomes, use python3 ferramentas/faltam.py")
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    fontes = (arquivos.ler(CASA), buscas.ler(buscas.DIARIO)) if da_casa else ((), ())
    hoje = hoje or datetime.date.today().year
    prov = provas.Provas(o.dados, hoje, *fontes)
    a, papeis = prov.a, prov.papeis
    tarefas = em_casa(prov) + ([] if o.em_casa else fora_de_casa(a, papeis))
    if o.pessoa:
        quem = {q for q in a.mortos() if faltam.tem_nome([o.pessoa], " ".join(a.nomes(q)))}
        if not quem:
            sys.exit(f"\"{o.pessoa}\" não está entre as pessoas que já morreram desta família.")
        dela = quem | {2 * q for q in quem} | {2 * q + 1 for q in quem}
        for t in tarefas:
            t["ganho"] = {q: n for q, n in t["ganho"].items() if q in dela}
    quantos = max(o.quantos, 1)
    escolhidas = escolhe(tarefas, quantos, None if o.em_casa or o.pessoa else (quantos + 1) // 2)  # sobra lugar para procurar
    prontos = [pronto(a, t, papeis) for t in escolhidas]
    if o.json:
        if o.posicoes:
            for pronto_item, tarefa in zip(prontos, escolhidas):
                pronto_item["posicoes"] = tarefa["decide"]
        print(json.dumps(prontos, ensure_ascii=False, indent=1))
        return
    entrada = sum(1 for _ in arquivos.todos(CASA, ["entrada"])) if da_casa and not o.pessoa else 0
    guardadas = len(escolhe([t for t in tarefas if "papel" not in t], len(tarefas) + 1)) - sum("papel" not in t for t in escolhidas)
    sobram = 0 if o.em_casa or o.pessoa else len(papeis) - sum("papel" in t for t in escolhidas)
    print("\n".join(mostra(o.pessoa or a.titulo, prontos, sobram, max(guardadas, 0), entrada)))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
