#!/usr/bin/env python3
"""Os filhos que podem estar faltando em cada casal: os buracos entre um irmão e outro, e em que anos procurar.

  python3 ferramentas/filhos.py                           os casais com espaço para mais filhos, do maior buraco ao menor
  python3 ferramentas/filhos.py --pessoa "Rita Curió"     só o casal dela
  python3 ferramentas/filhos.py --buraco 3                conta como buraco a partir de 3 anos sem filho (o normal é 4)
  python3 ferramentas/filhos.py --dados exemplo/arvore/dados

Para que serve: o batismo de um irmão diz os mesmos pais, e às vezes diz os quatro avós que faltam no do seu antepassado. Onde
a família era grande e os filhos vinham de dois em dois anos, cinco anos sem ninguém são um bom lugar para procurar.

Ele olha também antes do primeiro e depois do último filho, dentro da idade em que a mãe podia ter filhos (15 a 47), da data
do casamento e da morte de cada um. É conta, e não prova de que houve outro filho: o casal pode ter perdido bebês sem
registro, ter morado em outro lugar ou ter parado ali. Lê minha-familia/arvore/dados/, não muda nenhum arquivo e não acessa a
internet. Casal com filho vivo na linha direta fica de fora.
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
MAE = (15, 47)
SEM_PASSAR = 12  # não adianta mandar procurar vinte anos de livro de uma vez


def dos_dois(a, filho):
    """[(ano, nome, é da linha direta?)] dos filhos do casal com ano de nascimento, quantos ficaram sem ano e quantos podem estar vivos."""
    p, r, sem_ano, vivos = a.p[filho], [], 0, 0
    n = faltam.ano(p.get("nasc"), p.get("anos"))[0]
    if n:
        r.append((n, a.nome(filho), True))
    else:
        sem_ano += 1
    for i in monta.lista(p.get("irmaos")):
        if not isinstance(i, dict) or not i.get("nome") or i.get("lado"):  # meio-irmão é de outro casal
            continue
        nasceu, morreu = nomes.anos_do_resumo(i.get("anos"))
        nasceu = nasceu or faltam.ano(i.get("nasc"), i.get("anos"))[0]
        if i.get("vivo") is True or nasceu and not morreu and nasceu > a.hoje - nomes.VIVO:
            vivos += 1
            continue
        if nasceu:
            r.append((nasceu, str(i["nome"]), False))
        else:
            sem_ano += 1
    return sorted(set(r)), sem_ano, vivos


def casal(a, filho):
    """O que se sabe do casal, ou None quando não dá para fazer a conta."""
    crias, sem_ano, vivos = dos_dois(a, filho)
    pai, mae = (a.dono(2 * filho + i) for i in (0, 1))
    tem = [q for q in (pai, mae) if q in a.p]
    if not crias or not tem or any(q in a.vivas for q in tem):
        return None
    def morte(q):
        """(primeiro, último) ano em que pode ter morrido. "Depois de 1883" não tem o último."""
        return auditar._limites_data(a.p[q].get("morte"), a.p[q].get("anos"), "morte")[3:] if q in a.p else (None, None)

    n_mae, aprox = faltam.ano(a.p[mae].get("nasc"), a.p[mae].get("anos")) if mae in a.p else (None, False)
    (mae_vivia, m_mae), (pai_vivia, m_pai) = morte(mae), morte(pai)
    de, ate, _, _ = faltam.janela(a, 2 * filho, "casamento") if pai in a.p else faltam.janela(a, mae, "casamento")
    casou = de if de and de == ate else None
    folga = 5 if aprox else 0
    comeco = [x for x in (casou, n_mae and n_mae + MAE[0] - folga) if x]
    fim = [x for x in (n_mae and n_mae + MAE[1] + folga, m_mae, m_pai and m_pai + 1) if x]
    fim = fim or [x for x in (mae_vivia, pai_vivia) if x]  # só há "depois de": vai até o ano em que ainda viviam
    lugar = next((a.lugar(x["nasc"]["lugar"]) for x in [a.p[filho]] if isinstance(x.get("nasc"), dict) and x["nasc"].get("lugar")), None)
    return {"filho": filho, "pais": tem, "crias": crias, "sem_ano": sem_ano, "vivos": vivos, "casou": casou, "lugar": lugar,
            "comeco": max(comeco) if comeco else None, "fim": min(fim) if fim else None}


def buracos(c, minimo):
    """[(de, até, frase)]: anos em que cabia mais um filho."""
    anos, r = [x[0] for x in c["crias"]], []
    if c["comeco"] and anos[0] - c["comeco"] >= minimo - 1:
        r.append((max(c["comeco"], anos[0] - SEM_PASSAR), anos[0] - 1, f"antes de {c['crias'][0][1]}"))
    for (x, quem, _), (y, outro, _) in zip(c["crias"], c["crias"][1:]):
        if y - x >= minimo:
            r.append((x + 1, y - 1, f"entre {quem} e {outro}"))
    if c["fim"] and c["fim"] - anos[-1] >= minimo - 1:
        r.append((anos[-1] + 1, min(c["fim"], anos[-1] + SEM_PASSAR), f"depois de {c['crias'][-1][1]}"))
    return r


def todos(a, minimo):
    r, vistos = [], {}
    for filho in a.mortos():
        c = casal(a, filho)
        if not c:
            continue
        ja = vistos.setdefault(tuple(c["pais"]), c)
        if ja is not c:  # primos que casaram: o casal está em dois ramos, e cada um traz um filho
            ja["crias"] = sorted({x[:2]: x for x in [*c["crias"], *ja["crias"]]}.values(), key=lambda x: x[0])
            ja["sem_ano"], ja["vivos"] = max(ja["sem_ano"], c["sem_ano"]), max(ja["vivos"], c["vivos"])
    for c in vistos.values():
        c["buracos"] = buracos(c, minimo)
        if c["buracos"]:
            r.append(c)
    # buraco entre dois irmãos vale mais do que a beirada, que depende de a família ter continuado no lugar
    return sorted(r, key=lambda c: (-max((ate - de + 1 for de, ate, onde in c["buracos"] if onde.startswith("entre")), default=0), c["filho"]))


def sem_vivos(a, pasta):
    """A regra da página: o nome de quem pode estar vivo não sai em nenhum texto."""
    vivos, mortos = monta.quem_vive(pasta, a.hoje)
    lugares = {str(v) for x in a.lugares.values() for v in (x.get("nome"), x.get("regiao")) if v}
    return monta.Esconde({n: s for n, s in vivos.items() if n not in mortos}, mortos, lugares).texto


def conta(a, c):
    r = ["  " + " e ".join(a.nome(q) for q in c["pais"]) + (f", casados em {c['casou']}" if c["casou"] else "")]
    r.append("      filhos na árvore: " + ", ".join(f"{quem} ({ano})" for ano, quem, _ in c["crias"]) + (f", e mais {c['sem_ano']} sem ano" if c["sem_ano"] else ""))
    for de, ate, onde in c["buracos"]:
        r.append(f"      procure de {de} a {ate}, {onde}" if de != ate else f"      procure em {de}, {onde}")
    if c["sem_ano"]:
        r.append("      um dos filhos sem ano pode ser quem falta: descubra a data dele primeiro")
    if c["vivos"]:
        r.append(f"      há {'um filho que pode' if c['vivos'] == 1 else str(c['vivos']) + ' filhos que podem'} estar vivo{'s' if c['vivos'] > 1 else ''}, e a data não entra na conta: veja se não é quem preenche o buraco")
    de = c["buracos"][0][0]
    r.append(f"      onde: {faltam.onde('nascimento', de, c['buracos'][-1][1], c['lugar'])}" + (f". Lugar: {c['lugar']['nome']}" if c["lugar"] else ""))
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--pessoa", help="só o casal desta pessoa")
    ap.add_argument("--buraco", type=int, default=4, help="anos entre dois filhos para contar como buraco (4)")
    ap.add_argument("--quantos", type=int, default=10, help="quantos casais mostrar (10)")
    o = ap.parse_args(argv)
    if o.buraco < 2:
        sys.exit("--buraco começa em 2: menos que isso é o espaço normal entre dois filhos.")
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    a = faltam.Arvore(o.dados, hoje or datetime.date.today().year)
    lista = todos(a, o.buraco)
    if o.pessoa:
        lista = [c for c in lista if any(faltam.tem_nome([n], o.pessoa) or faltam.tem_nome([o.pessoa], n) for q in c["pais"] for n in a.nomes(q))]
    if not lista:
        print(f"{a.titulo}: nenhum buraco de {o.buraco} anos" + (f' no casal de "{o.pessoa}"' if o.pessoa else "") + ". A conta só enxerga filho com ano de nascimento.")
        return
    r = [f"{a.titulo}: casais em que cabia mais um filho: {len(lista)}", ""]
    for c in lista if o.pessoa else lista[:max(o.quantos, 1)]:
        r += conta(a, c)
    if not o.pessoa and len(lista) > o.quantos:
        r.append(f"\nHá mais {len(lista) - o.quantos}. Veja com --quantos {len(lista)}")
    r += ["", "Procure pelos nomes dos pais, sem o nome da criança: python3 ferramentas/links.py dá o endereço.",
          "É conta, e não prova: o casal pode ter perdido bebês sem registro, ou ter mudado de lugar."]
    print("\n".join(map(sem_vivos(a, o.dados), r)))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
