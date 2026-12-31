#!/usr/bin/env python3
"""Quantos herdeiros havia no inventário, pela conta da partilha: serve para saber se falta um filho na sua lista.

  python3 ferramentas/partilha.py --monte '4:800$000' --parte '300$000'
  python3 ferramentas/partilha.py --monte '4:800$000' --parte '300$000' --dividas '200$000' --filhos 7
  python3 ferramentas/partilha.py --monte '4:800$000' --parte '300$000' --ano 1862 --terca
  python3 ferramentas/partilha.py --partes '300$000' '300$000' '150$000' '150$000'

A lista de herdeiros se perdeu, ou só há a folha com o quinhão do seu antepassado? A conta diz quantos eram. Do monte (o total dos
bens) saem as dívidas. O que sobra se divide ao meio: metade da viúva ou do viúvo, a meação. A outra metade se reparte por
igual entre os filhos, e cada parte se chama legítima. Se o monte é 4:800$000 e cada filho levou 300$000, eram oito filhos.

--partes compara os quinhões da lista. Metade, um terço ou um quarto da parte dos outros quer dizer que ali entraram netos, no
lugar de um filho que já tinha morrido: é um filho que não aparece com o nome dele. A parte inteira é a maior da lista, se as
outras são pedaços dela. Se não são, é a que mais se repete.

Quem fez testamento podia separar um pedaço antes. Até 1907 era a terça, um terço da metade dele. O Decreto 1.839, de
31/12/1907, passou para a metade (art. 2º: https://www2.camara.leg.br/legin/fed/decret/1900-1909/decreto-1839-31-dezembro-1907-580742-publicacaooriginal-103597-pl.html,
lido em 30/12/2026). Com --terca o script desconta esse pedaço, conforme o --ano.

Engana quando houve dote (o filho dotado já tinha recebido, e a parte dele sai menor), casamento sem comunhão de bens, herdeiro que
desistiu, ou bem que ficou fora da conta. É pista de quantos procurar, e não prova. Não acessa a internet e não grava nada.
"""
import argparse
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from medidas import em_reis, le_reis  # noqa: E402

FOLGA = Fraction(6, 100)  # quinhão pago em bens nunca sai redondo


def valor(texto):
    n = le_reis(texto)
    if not n:
        raise argparse.ArgumentTypeError(f"não entendi \"{texto}\". Escreva como no papel e entre aspas simples: '4:800$000'")
    return n


def conta(monte, parte, dividas=0, meeiro=True, terca=False, ano=None):
    """(passos da conta, quantos herdeiros cabem, a parte exata com esse número)"""
    limpo = monte - dividas
    r = [f"Monte: {em_reis(monte)}"] + ([f"menos as dívidas, {em_reis(dividas)}: sobram {em_reis(limpo)}"] if dividas else [])
    resta = Fraction(limpo)
    if meeiro:
        resta /= 2
        r.append(f"metade da viúva ou do viúvo (meação): {em_reis(resta)}. Para os herdeiros fica a outra metade")
    if terca:
        fatia, nome = (Fraction(1, 2), "metade, depois do decreto de 31/12/1907") if ano and ano > 1907 else (Fraction(1, 3), "terça")
        r.append(f"o que o testamento podia separar ({nome}): {em_reis(resta * fatia)}")
        resta *= 1 - fatia
    r.append(f"para repartir entre os filhos: {em_reis(resta)}")
    n = max(1, round(resta / parte))
    return r, n, resta / n, resta


def certeza(resta, parte, n):
    """Se o número é firme: a parte lida bate com a exata, e os vizinhos não batem."""
    perto = [k for k in range(max(1, n - 2), n + 3) if abs(resta / k - parte) <= FOLGA * parte]
    if not perto:
        return "não fecha", []
    return ("firme" if perto == [n] else "em dúvida"), perto


def pedaco_de(inteira, p):
    """Em quantos a parte inteira foi dividida para dar p: 1, 2, 3... None quando p não é pedaço dela."""
    return next((k for k in range(1, 16) if abs(Fraction(inteira, k) - p) <= FOLGA / 2 * Fraction(inteira, k)), None)


