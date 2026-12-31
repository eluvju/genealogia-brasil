#!/usr/bin/env python3
"""Todos os descendentes de um antepassado, numerados por geração: a lista para a reunião da família.

  python3 ferramentas/descendentes.py                              quantos descendentes cada antepassado tem na árvore
  python3 ferramentas/descendentes.py "Gaspar Jatobá"              a lista dele: filhos, netos, bisnetos, com os pares
  python3 ferramentas/descendentes.py "Gaspar Jatobá" --geracoes 3 só até os bisnetos
  python3 ferramentas/descendentes.py "Gaspar Jatobá" --csv lista.csv
  python3 ferramentas/descendentes.py "Gaspar Jatobá" --sem-vivos  para mandar para fora da família

A árvore sobe de você para os avós. Esta lista desce: junta os irmãos, tios, primos e sobrinhos que já estão nas fichas, em
parentes.json e nos anotados. O número diz o caminho: 1.3.2 é o segundo filho do terceiro filho. Serve para o crachá, para
contar quantos vão e para ver que ramo ainda não tem ninguém, que é por quem vale perguntar.

Lê minha-familia/arvore/dados/, não muda nenhum arquivo e não acessa a internet. Quem pode estar vivo sai só com o nome, sem data.
"""
import argparse
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import monta  # noqa: E402
import nomes  # noqa: E402
import tabela_csv  # noqa: E402

CASA = AQUI.parent / "minha-familia"
GERACAO = ["", "filhos", "netos", "bisnetos", "trinetos", "tataranetos"]
COLUNAS = ["numero", "geracao", "nome", "anos", "par", "filho_de", "situacao"]


def le_familia(dados, hoje=None):
    """A família inteira ligada, do jeito que a página da árvore liga: o monta.py já junta quem aparece em mais de uma ficha."""
    guardada = []

    class Guarda(monta.Gente):
        def __init__(self, *a):
            super().__init__(*a)
            guardada.append(self)

    original, monta.Gente = monta.Gente, Guarda
    try:
        monta.monta(dados, Path(dados).parent / "fotos", hoje=hoje)
    finally:
        monta.Gente = original
    return guardada[-1]


class Descida:
    def __init__(self, g, sem_vivos=False):
        self.g, self.sem_vivos = g, sem_vivos
        self.de = {}  # quem é filho de quem, uma vez só: a árvore grande não pode demorar
        for k in g.nos:
            if k not in g.igual:
                for q in g.pais(k):
                    self.de.setdefault(q, []).append(k)

    def vivo(self, k):
        return bool(self.g.vivo.get(k, True))

    def nome(self, k):
        return "Pessoa viva" if self.sem_vivos and self.vivo(k) else self.g.nome(k)

    def anos(self, k):
        return "" if self.vivo(k) else str(self.g.nos[k]["x"].get("anos") or "")

    def filhos(self, k):
        l = self.de.get(k, [])
        # quem não tem ano fica depois, na ordem em que a família escreveu. Ano de vivo só ordena, não aparece
        return sorted(l, key=lambda f: (monta.ano_nasc(self.g.nos[f]["x"]) or 9999, l.index(f)))

    def pares(self, k):
        return self.g.pares(k)

    def todos(self, raiz, limite=None):
        """[{id, numero, geracao, pai}] na ordem da lista. Primos que casaram: os filhos saem na primeira vez, e depois só o aviso."""
        saida, vistos = [], {}

        def desce(k, numero, ger, pai):
            repetido = vistos.get(k)
            saida.append({"id": k, "numero": numero, "geracao": ger, "pai": pai, "repetido": repetido})
            if repetido:
                return
            vistos[k] = numero
            if limite is None or ger < limite:
                for n, f in enumerate(self.filhos(k), 1):
                    desce(f, f"{numero}.{n}", ger + 1, k)

        desce(raiz, "1", 0, None)
        return saida


def acha(d, pedido):
    q = nomes.palavras(pedido)
    iguais = [k for k in d.g.nos if k not in d.g.igual and nomes.limpo(d.g.nome(k)) == nomes.limpo(pedido)]
    iguais = iguais or [k for k in d.g.nos if k not in d.g.igual and q and all(w in nomes.palavras(d.g.nome(k)) for w in q)]
    com = [k for k in iguais if d.de.get(k)]
    if len(com or iguais) == 1:
        return (com or iguais)[0]
    if not iguais:
        sys.exit(f"Não achei {pedido} na árvore.")
    sys.exit("Há mais de uma pessoa com esse nome. Escreva o nome inteiro: " + "; ".join(d.nome(k) + (f" ({d.anos(k)})" if d.anos(k) else "") for k in (com or iguais)[:8]))


