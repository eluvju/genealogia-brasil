#!/usr/bin/env python3
"""A peneira antes do FamilySearch: o que já está firme para ajudar também as outras famílias, e o que ainda não pode ir.

A árvore de lá é uma só para todo mundo. Dado certo com fonte ajuda parente que você nem conhece; dado errado se espalha.
Cada pessoa só fica pronta depois de passar por três portas:

  1. a conta      já morreu, tem papel lido que diz o parentesco, as datas fecham, nada discorda e nada pesa contra
  2. a releitura  alguém lê a imagem de novo, sem saber a resposta, e o que leu bate com a árvore
  3. a procura    já se olhou se outro parente fez a ficha

  python3 ferramentas/verificar.py                       quem está pronto, o que falta e quem ficou barrado, com o motivo
  python3 ferramentas/verificar.py reler "NOME"          que papel abrir e o que responder. Não diz a resposta
  python3 ferramentas/verificar.py leu "NOME" --nome "como está no papel" --filho "NOME" --ano 1880 --quem "segundo agente"
  python3 ferramentas/verificar.py procurei "NOME" --nao-existe        ou --codigo CÓDIGO, se já havia ficha

Mudou o dado ou o papel? A verificação perde a validade, e a pessoa volta para a fila. Só escreve em
minha-familia/verificacoes.csv. Não acessa a internet e não envia nada: quem está pronto ainda espera o sim da pessoa, e aí o
texto de cada campo sai de ferramentas/lancar.py. Gente viva e pista nunca entram.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import auditar  # noqa: E402
import buscas  # noqa: E402
import comparar  # noqa: E402
import lancar  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402
import provas  # noqa: E402
import tabela_csv  # noqa: E402

CASA = AQUI.parent / "minha-familia"
COLUNAS = ["dia", "pessoa", "passo", "papel", "quem", "resultado", "marca"]
BATE, NAO_HA = "bate", "não existe ficha"


def sons(nome):
    """O nome inteiro, palavra por palavra pelo som, sem tirar "Filho" nem "de Jesus"."""
    # nomes.palavras larga o que vem em minúscula, e "Bento Tomé filho" passaria por "Bento Tomé"
    return [buscas.som(x) for x in nomes.palavras(" ".join(x[:1].upper() + x[1:] for x in (nome or "").split()))]


class Peneira:
    def __init__(self, pasta, registro, hoje=None, diario=""):
        self.pasta, self.registro, self.hoje = Path(pasta), Path(registro), hoje or datetime.date.today().year
        self.fila = lancar.Fila(pasta, diario, self.hoje)
        self.prov = provas.Provas(pasta, self.hoje)
        self.a = self.prov.a
        r = auditar.auditar(pasta, self.hoje)
        self.contas = [*r["erros"], *r["avisos"]]
        self.feitas = tabela_csv.ler(self.registro, COLUNAS, COLUNAS, "marca")

    # ---------- porta 1: a conta ----------

    def papeis(self, pos):
        """Os papéis lidos que provam a pessoa, um de cada fato. Quando o filho está vivo, a ligação não é pública: basta ela estar no papel."""
        servem, c = [], self.a.dono(pos >> 1)
        if c not in self.a.vivas and c in self.a.p and pos > 1:
            for d, y, x in self.prov.ligados.get(c, []):
                e_ela, ressalva = self.prov.e_ela(pos, x)
                if e_ela and provas.mulher(x) == (pos % 2 == 1) and self.prov.achado(d, y, x, ressalva)["firme"]:
                    servem.append(id(d))
        else:
            servem = [k for k, d in self.prov.citam.get(pos, {}).items() if provas.leitura(d)[1]]
        # papel do nascimento ou do casamento de gente viva não vai para a ficha de ninguém
        return [d for d in self.a.docs if id(d) in servem and d.get("slug") in self.fila.docs and monta.ano_de(d.get("ano"))]

    def filho(self, pos):
        c = self.a.dono(pos >> 1)
        return c if pos > 1 and c in self.a.p and c not in self.a.vivas else None

    def barra(self, pos):
        """Os motivos que impedem a pessoa de ir, sem ninguém precisar abrir a imagem."""
        p, r = self.a.p[pos], []
        if p.get("nivel") not in ("provado", "certo"):
            r.append("o parentesco ainda não está provado")
        if not self.papeis(pos):
            r.append(f"nenhum papel lido diz que {self.a.nome(self.filho(pos))} é {'filha' if self.a.p[self.filho(pos)].get('sexo') == 'F' else 'filho'} desta pessoa" if self.filho(pos) else "nenhum papel lido traz esta pessoa")
        if self.filho(pos):
            passo = self.prov.passo(pos)
            r += [f"um papel discorda: {x}" for x in passo["discorda"]]
        prova = p.get("passo") if isinstance(p.get("passo"), dict) else {}
        if prova.get("contra"):
            r.append(f"pesa contra: {self.fila.limpo(prova['contra'])}")
        if p.get("alerta"):
            r.append(f"há um alerta na ficha: {self.fila.limpo(p['alerta'])}")
        # a mensagem de auditar.py começa pela posição, e a do filho diz também a do pai
        r += [f"a conta não fecha: {self.fila.limpo(re.sub(r'^pos [0-9]+ ?:? ?', '', x))}" for x in self.contas if re.match(rf"pos {pos}\b", x)]
        return r

    # ---------- portas 2 e 3: a releitura e a procura ----------

    def marca(self, pos, d=None):
        """O retrato do que foi verificado. Se um destes dados mudar, a verificação antiga não vale mais."""
        p, c = self.a.p[pos], self.filho(pos)
        retrato = [p.get(k) for k in ("nome", "outros_nomes", "nasc", "morte", "anos")] + ([d.get(k) for k in ("slug", "ano", "tipo", "link", "foto", "papeis", "transcricao")] + [c and self.a.nomes(c)] if d else [])
        return hashlib.sha256(json.dumps(retrato, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def ultima(self, passo, marca):
        return next((x["resultado"] for x in reversed(self.feitas) if x["passo"] == passo and x["marca"] == marca), "")

    def situacao(self, pos):
        """("pronto", "reler", "procurar" ou "barrado", [o que dizer])"""
        motivos = self.barra(pos)
        if motivos:
            return "barrado", motivos
        lidas = [(d, self.ultima("releitura", self.marca(pos, d))) for d in self.papeis(pos)]
        ruins = [f"a releitura de {self.prov.titulo(d)} não bateu: {x}" for d, x in lidas if x and x != BATE]
        if ruins:
            return "barrado", ruins
        if not any(x == BATE for _, x in lidas):
            return "reler", [self.prov.titulo(lidas[0][0])]
        if not self.fila.codigo(pos) and not self.ultima("procura", self.marca(pos)):
            return "procurar", ["ver se outro parente já fez a ficha"]
        return "pronto", [self.prov.titulo(d) for d, x in lidas if x == BATE]

    def tem_o_que_levar(self, pos):
        return bool(self.fila.faltam(pos))

    def compara(self, pos, d, nome, filho, ano):
        """[o que não bateu]. Não diz o que a árvore tem, para a próxima leitura também ser às cegas."""
        r = []
        # A chave de comparar.py tira o que pode não ser sobrenome: em "Bento Tomé" e "Maria de Jesus" não sobra nenhum.
        # O nome inteiro igual, palavra por palavra pelo som, vale. "Bento Tomé Filho" não é "Bento Tomé".
        inteiro = len(sons(nome)) > 1 and any(sons(nome) == sons(n) for n in self.a.nomes(pos))
        if not inteiro and comparar.bate([comparar.chave(nome)], [comparar.chave(n) for n in self.a.nomes(pos)]) < 2:
            r.append("o nome da pessoa")
        c = self.filho(pos)
        if c and comparar.bate([comparar.chave(filho or "")], [comparar.chave(n) for n in self.a.nomes(c)]) < 1:
            r.append("o nome do filho ou da filha")
        if ano != monta.ano_de(d.get("ano")):
            r.append("o ano do papel")
        return r

    def anota(self, pos, passo, papel, quem, resultado, marca):
        with tabela_csv.trava(self.registro):
            linhas = tabela_csv.ler(self.registro, COLUNAS, COLUNAS, "marca")
            linhas.append(dict(zip(COLUNAS, (datetime.date.today().strftime("%d/%m/%Y"), self.a.nome(pos), passo, papel, " ".join(quem.split()), resultado, marca))))
            tabela_csv.gravar(self.registro, linhas, COLUNAS)
        self.feitas = linhas


# ---------- o que a pessoa lê ----------

def aspas(x):
    """O nome vem da árvore, que pode ser de outra pessoa: não pode virar comando."""
    return '"' + re.sub(r'["`$\\!]', "", " ".join(str(x).split())) + '"'


def mostra(pen, quantos):
    grupos = {"pronto": [], "procurar": [], "reler": [], "barrado": []}
    for pos in pen.fila.pessoas:
        if pen.tem_o_que_levar(pos):
            s, diz = pen.situacao(pos)
            grupos[s].append((pos, diz))
    n = sum(map(len, grupos.values()))
    r = [f"{pen.a.titulo}: {n} {'pessoa tem' if n == 1 else 'pessoas têm'} algo que pode ajudar outras famílias.", ""]
    titulos = {"pronto": "PASSARAM NAS TRÊS PORTAS. Mostre a lista e espere o sim", "procurar": "FALTA VER SE A FICHA JÁ EXISTE", "reler": "FALTA A SEGUNDA LEITURA DA IMAGEM", "barrado": "NÃO VÃO, POR ENQUANTO"}
    comandos = {"pronto": "lancar.py ficha {}", "procurar": "verificar.py procurei {} --nao-existe", "reler": "verificar.py reler {}"}
    for s, titulo in titulos.items():
        if grupos[s]:
            r.append(f"{titulo}: {len(grupos[s])}")
            for pos, diz in grupos[s][:quantos]:
                r.append(f"  {pen.fila.quem(pos)}")
                r += [f"     {x}" for x in diz[:3]] + ([f"     e mais {len(diz) - 3} {'motivo' if len(diz) == 4 else 'motivos'}"] if len(diz) > 3 else [])
            if len(grupos[s]) > quantos:
                r.append(f"  e mais {len(grupos[s]) - quantos}. Para ver: --quantos {len(grupos[s])}")
            if s in comandos:
                r.append(f"  Próximo passo: python3 ferramentas/{comandos[s].format(aspas(pen.a.nome(grupos[s][0][0])))}")
            r.append("")
    return [*r, "Nada foi enviado. A peneira diminui o erro, e não acaba com ele: papel de homônimo passa pela conta. Olhe lugar, cônjuge e idade antes do sim."]


def pedido(pen, pos, d):
    """O que o segundo leitor recebe. Sem o nome do filho, sem o ano e sem a transcrição: quem sabe a resposta lê a resposta."""
    ela, filho = pen.a.p[pos].get("sexo") == "F", pen.filho(pos)
    link = "" if d.get("foto") else str(d.get("link") or "")
    perguntas = [f"Que nome tem a pessoa que aparece como {provas_papel(pen, pos, d)}? Escreva como está.", *([f"De quem {'ela é mãe' if ela else 'ele é pai'}, segundo o papel?"] if filho else []), "De que ano é o papel?"]
    r = ["RELEITURA ÀS CEGAS", "Passe só esta parte para quem vai ler. Melhor outra pessoa, ou um agente que não viu a pesquisa:", "",
         f"  Leia inteiro {'o papel em ' + link if link else 'o papel da imagem que vai junto'}, sem consultar a árvore, e responda:",
         *(f"  {n}. {x}" for n, x in enumerate(perguntas, 1)), "  Não dá para ler? Diga que não dá. Não complete.", ""]
    imagem = f"{d['foto']}" if d.get("foto") else "" if link else f"a do papel \"{pen.prov.titulo(d)}\""
    r += [f"A imagem é {imagem}. O nome do arquivo costuma entregar a resposta: mande uma cópia com outro nome.", ""] if imagem else []
    do_filho = ' --filho "..."' if filho else ""
    return r + ["Depois, anote o que ele respondeu, sem corrigir:",
                f"  python3 ferramentas/verificar.py leu {aspas(pen.a.nome(pos))} --papel {aspas(d['slug'])} --nome \"...\"{do_filho} --ano ... --quem \"quem leu\""]


def provas_papel(pen, pos, d):
    """"pai", "mãe do noivo": o lugar da pessoa no papel, sem nome de ninguém."""
    x = next((x for x in d["papeis"] if x["quem"] == pos), None)
    t = re.sub(r"^[oa]s? ", "", nomes.limpo(x["papel"])) if x else ""
    simples = re.match(r"(?:pai|mae|avo|noiv[oa]|batizad[oa]|falecid[oa]|viuv[oa]|declarante|testemunha|espos[oa]|chefe)\b(?: d[aeo] (?:noiv[oa]|batizad[oa]|falecid[oa]|crianca|registrad[oa]))?", t)
    return {"mae": "mãe", "avo": "avó" if pos % 2 else "avô"}.get(simples[0], simples[0].replace("mae ", "mãe ").replace("viuv", "viúv")) if simples else ("mãe" if pos % 2 else "pai")


def abre(o, hoje):
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Monte a árvore antes: ferramentas/arvore/README.md")
    diario = CASA / "LANCAMENTOS.md" if o.dados.resolve() == (CASA / "arvore" / "dados").resolve() else None
    return Peneira(o.dados, o.registro, hoje, diario.read_text("utf-8-sig") if diario and diario.is_file() else "")


def escolhe(pen, o):
    """(posição, papel) de quem pode ser relido. Quem está barrado pela conta volta com o motivo."""
    pos = pen.fila.acha(o.pessoa)
    motivos = pen.barra(pos)
    if motivos:
        sys.exit("\n".join([f"{pen.a.nome(pos)} ainda não pode ir:", *(f"  {x}" for x in motivos)]))
    docs = pen.papeis(pos)
    if o.papel:
        docs = [d for d in docs if d["slug"] == o.papel]
        if not docs:
            sys.exit(f"\"{o.papel}\" não é um papel que prova esta pessoa. Servem: {', '.join(d['slug'] for d in pen.papeis(pos))}.")
    return pos, docs[0]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    comum.add_argument("--registro", type=Path, default=CASA / "verificacoes.csv", help="onde ficam as verificações")
    sub = ap.add_subparsers(dest="cmd", metavar="o que fazer")
    ver = sub.add_parser("ver", parents=[comum], help="quem está pronto, o que falta e quem ficou barrado")
    ver.add_argument("--quantos", type=int, default=10, help="quantas pessoas mostrar em cada grupo (10)")
    reler = sub.add_parser("reler", parents=[comum], help="o pedido para o segundo leitor, sem a resposta")
    leu = sub.add_parser("leu", parents=[comum], help="anota o que o segundo leitor leu, e compara")
    fez = sub.add_parser("procurei", parents=[comum], help="anota se a ficha já existe")
    for x in (reler, leu, fez):
        x.add_argument("pessoa", help="o nome, ou o número da posição")
    for x in (reler, leu):
        x.add_argument("--papel", help="qual papel, quando há mais de um")
    leu.add_argument("--nome", required=True, help="o nome da pessoa, como está no papel")
    leu.add_argument("--filho", help="de quem ela é pai ou mãe, como está no papel")
    leu.add_argument("--ano", required=True, type=int, help="o ano do papel")
    leu.add_argument("--quem", required=True, help="quem leu")
    qual = fez.add_mutually_exclusive_group(required=True)
    qual.add_argument("--nao-existe", action="store_true", help="procurou, e ninguém fez a ficha")
    qual.add_argument("--codigo", help="o código da ficha que já existe")
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("ver", "reler", "leu", "procurei", "-h", "--help"):
        argv.insert(0, "ver")
    o = ap.parse_args(argv)
    pen = abre(o, hoje)
    if o.cmd == "ver":
        print("\n".join(mostra(pen, max(o.quantos, 1))))
        return
    if o.cmd == "procurei":
        pos = pen.fila.acha(o.pessoa)
        codigo = (o.codigo or "").strip().upper()
        if codigo and not lancar.CODIGO.fullmatch(codigo):
            sys.exit(f"\"{o.codigo}\" não parece código do FamilySearch, que tem letras e números com um traço no meio.")
        pen.anota(pos, "procura", "", "", f"já existe: {codigo}" if codigo else NAO_HA, pen.marca(pos))
        print(f"Anotado. {'Compare as duas fichas antes de mexer, e leve só o que falta nela: roteiro ja-existe.' if codigo else 'Só crie a ficha depois do sim da pessoa.'}")
        return
    pos, d = escolhe(pen, o)
    if o.cmd == "reler":
        print("\n".join(pedido(pen, pos, d)))
        return
    if pen.filho(pos) and not o.filho:
        sys.exit("Falta --filho: de quem a pessoa é pai ou mãe, segundo o papel?")
    erros = pen.compara(pos, d, o.nome, o.filho, o.ano)
    pen.anota(pos, "releitura", d["slug"], o.quem, BATE if not erros else ", ".join(erros), pen.marca(pos, d))
    if erros:
        print(f"NÃO BATEU: {', '.join(erros)}. {pen.a.nome(pos)} fica barrada na peneira até alguém resolver.\nAbra a imagem de novo. Se o erro é da árvore, corrija lá: a verificação recomeça sozinha. Se foi da leitura, peça outra.")
        return
    s, _ = pen.situacao(pos)
    print(f"Bateu. {pen.a.nome(pos)}: " + {"procurar": "agora veja se a ficha já existe (roteiro ja-existe).", "pronto": "passou nas três portas. Mostre à pessoa e espere o sim."}.get(s, "ainda há outro papel que não bateu."))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
