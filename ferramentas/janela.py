#!/usr/bin/env python3
"""Em que anos procurar o nascimento e a morte de quem não tem data, com todas as pistas da árvore cruzadas.

  python3 ferramentas/janela.py                           quem está sem data certa, do período mais curto ao mais longo
  python3 ferramentas/janela.py --pessoa "Bento Jatobá"   uma pessoa, com todas as pistas
  python3 ferramentas/janela.py --dados exemplo/arvore/dados

Cada papel aperta um pouco o período: a idade escrita em uma lista de navio, o ano em que a pessoa foi madrinha, o filho mais
velho e o mais novo, a mãe que já tinha morrido. O script junta tudo isso, sobe e desce pela árvore (a data do avô aperta a do
pai, que aperta a do filho) e diz o período que sobra e que pista fez cada ponta. Quando duas pistas não cabem juntas, ele
avisa: uma delas está errada, ou são duas pessoas.

As contas são folgadas de propósito: mãe de 12 a 52 anos, pai de 14 a 80, vida de até 105, e 5 anos de erro na idade escrita.
O período diz onde procurar primeiro. Não é data e não entra na ficha. Lê minha-familia/arvore/dados/, não muda nenhum
arquivo e não acessa a internet. Gente viva fica de fora.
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
import faltam  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"
MAE, PAI = (12, 52), (14, 80)
VIDA, REGUA, ADULTO = 105, 5, 12
IDADE = re.compile(r"(?<![\d/])(\d{1,3})\s+anos?\b(?!\s+(?:depois|antes|mais|de (?:casad|servi|trabalh)))", re.I)
DE_ADULTO = re.compile(r"\b(?:noiv[oa]|espos[oa]|marido|mulher|pai|m[ãa]e|av[óô]|padrinho|madrinha|testemunha|declarante|vi[úu]v[oa]|chefe|eleitor|s[óo]gr[oa]|vendedor|comprador)", re.I)
# "filho do inventariado" e "viúva do finado Bento" falam da morte de outra pessoa: depois de "de", "do" e "da" não vale
JA_MORTO = re.compile(r"(?<!\bd[aeo] )(?<!\bd[ao]s )(?:j[áa] (?:era |estava )?(?:falecid|defunt|mort)|\bfinad[oa]|\bherança d|\binventariad)", re.I)
O_FALECIDO = faltam.FATOS["óbito"][1]
O_BATIZADO = faltam.FATOS["nascimento"][1]
DEPOIS_DA_MORTE = re.compile(r"invent[áa]ri|partilha|missa|necrol", re.I)


class Contas:
    """Para cada pessoa, o menor e o maior ano possível do nascimento e da morte, com a pista de cada ponta."""

    def __init__(self, a):
        self.a, self.quem = a, a.mortos()
        self.r = {(q, o): {"de": None, "ate": None, "pistas": []} for q in self.quem for o in "NM"}
        self.briga = []
        for q in self.quem:
            self.da_ficha(q)
        self.dos_papeis()
        self.pela_familia()

    def pista(self, q, o, de=None, ate=None, porque=""):
        """Aperta o período, se a pista aperta. Devolve se mudou alguma coisa."""
        x, mudou = self.r[q, o], False
        novo_de = de is not None and (x["de"] is None or de > x["de"][0])
        novo_ate = ate is not None and (x["ate"] is None or ate < x["ate"][0])
        if novo_de and x["ate"] and de > x["ate"][0] or novo_ate and x["de"] and ate < x["de"][0]:
            outra = x["ate"][1] if novo_de and x["ate"] and de > x["ate"][0] else x["de"][1]
            if not any(b[0] == q and b[1] == o for b in self.briga):
                self.briga.append((q, o, porque, outra))
            return False
        if novo_de:
            x["de"], mudou = (de, porque), True
        if novo_ate:
            x["ate"], mudou = (ate, porque), True
        if mudou:
            x["pistas"].append((de, ate, porque))
        return mudou

    def da_ficha(self, q):
        p = self.a.p[q]
        for o, k in (("N", "nasc"), ("M", "morte")):
            bloco = p.get(k)
            # "morreu antes de 1921" não diz desde quando: a conta de auditar.py respeita antes, depois e entre
            ano, aprox, _, de, ate = auditar._limites_data(bloco, p.get("anos"), k)
            if ano:
                dito = str((bloco.get("texto") if isinstance(bloco, dict) else bloco) or "")
                dito = (dito if monta.ano_de(dito) else auditar._pedaco_anos(p.get("anos"), k)).strip(" ,;.")
                self.pista(q, o, de, ate, "está na ficha" if not aprox else f"a ficha diz por volta de {ano}" if (de, ate) == (ano - REGUA, ano + REGUA) else f'a ficha diz "{dito}"')
        for f in faltam.fatos_da_ficha(p):
            ano, texto = monta.ano_de(f.get("ano")), str(f.get("texto") or "")
            if not ano or re.match(r"(?:nasc|é batiz|morr|falec|é sepult|é enterr)", texto, re.I):
                continue
            if DEPOIS_DA_MORTE.search(texto):
                continue
            casou = faltam.CASOU.search(texto)
            self.vivia(q, ano, f"{texto.rstrip('.')} ({ano})", adulto=bool(casou))

    def vivia(self, q, ano, porque, adulto=False):
        self.pista(q, "N", None, ano - (ADULTO if adulto else 0), porque)
        self.pista(q, "M", ano, None, porque)

    def dos_papeis(self):
        for d in self.a.docs:
            ano, titulo = monta.ano_de(d.get("ano")) or monta.ano_de(d.get("data")), str(d.get("titulo") or "papel sem título")
            if not ano:
                continue
            titulo += "" if str(ano) in titulo else f" ({ano})"
            for x in monta.lista(d.get("papeis")):
                if not isinstance(x, dict) or not isinstance(x.get("pos"), int):
                    continue
                q, papel = self.a.dono(x["pos"]), str(x.get("papel") or "")
                if (q, "N") not in self.r:
                    continue
                idade = IDADE.search(papel)
                if idade and int(idade[1]) <= VIDA:
                    n = int(idade[1])
                    self.pista(q, "N", ano - n - REGUA, min(ano - n + REGUA, ano), f"{titulo} dá {n} anos")
                if O_FALECIDO.search(papel) and faltam.FATOS["óbito"][0].search(str(d.get("tipo") or "")):
                    self.pista(q, "N", None, ano, titulo)
                    self.pista(q, "M", ano - 1, ano, titulo)  # quem morreu no fim de dezembro pode estar no livro de janeiro
                elif JA_MORTO.search(papel):
                    self.pista(q, "M", None, ano, f"{titulo} diz que já tinha morrido")
                elif O_FALECIDO.search(papel) or DEPOIS_DA_MORTE.search(str(d.get("tipo") or "")):
                    self.pista(q, "N", None, ano, titulo)
                elif O_BATIZADO.search(papel) and re.search(r"batis|nasc", str(d.get("tipo") or ""), re.I):
                    self.vivia(q, ano, titulo)
                elif re.search(r"\bpais?\b", papel, re.I) and re.search(r"batis|nasc", str(d.get("tipo") or ""), re.I):
                    # o pai podia ter morrido meses antes de o filho nascer
                    self.pista(q, "N", None, ano - PAI[0], f"{titulo}: era {papel}")
                elif papel and re.search(r"casam|óbito|obito", str(d.get("tipo") or ""), re.I) and re.search(r"\b(?:pai|m[ãa]e|av[óô])\b", papel, re.I):
                    self.pista(q, "N", None, ano - ADULTO, f"{titulo}: era {papel}")  # o papel pode citar pai já morto sem dizer
                elif papel:
                    self.vivia(q, ano, f"{titulo}: era {papel}", adulto=bool(DE_ADULTO.search(papel)))

    def filhos(self, q):
        """[(ano, de, até)] do nascimento dos filhos do casal: os mesmos de faltam.filhos, com a folga de quem tem data em dúvida."""
        f = self.a.p.get(q >> 1)
        if not f or (q >> 1) in self.a.vivas:
            return []
        datas = [auditar._limites_data(f.get("nasc"), f.get("anos"))]
        for i in monta.lista(f.get("irmaos")):
            if isinstance(i, dict) and not i.get("lado") and i.get("vivo") is not True:
                nasceu, morreu = nomes.anos_do_resumo(i.get("anos"))
                if nasceu and (morreu or nasceu <= self.a.hoje - nomes.VIVO):
                    datas.append(auditar._limites_data(None, i.get("anos")))
        return sorted(((ano, de, ate) for ano, _, _, de, ate in datas if ano), key=lambda x: x[0])

    def pela_familia(self):
        """Repete até parar: a data de um aperta a do outro, e essa aperta a do seguinte."""
        for q in self.quem:
            crias = self.filhos(q) if q > 1 else []
            if not crias:
                continue
            novo, velho = (MAE if q % 2 else PAI)
            primeiro, ultimo = crias[0][0], crias[-1][0]
            des, ates = [x for x in crias if x[1]], [x[2] for x in crias if x[2]]
            porque = f"filhos nascidos {'em ' + str(primeiro) if primeiro == ultimo else f'de {primeiro} a {ultimo}'}" + ("" if all(de == ate for _, de, ate in crias) else ", com data em dúvida")
            self.pista(q, "N", max(x[1] for x in des) - velho if des else None, min(ates) - novo if ates else None, porque)
            if des:
                nasceu, de, ate = max(des, key=lambda x: x[1])
                self.pista(q, "M", de - (0 if q % 2 else 1), None, f"filho nascido {'em' if de == ate else 'por volta de'} {nasceu}")
        for _ in range(60):
            mudou = False
            for q in self.quem:
                n, m, nome = self.r[q, "N"], self.r[q, "M"], self.a.nome(q)
                if n["de"]:
                    mudou |= self.pista(q, "M", n["de"][0], None, "não morreu antes de nascer")
                if n["ate"]:
                    mudou |= self.pista(q, "M", None, min(n["ate"][0] + VIDA, self.a.hoje), f"viveu no máximo {VIDA} anos")
                if m["de"]:
                    mudou |= self.pista(q, "N", m["de"][0] - VIDA, None, f"viveu no máximo {VIDA} anos")
                if m["ate"]:
                    mudou |= self.pista(q, "N", None, m["ate"][0], "nasceu antes de morrer")
                for lado, (novo, velho) in ((0, PAI), (1, MAE)):
                    g = self.a.dono(2 * q + lado)
                    if (g, "N") not in self.r:
                        continue
                    gn, gm, quem = self.r[g, "N"], self.r[g, "M"], self.a.nome(g)
                    if gn["de"]:
                        mudou |= self.pista(q, "N", gn["de"][0] + novo, None, f"{quem} não teria filho antes dos {novo} anos")
                    if gn["ate"]:
                        mudou |= self.pista(q, "N", None, gn["ate"][0] + velho, f"{quem} não teria filho depois dos {velho} anos")
                    if gm["ate"]:
                        mudou |= self.pista(q, "N", None, gm["ate"][0] + (0 if lado else 1), f"{quem} morreu até {gm['ate'][0]}")
                    if n["de"]:
                        mudou |= self.pista(g, "N", n["de"][0] - velho, None, f"teve {nome}, que nasceu de {n['de'][0]} em diante")
                        mudou |= self.pista(g, "M", n["de"][0] - (0 if lado else 1), None, f"teve {nome}, que nasceu de {n['de'][0]} em diante")
                    if n["ate"]:
                        mudou |= self.pista(g, "N", None, n["ate"][0] - novo, f"teve {nome}, que nasceu até {n['ate'][0]}")
            if not mudou:
                break

    def tamanho(self, q, o):
        x = self.r[q, o]
        return x["ate"][0] - x["de"][0] + 1 if x["de"] and x["ate"] else None

    def aberto(self, q, o):
        """Vale mostrar: não está escrito na ficha em um ano só."""
        return self.tamanho(q, o) != 1


def periodo(x):
    if x["de"] and x["ate"]:
        n = x["ate"][0] - x["de"][0] + 1
        return f"em {x['de'][0]}" if n == 1 else f"entre {x['de'][0]} e {x['ate'][0]} ({n} anos)"
    return f"de {x['de'][0]} em diante" if x["de"] else f"até {x['ate'][0]}" if x["ate"] else "sem nenhuma pista"


def porques(x):
    r = []
    if x["de"]:
        r.append(f"        não antes de {x['de'][0]}: {x['de'][1]}")
    if x["ate"]:
        r.append(f"        não depois de {x['ate'][0]}: {x['ate'][1]}")
    return r


def sem_vivos(a, pasta):
    """A regra da página: o nome de quem pode estar vivo não sai em nenhum texto."""
    vivos, mortos = monta.quem_vive(pasta, a.hoje)
    lugares = {str(v) for x in a.lugares.values() for v in (x.get("nome"), x.get("regiao")) if v}
    return monta.Esconde({n: s for n, s in vivos.items() if n not in mortos}, mortos, lugares).texto


def mostra(c, quantos, so=None):
    a = c.a
    if so:
        quem = [q for q in c.quem if any(faltam.tem_nome([n], so) or faltam.tem_nome([so], n) for n in a.nomes(q))]
        if not quem:
            sys.exit(f'"{so}" não está entre as pessoas que já morreram desta família.')
        itens = [(q, o) for q in quem for o in "NM"]
    else:
        itens = sorted(((q, o) for q in c.quem for o in "NM" if c.aberto(q, o)), key=lambda i: (c.tamanho(*i) is None, c.tamanho(*i) or 0, i))
    r = [f"{a.titulo}: {len(c.quem)} pessoas que já morreram." + ("" if so else f" Datas em aberto: {len(itens)}."), ""]
    for q, o in itens[:None if so else max(quantos, 1)]:
        r += [f"  {a.nome(q)} {'nasceu' if o == 'N' else 'morreu'} {periodo(c.r[q, o])}"] + (porques(c.r[q, o]) if c.aberto(q, o) else [])
        if so and c.aberto(q, o) and len(c.r[q, o]["pistas"]) > 2:
            r.append("        pistas que foram apertando: " + "; ".join(dict.fromkeys(p for _, _, p in c.r[q, o]["pistas"])))
    if not so and len(itens) > quantos:
        r.append(f"\nHá mais {len(itens) - quantos}. Veja com --quantos {len(itens)}")
    briga = [b for b in c.briga if not so or any(b[0] == q for q, _ in itens)]
    if briga:
        r += ["", "Pistas que não cabem juntas. Uma está errada, ou são duas pessoas:"]
        r += [f"  {a.nome(q)}, {'nascimento' if o == 'N' else 'morte'}: \"{um}\" contra \"{outro}\"" for q, o, um, outro in briga]
    return r + ["", "É o período para procurar, e não uma data. Não escreva na ficha como nascimento ou morte."]


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--pessoa", help="uma pessoa só, com todas as pistas")
    ap.add_argument("--quantos", type=int, default=12, help="quantas datas mostrar (12)")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    a = faltam.Arvore(o.dados, hoje or datetime.date.today().year)
    limpa = sem_vivos(a, o.dados)
    print("\n".join(map(limpa, mostra(Contas(a), o.quantos, o.pessoa))))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
