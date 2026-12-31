#!/usr/bin/env python3
"""A mensagem pronta para o parente mais velho, com as perguntas que mais ajudam a sua árvore agora.

  python3 ferramentas/perguntas.py                       cinco perguntas, da família inteira
  python3 ferramentas/perguntas.py --lado mae            só do lado da sua mãe
  python3 ferramentas/perguntas.py --para "tia Zilda"    começa com "Oi, tia Zilda!"
  python3 ferramentas/perguntas.py --quantas 3 --pular 5 as três seguintes, para outro dia

Segue metodos/16-parente-mais-velho.md: poucas perguntas por vez, abertas e sem entregar a resposta. Se a árvore já tem um
nome que ainda é só palpite, a pergunta não diz qual é, e o script avisa você à parte. Só pergunta de quem já morreu.
Copie, mude o que quiser e mande você mesmo. Não envia nada, não muda nenhum arquivo e não acessa a internet.
"""
import argparse
import datetime
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import faltam  # noqa: E402
import monta  # noqa: E402

CASA = AQUI.parent / "minha-familia"
FRACO = {"familia", "pista", "provavel"}
LEMBRA = 4  # até os trisavós: mais longe que isso, quase ninguém vivo conheceu nem ouviu falar


def no_lado(pos, lado):
    return not lado or pos > 1 and bin(pos)[3] == {"pai": "0", "mae": "1"}[lado]


def da_pessoa(a, pos):
    """[(força, pergunta, aviso)] sobre uma pessoa. A menor força vem primeiro."""
    p, ela = a.p[pos], a.p[pos].get("sexo") == "F" or a.p[pos].get("sexo") != "M" and pos % 2 == 1
    nome, r = a.nome(pos), []
    pais = [(t, a.dono(q)) for t, q in (("pai", 2 * pos), ("mãe", 2 * pos + 1)) if not a.e_fora(q)]
    sem = [t for t, q in pais if not (a.p.get(q) or {}).get("nome")]
    palpite = [(t, q) for t, q in pais if (a.p.get(q) or {}).get("nome") and a.p[q].get("nivel") in FRACO and q not in a.vivas]
    if sem or palpite:
        quais = sem + [t for t, _ in palpite]
        pergunta = f"Como se chamavam os pais de {nome}? De onde eles eram?" if len(quais) == 2 else f"Como se chamava {'o' if quais[0] == 'pai' else 'a'} {quais[0]} de {nome}? De onde era?"
        aviso = "; ".join(f"{'o' if t == 'pai' else 'a'} {t} de {nome} está como {a.nome(q)}, sem papel que prove" for t, q in palpite)
        r.append((0 if sem else 1, pergunta, aviso))
    nasc, morte = (p.get(c) if isinstance(p.get(c), dict) else {} for c in ("nasc", "morte"))
    if not nasc.get("lugar"):
        r.append((2, f"Onde {nome} nasceu? {'Ela' if ela else 'Ele'} contava de que terra era a família?", ""))
    if not morte.get("lugar") or not faltam.ano(p.get("morte"), str(p.get("anos") or ""), morte=True)[0]:
        r.append((3, f"Onde e mais ou menos quando {nome} morreu? Em que cemitério está?", ""))
    if not monta.lista(p.get("irmaos")):
        r.append((4, f"Quem eram os irmãos de {nome}? Algum mudou de cidade?", ""))
    if pos > 1 and not any(faltam.CASOU.search(str(f.get("texto") or "")) for f in faltam.fatos_da_ficha(p)):
        r.append((5, f"Onde {nome} casou? {'Ela' if ela else 'Ele'} casou mais de uma vez?", ""))
    return r


def perguntas(a, lado=""):
    """[(pergunta, aviso)], das que destravam mais para as que destravam menos, com os assuntos misturados."""
    # quem ainda é palpite, e quem vem acima dele, fica para depois: perguntar por ele entrega a resposta
    palpite = {pos for pos in a.p if pos > 1 and a.p[pos].get("nivel") in FRACO}
    acima = lambda pos: any(pos >> k in palpite for k in range(pos.bit_length()))
    por_pessoa = [(pos, da_pessoa(a, pos)) for pos in a.mortos() if pos.bit_length() - 1 <= LEMBRA and no_lado(pos, lado) and not acima(pos)]
    todas = sorted((n, forca, pos, texto, aviso) for pos, lista in por_pessoa for n, (forca, texto, aviso) in enumerate(lista))
    # a primeira de cada pessoa, das gerações mais perto; depois a segunda de cada uma
    todas.sort(key=lambda x: (x[0], x[1] > 1, x[2].bit_length(), x[1], x[2]))
    pais, outras = ([(texto, aviso) for _, forca, _, texto, aviso in todas if (forca < 2) == e] for e in (True, False))
    gerais = ["Alguém da família foi registrado depois de grande, ou com outra data?", "Alguém mudou de nome ou de sobrenome? Tinha apelido que todo mundo usava?", "Quem guarda as certidões e as fotos antigas?"]
    gerais, r = [(g, "") for g in gerais], []
    while pais or outras or gerais:  # cinco perguntas iguais cansam: três de pais, uma de outra coisa e uma da família toda
        for lista_, quantas in ((pais, 3), (outras, 1), (gerais, 1)):
            r += lista_[:quantas]
            del lista_[:quantas]
    return r


def mensagem(lista, para):
    ola = f"Oi, {para}!" if para else "Oi!"
    return [ola + " Estou montando a história da nossa família, e você pode me ajudar com umas coisas. Pode responder por áudio, do jeito que lembrar:", "",
            *(f"{n}. {t}" for n, (t, _) in enumerate(lista, 1)), "", "Se não lembrar, tudo bem. Se lembrar de outra coisa amanhã, me conta!"]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--lado", choices=["pai", "mae"], help="só um lado da família")
    ap.add_argument("--para", default="", help="como você chama a pessoa")
    ap.add_argument("--quantas", type=int, default=5, help="quantas perguntas (5)")
    ap.add_argument("--pular", type=int, default=0, help="pula as que você já mandou")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Ainda sem árvore? Há perguntas prontas em modelos/PERGUNTAS.md.")
    todas = perguntas(faltam.Arvore(o.dados, hoje or datetime.date.today().year), o.lado)
    agora = todas[max(o.pular, 0):][:max(o.quantas, 1)]
    if not agora:
        sys.exit(f"Só há {len(todas)} perguntas. Diminua o --pular.")
    print("\n".join(mensagem(agora, " ".join(o.para.split()))))
    print("\n" + "-" * 40 + "\nDaqui para baixo é só para você:")
    avisos = [x for _, x in agora if x]
    if avisos:
        print("\n".join(["- Não entregue a resposta. Na árvore, por enquanto:", *(f"    {x}" for x in avisos)]))
    falta = len(todas) - max(o.pular, 0) - len(agora)
    if falta > 0:
        print(f"- Há mais {falta}. Para outro dia: --pular {max(o.pular, 0) + len(agora)}")
    print("- Anote a resposta como foi dita, com o dia. Onde cruzar cada uma: metodos/16-parente-mais-velho.md")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