def netos(partes):
    """Lê as partes de uma lista: quem recebeu inteiro e quem dividiu a parte de um filho que já tinha morrido."""
    # um filho vivo e três netos: o valor que se repete é o dos netos, e a parte inteira é a maior
    repetida = max(Counter(partes).items(), key=lambda x: (x[1] > 1, x[0]))[0]
    inteira = max(partes) if all(pedaco_de(max(partes), p) for p in partes) else repetida
    grupos, sobra = Counter(), []
    for p in partes:
        k = pedaco_de(inteira, p)
        if k:
            grupos[k] += 1
        else:
            sobra.append(p)
    r = [f"Parte inteira: {em_reis(inteira)}, para {grupos[1]} herdeiro{'s' if grupos[1] != 1 else ''}"]
    ramos = grupos[1]
    for k in sorted(x for x in grupos if x > 1):
        q, falta = divmod(grupos[k], k)
        ramos += q + bool(falta)
        pedaco = {2: "metade", 3: "um terço", 4: "um quarto", 5: "um quinto"}.get(k, f"{k} vezes menos")
        r.append(f"{grupos[k]} {'receberam' if grupos[k] > 1 else 'recebeu'} {pedaco} ({em_reis(Fraction(inteira, k))}): "
                 + (f"{'são netos, os filhos' if grupos[k] > 1 else 'é neto, filho'} de {q + bool(falta)} filho{'s' if q + bool(falta) > 1 else ''} que já tinha{'m' if q + bool(falta) > 1 else ''} morrido")
                 + (f". Falta{'m' if k - falta > 1 else ''} {k - falta} para fechar o grupo: procure mais {'netos' if k - falta > 1 else 'um neto'}" if falta else ""))
    for p in sobra:
        r.append(f"{em_reis(p)} não é fração da parte inteira: veja se houve dote, dívida ou legado")
    r.append(f"Filhos do casal, contando os que já tinham morrido: {ramos}")
    if grupos[1] == 1 and pedaco_de(inteira, repetida) != 1:
        r.append(f"Só um recebeu {em_reis(inteira)}. Se o testamento deu a mais para ele, a parte inteira é {em_reis(repetida)}, e a conta muda: leia a partilha.")
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--monte", type=valor, help="o total dos bens (monte-mor)")
    ap.add_argument("--parte", type=valor, help="o que coube a um filho (a legítima, o quinhão)")
    ap.add_argument("--partes", type=valor, nargs="+", help="o que coube a cada herdeiro da lista")
    ap.add_argument("--dividas", type=valor, default=0, help="as dívidas, se o papel tirou antes de dividir")
    ap.add_argument("--sem-meacao", action="store_true", help="não havia viúva nem viúvo, ou a metade dele já saiu do monte")
    ap.add_argument("--terca", action="store_true", help="houve testamento, e um pedaço saiu antes")
    ap.add_argument("--ano", type=int, help="o ano da morte: muda o pedaço do testamento")
    ap.add_argument("--filhos", type=int, help="quantos filhos você já conhece")
    o = ap.parse_args(argv)
    if o.partes and len(o.partes) > 1:
        print("\n".join(netos(o.partes)))
        return
    if not (o.monte and o.parte):
        ap.error("diga --monte e --parte, ou --partes com o que coube a cada um")
    if o.dividas >= o.monte or o.parte > o.monte:
        sys.exit("Os valores não fecham: a dívida ou a parte é maior que o monte. Confira os zeros e onde está o cifrão.")
    r, n, exata, resta = conta(o.monte, o.parte, o.dividas, not o.sem_meacao, o.terca, o.ano)
    como, perto = certeza(resta, o.parte, n)
    if como == "não fecha":
        r.append(f"\nA conta não fecha: com {n} filho{'s' if n > 1 else ''} cada um levaria {em_reis(exata)}, e o papel diz {em_reis(o.parte)}. Veja se havia dívida (--dividas), testamento (--terca) ou se não havia viúva (--sem-meacao).")
    elif como == "firme":
        r.append(f"\nEram {n} herdeiros: cada um levaria {em_reis(exata)}, e o papel diz {em_reis(o.parte)}." if n > 1 else "\nEra um herdeiro só.")
    else:
        r.append(f"\nEram perto de {n} herdeiros. Com tanta gente, {' ou '.join(map(str, perto))} dão quase a mesma parte: leia a lista.")
    if o.filhos and como != "não fecha":
        falta = n - o.filhos
        r.append("É o número que você já conhece." if not falta else f"Você conhece {o.filhos}: falta{'m' if falta > 1 else ''} {falta}. Procure quem morreu antes e deixou filhos, e as filhas que aparecem só com o nome do marido." if falta > 0
                 else f"Você conhece {o.filhos}, mais do que a conta dá. Algum pode ter morrido sem filhos antes do inventário, ou ser de outro casamento.")
    print("\n".join(r))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
