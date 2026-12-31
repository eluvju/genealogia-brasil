#!/usr/bin/env python3
"""O e-mail pronto para perguntar ao cartório, ou à igreja, o que eles têm da sua família.

Perguntar antes de pagar: um e-mail só, com três a cinco registros, e quem atende diz livro, folha, número e preço. O
script junta o que falta na árvore por lugar e escreve o texto de modelos/PEDIDO-CERTIDAO.md já preenchido.

  python3 ferramentas/pedido.py                          de que lugares dá para pedir, e quantos registros há em cada um
  python3 ferramentas/pedido.py --lugar "Campinas"       o e-mail daquele lugar
  python3 ferramentas/pedido.py --pessoa "Bento Jatobá"  só os registros de uma pessoa
  python3 ferramentas/pedido.py --lugar Campinas --dados exemplo/arvore/dados

Lê minha-familia/arvore/dados/, arquivos.csv e buscas.csv. Não manda nada, não acessa a internet e não muda nenhum arquivo.
Gente viva não entra. O seu nome, o CPF e o endereço quem põe é você, só na hora de mandar.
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
import buscas  # noqa: E402
import faltam  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"
CNJ = "https://justicaaberta.cnj.jus.br/produtividade-e-localizacao-de-serventias-extrajudiciais"
GRAU = {1: "filho(a)", 2: "neto(a)", 3: "bisneto(a)", 4: "trineto(a)", 5: "tetraneto(a)"}
LARGO = 25  # busca em mais anos que isto o cartório não faz: primeiro estreite
IGREJA = {"nascimento": "Batismo", "casamento": "Casamento", "óbito": "Enterro ou óbito"}
CARTORIO = {"nascimento": "Nascimento", "casamento": "Casamento", "óbito": "Óbito"}


def grau(pos):
    n = pos.bit_length() - 1
    return GRAU.get(n, f"descendente ({n} gerações)")


def pais(a, pos):
    """Os pais que se conhecem e que já morreram: ajudam quem procura a não pegar um homônimo."""
    r = []
    for q in (2 * pos, 2 * pos + 1):
        d = a.dono(q)
        if d in a.p and d not in a.vivas and not a.e_fora(q) and a.p[d].get("nome") and a.p[q].get("nivel") != "pista":
            r.append(a.nome(d))
    return r


def anos(i):
    return f"em {i['de']}" if i["de"] == i["ate"] else f"entre {i['de']} e {i['ate']}"


def registro(a, i, casa):
    """Uma linha do e-mail."""
    pos, fato = i["pos"], i["fato"]
    par = pos ^ 1 if fato == "casamento" and pos > 1 and (pos ^ 1) in a.p and a.dono(pos ^ 1) not in a.vivas else None
    r = f"{(CARTORIO if casa == 'cartório' else IGREJA)[fato]} de {a.nome(pos)}" + (f" com {a.nome(par)}" if par else "")
    dos_pais = pais(a, pos) if fato != "casamento" else []
    if dos_pais:
        r += f", {'filha' if a.p[pos].get('sexo') == 'F' else 'filho' if a.p[pos].get('sexo') == 'M' else 'filho(a)'} de {' e '.join(dos_pais)}"
    r += f", {anos(i)}."
    vistas, outras = {nomes.limpo(a.nome(q)) for q in (pos, par) if q}, []
    for n in (n for q in (pos, par) if q for n in a.nomes(q)[1:]):
        if nomes.limpo(n) not in vistas:
            vistas.add(nomes.limpo(n))
            outras.append(n)
    return r + (f" O nome também aparece como {', '.join(outras)}." if outras else "")


def separa(a, papeis):
    """({(lugar, cartório ou igreja): [papéis]}, [(papel, por que ficou de fora)])."""
    grupos, fora = {}, []
    regioes = {str(x.get("nome")): str(x.get("regiao") or "") for x in a.lugares.values()}
    for i in papeis:
        lugar = faltam.janela(a, i["pos"], i["fato"])[3] or {"nome": ""}
        palpite = re.match(r"talvez em (.+)", lugar["nome"])  # no casamento: a terra da noiva e onde nasceu o filho
        lugares = [x for x in palpite[1].split(" ou ") if faltam.no_brasil({"regiao": regioes.get(x, "")}) is not None] if palpite else [lugar["nome"]] if faltam.no_brasil(lugar) is not None else []
        if not lugar["nome"]:
            fora.append((i, "falta o lugar"))
        elif not lugares:
            fora.append((i, "fora do Brasil: veja metodos/11-imigrantes.md"))
        elif not i["de"] or not i["ate"]:
            fora.append((i, "falta o ano"))
        elif i["ate"] - i["de"] > LARGO:
            fora.append((i, f"{i['ate'] - i['de']} anos para procurar é muito: estreite antes"))
        elif i["situacao"] == "achado":
            fora.append((i, "o diário diz que você já achou: guarde o papel"))
        else:
            casas = (["cartório"] if i["ate"] >= faltam.CIVIL else []) + (["igreja"] if i["de"] < faltam.CIVIL else [])
            for casa in casas:
                for um in lugares:
                    x = {**i, "talvez": bool(palpite)}
                    if len(casas) > 1:  # cada um procura só nos anos em que tinha livro
                        x.update({"de": max(i["de"], faltam.CIVIL)} if casa == "cartório" else {"ate": min(i["ate"], faltam.CIVIL - 1)})
                    grupos.setdefault((um, casa), []).append(x)
    return grupos, fora


def carta(a, lugar, casa, papeis):
    de, ate = min(i["de"] for i in papeis), max(i["ate"] for i in papeis)
    perto = min((i["pos"] for i in papeis), key=int.bit_length)
    partes = [x for x in a.nome(perto).split() if nomes.limpo(x) not in ("filho", "filha", "junior", "neto", "sobrinho", "segundo")]
    familia = partes[-1] if partes else a.nome(perto)
    r = [f"Assunto: Busca de registros da família {familia}, {f'de {de} a {ate}' if de != ate else f'de {de}'}", "",
         f"Bom dia. Sou {grau(perto)} de {a.nome(perto)} e pesquiso a história da minha família. "
         + ("Antes de pedir as certidões, gostaria" if casa == "cartório" else "Gostaria") + f" de saber quais destes registros estão nos livros {'do cartório' if casa == 'cartório' else 'da paróquia ou no arquivo da diocese'}:", ""]
    r += [f"{n}. {registro(a, i, casa)}" for n, i in enumerate(papeis, 1)]
    r.append("")
    if casa == "cartório":
        r.append("De cada um que acharem, peço livro, folha e número, o preço do inteiro teor e os documentos que preciso mandar. O registro traz os nomes dos avós?")
        r.append("Se o livro daquele ano estiver em outro cartório, agradeço se puderem dizer qual.")
    else:
        r.append("De cada um que acharem, peço livro e folha. É possível mandar foto do assento? Há algum custo?")
        r.append("Se os livros daqueles anos estiverem na cúria, agradeço o contato de lá.")
    return [*r, "", "Obrigado(a). [seu nome]"]


def mostra(a, lugar, casa, papeis, quantos):
    r = [f"===== {lugar}, {casa} =====", "", *carta(a, lugar, casa, papeis[:quantos]), "", "ANTES DE MANDAR (não faz parte do e-mail)"]
    so_indice = [n for n, i in enumerate(papeis[:quantos], 1) if i["situacao"] == "indice"]
    if so_indice:
        r.append(f"- {'O número' if len(so_indice) == 1 else 'Os números'} {', '.join(map(str, so_indice))} você já viu no índice. Ponha livro, folha e termo, se ele disser.")
    if any(i["talvez"] for i in papeis[:quantos]):
        r.append(f"- {lugar} é palpite em {', '.join(str(n) for n, i in enumerate(papeis[:quantos], 1) if i['talvez'])}: ninguém anotou onde foi.")
    r.append("- O registro pode estar de graça na internet. Veja antes: python3 ferramentas/links.py")
    r.append(f"- O lugar pode ter sido de outro município: python3 ferramentas/lugar.py \"{lugar}\" {papeis[0]['de']}")
    if casa == "cartório":
        r.append(f"- O e-mail do cartório está na consulta do CNJ: {CNJ}")
    if len(papeis) > quantos:
        r.append(f"- Há mais {len(papeis) - quantos} daqui. Mande em outro e-mail, depois da resposta: --quantos e --pular.")
    return r


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--lugar", help="a cidade do pedido")
    ap.add_argument("--pessoa", help="só os registros de uma pessoa")
    ap.add_argument("--quantos", type=int, default=5, help="quantos registros em cada e-mail (5)")
    ap.add_argument("--pular", type=int, default=0, help="pula os primeiros, que já foram em outro e-mail")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md. Sem ela, use modelos/PEDIDO-CERTIDAO.md.")
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    indice, diario = (arquivos.ler(CASA), buscas.ler(buscas.DIARIO)) if da_casa else ((), ())
    hoje = hoje or datetime.date.today().year
    a = faltam.Arvore(o.dados, hoje)
    papeis = faltam.da_arvore(o.dados, indice, diario, hoje)["papeis"]
    if o.pessoa:
        papeis = [i for i in papeis if any(q in a.p and q not in a.vivas and faltam.tem_nome([o.pessoa], " ".join(a.nomes(q))) for q in ((i["pos"], i["pos"] ^ 1) if i["fato"] == "casamento" else (i["pos"],)))]
        if not papeis:
            sys.exit(f"Não falta papel de \"{o.pessoa}\", ou o nome não está entre as pessoas que já morreram desta família.")
    grupos, fora = separa(a, papeis)
    if o.lugar:
        grupos = {k: v for k, v in grupos.items() if nomes.limpo(o.lugar) in nomes.limpo(k[0])}
        if not grupos:
            sys.exit(f"Nada para pedir em \"{o.lugar}\". Veja os lugares: python3 ferramentas/pedido.py")
    if o.lugar or o.pessoa:
        textos = [mostra(a, lugar, casa, v[max(o.pular, 0):], max(o.quantos, 1)) for (lugar, casa), v in grupos.items() if v[max(o.pular, 0):]]
        print("\n\n".join("\n".join(x) for x in textos) or ("Não há mais registros para pedir." if grupos else "Ainda não dá para pedir:"))
    else:
        print("DE ONDE DÁ PARA PEDIR\n" if grupos else "Ainda não dá para pedir nada.")
        for (lugar, casa), v in sorted(grupos.items(), key=lambda x: -len(x[1])):
            print(f"  {lugar}, {casa}: {len(v)} {'registro' if len(v) == 1 else 'registros'}")
        if grupos:
            print(f"\nO e-mail de um lugar: python3 ferramentas/pedido.py --lugar \"{max(grupos.items(), key=lambda x: len(x[1]))[0][0]}\"")
    if fora and not o.lugar:
        print("\nAINDA NÃO DÁ PARA PEDIR")
        for i, porque in fora[:12]:
            print(f"  {i['titulo']}: {porque}")
        if len(fora) > 12:
            print(f"  e mais {len(fora) - 12}")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
