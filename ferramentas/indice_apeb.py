#!/usr/bin/env python3
"""Monta uma linha por processo a partir do índice SICRO de inventários do
Arquivo Público do Estado da Bahia, e permite buscar nele.

O problema: ao tirar o texto do PDF, cada processo se espalha por várias
linhas (nome comprido e lugar quebram) e os acentos saem trocados. Uma busca
simples por linha perde boa parte dos resultados.

O que o script faz:
  1. conserta os acentos trocados (texto Latin-1 lido como Mac Roman);
  2. tira cabeçalhos e rodapés de página;
  3. junta as linhas até o próximo número de processo;
  4. opcionalmente, filtra por expressões regulares. Acento e maiúscula não
     contam.

Entrada: o texto do PDF, tirado com pdf_texto.py. O índice está no Internet
Archive. Para outro arquivo público, troque os padrões INICIO, RODAPE, TITULO e
CABECALHO pelos do índice dele.
O arquivo é dado de terceiros: rode com "python3 -I".

Uso:
  python3 -I indice_apeb.py ENTRADA.txt SAIDA.tsv
  python3 -I indice_apeb.py ENTRADA.txt --busca 'SOBRENOME' 'LUGAR'
  python3 -I indice_apeb.py ENTRADA.txt --busca 'NOME' --sem 'OUTRO LUGAR'
  python3 -I indice_apeb.py ENTRADA.txt --busca 'SOBRENOME' --anos 1850-1870

--anos mostra o processo que cita algum ano do período. Ele também vale sozinho,
sem --busca. Processo sem ano legível aparece no fim, à parte: a leitura do PDF
às vezes perde a data, e ele pode ser o que você procura.

Todos os termos de --busca precisam aparecer no mesmo processo. Cada termo é
uma expressão regular: 'S[OU]U[SZ]A' cobre quatro grafias de uma vez. Pode
escrever com acento e em minúsculas, em --busca e em --sem: 'jatobá' acha
JATOBA.

Colunas do índice original: número, núcleo, série, estante, caixa, maço, data
inicial, data final, interessado, parte, lugar, folhas, número do documento,
observação. Elas NÃO são separadas aqui: o texto do PDF não marca onde acaba o
interessado e começa a parte. Confira sempre no PDF.
"""
import argparse
import re
import sys
import unicodedata

# Um processo começa com o número seguido do nome do tribunal.
INICIO = re.compile(
    r"(?=\b\d{1,6} \|? ?(?:U?TRIBUNAL (?:DA |DE |SUP)|CORTE DE APELA|NUCL\S+O TRIB))"
)
RODAPE = re.compile(
    r"Arquivo P\S+blico do Estado(?:\s+da Bahia\s+P\S+gina \d+ de \d+)?"
)
TITULO = re.compile(r"BASE DE DADOS - SICRO - INVENT\S+RIO")
CABECALHO = re.compile(
    r"(?m)^(?:ID NUCLEO SERIE ESTANTE.*|INICIAL|FINAL|DATA|"
    r"INTERESSADO PARTE LOCAL FOLHA.*)$\n?"
)


def consertar_acentos(texto):
    """Desfaz a troca de acentos. O til de "ÃO" se perde no PDF e não volta:
    "JOÃO" continua "JOO", e "RELAÇÃO" continua "RELAÇO"."""
    troca = {}
    for letra in {c for c in texto if ord(c) > 126}:
        bruto = letra.encode("mac_roman", "ignore")
        if bruto:
            troca[ord(letra)] = bruto.decode("latin-1")
    return texto.translate(troca)


def sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", texto)
    limpo = "".join(c for c in decomposto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", limpo).strip().upper()


def termo(expressao):
    """A expressão de --busca ou de --sem, pronta para comparar: sem acento, e
    sem diferença entre maiúscula e minúscula. O que vem depois da barra
    invertida fica como está: "\\d" e "\\b" continuam valendo."""
    limpa = "".join(
        p if p.startswith("\\") else "".join(
            c for c in unicodedata.normalize("NFD", p) if not unicodedata.combining(c)
        )
        for p in re.split(r"(\\.)", expressao)
    )
    return re.compile(limpa, re.IGNORECASE)


def montar(texto):
    """Devolve uma lista de (página do PDF, processo em uma linha)."""
    if re.search(r"(?m)^=== p\d+$", texto):  # páginas marcadas com "=== pN"
        partes = re.split(r"(?m)^=== p(\d+)\n", texto)
        paginas = list(zip(partes[1::2], partes[2::2]))
    else:  # páginas separadas por \f, como sai de pdf_texto.py
        paginas = [(str(n), t) for n, t in enumerate(texto.split("\f"), 1)]
    processos = []
    for pagina, corpo in paginas:
        # Os padrões abaixo são aplicados antes do conserto dos acentos.
        corpo = CABECALHO.sub("", TITULO.sub("", RODAPE.sub("", corpo)))
        corpo = re.sub(r"\s*\n\s*", " | ", corpo)
        pedacos = INICIO.split(corpo)
        # Sobra no topo da página: é o fim do processo da página anterior.
        if pedacos[0].strip(" |") and processos:
            processos[-1][1] += " " + pedacos[0]
        processos.extend([pagina, p] for p in pedacos[1:])
    return [
        (pagina, re.sub(r"[\s|]+", " ", consertar_acentos(p)).strip())
        for pagina, p in processos
    ]


def periodo(texto):
    m = re.fullmatch(r"([0-9]{4})(?:\s*-\s*([0-9]{4}))?", texto.strip())
    if not m or int(m[2] or m[1]) < int(m[1]):
        raise argparse.ArgumentTypeError(f"escreva os anos assim: 1850-1870, ou só 1850. Aqui há {texto!r}")
    return int(m[1]), int(m[2] or m[1])


def anos(processo):
    """Os anos citados. O primeiro número é o do processo e não conta: o 1850 da lista não é de 1850."""
    return [int(a) for a in re.findall(r"(?<![0-9])(?:1[5-9][0-9][0-9]|20[0-2][0-9])(?![0-9])", re.sub(r"^[0-9]+", "", processo))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("entrada", help="texto extraído do PDF do índice")
    ap.add_argument("saida", nargs="?", help="arquivo TSV (página, processo)")
    ap.add_argument("--busca", nargs="+", default=[], metavar="REGEX")
    ap.add_argument("--sem", nargs="+", default=[], metavar="REGEX")
    ap.add_argument("--anos", type=periodo, metavar="1850-1870", help="só os processos que citam algum ano do período")
    args = ap.parse_args()

    with open(args.entrada, encoding="utf-8", errors="replace") as f:
        processos = montar(f.read())

    # Em algumas páginas o PDF entrega o texto coluna por coluna. Ali os nomes
    # de várias pessoas caem num processo só: linha muito longa é sinal disso.
    longas = sum(len(p) > 330 for _, p in processos)
    print(f"{len(processos)} processos; {longas} linhas longas, a conferir no PDF",
          file=sys.stderr)

    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.writelines(f"{pagina}\t{p}\n" for pagina, p in processos)

    if args.busca or args.anos:
        busca = [termo(t) for t in args.busca]
        sem = [termo(t) for t in args.sem]
        sem_ano = []
        for pagina, p in processos:
            alvo = sem_acento(p)
            if all(t.search(alvo) for t in busca) and not any(
                t.search(alvo) for t in sem
            ):
                citados = anos(p) if args.anos else []
                if args.anos and not citados:
                    sem_ano.append(f"p{pagina}\t{p}")
                elif not args.anos or any(args.anos[0] <= a <= args.anos[1] for a in citados):
                    print(f"p{pagina}\t{p}")
        if sem_ano:
            print(f"\nSEM ANO LEGÍVEL, confira no PDF: {len(sem_ano)}")
            print("\n".join(sem_ano))


if __name__ == "__main__":
    from pathlib import Path
    # com "python3 -I" a pasta do script não vai para o caminho, e o saida.py mora nela
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from saida import acentos
    acentos()
    main()