def geracao(n):
    return GERACAO[n] if n < len(GERACAO) else f"{n}ª geração"


def conta(l):
    unicos = [x for x in l if x["geracao"] and not x["repetido"]]
    por = {}
    for x in unicos:
        por[x["geracao"]] = por.get(x["geracao"], 0) + 1
    um = {"filhos": "filho", "netos": "neto", "bisnetos": "bisneto", "trinetos": "trineto", "tataranetos": "tataraneto"}
    return len(unicos), ", ".join(f"{n} {um.get(geracao(g), geracao(g)) if n == 1 else geracao(g)}" if g < len(GERACAO) else f"{n} na {g}ª geração" for g, n in sorted(por.items()))


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nome", nargs="?", help="de quem são os descendentes")
    ap.add_argument("--geracoes", type=int, help="para na geração pedida: 1 filhos, 2 netos, 3 bisnetos")
    ap.add_argument("--csv", type=Path, help="grava a lista em uma tabela, que abre no Excel")
    ap.add_argument("--sem-vivos", action="store_true", help='quem pode estar vivo vira "Pessoa viva"')
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei a árvore em {o.dados}. Comece por ferramentas/arvore/README.md")
    if o.csv and o.csv.exists():
        sys.exit(f"Já existe {o.csv}. Escolha outro nome.")
    if o.geracoes is not None and o.geracoes < 1:
        sys.exit("--geracoes precisa ser 1 ou mais")
    d = Descida(le_familia(o.dados, hoje), o.sem_vivos)
    if not o.nome:
        l = sorted(((conta(d.todos(k))[0], k) for k in d.g.nos if k not in d.g.igual and k[0] == "p" and k[1:].isdigit() and int(k[1:]) > 3), key=lambda x: (-x[0], int(x[1][1:])))
        for n, k in l[:30]:
            print(f"{n:4}  {d.nome(k)}" + (f" ({d.anos(k)})" if d.anos(k) else ""))
        print('\nPara ver a lista de um deles: python3 ferramentas/descendentes.py "Nome"' if l else "A árvore ainda não tem avós.")
        return
    raiz = acha(d, o.nome)
    l = d.todos(raiz, o.geracoes)
    if o.csv:
        tabela_csv.gravar(o.csv, [{"numero": x["numero"], "geracao": x["geracao"], "nome": d.nome(x["id"]), "anos": d.anos(x["id"]), "par": "|".join(d.nome(q) for q in d.pares(x["id"])),
                                   "filho_de": d.nome(x["pai"]) if x["pai"] else "", "situacao": f"é o mesmo do número {x['repetido']}" if x["repetido"] else "pode estar vivo" if d.vivo(x["id"]) else ""} for x in l], COLUNAS)
        print(f"{len(l)} linhas em {o.csv}")
    else:
        for x in l:
            k, recuo = x["id"], "   " * x["geracao"]
            print(f"{recuo}{x['numero']}  {d.nome(k)}" + (f" ({d.anos(k)})" if d.anos(k) else "") + (f", o mesmo do número {x['repetido']}: primos que casaram" if x["repetido"] else ""))
            if not x["repetido"]:
                for q in d.pares(k):
                    print(f"{recuo}   com {d.nome(q)}" + (f" ({d.anos(q)})" if d.anos(q) else ""))
        print()
    total, partes = conta(l)
    print(f"{total} descendentes de {d.nome(raiz)} na árvore: {partes}." if total > 1 else f"1 descendente de {d.nome(raiz)} na árvore." if total else f"A árvore não tem filhos de {d.nome(raiz)}.")
    parou = [x for x in l if x["geracao"] and not x["repetido"] and not d.de.get(x["id"]) and not d.vivo(x["id"]) and "bebê" not in d.anos(x["id"]) and "criança" not in d.anos(x["id"])]
    if parou and not o.csv:
        print("Sem filhos anotados, e já falecidos: " + ", ".join(d.nome(x["id"]) for x in parou[:12]) + (f" e mais {len(parou) - 12}" if len(parou) > 12 else "") + ". Tiveram filhos? É por aqui que a lista cresce.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
