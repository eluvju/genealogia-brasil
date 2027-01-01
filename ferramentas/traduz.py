#!/usr/bin/env python3
"""O nome de batismo na língua de quem imigrou: o João do Brasil pode ser Giovanni, Johann, Jan ou Juan no livro de lá.

  python3 ferramentas/traduz.py "João"                          em todas as línguas, com o latim da igreja
  python3 ferramentas/traduz.py "João Batista" --para italiano  só em uma
  python3 ferramentas/traduz.py "Giuseppe" "Wojciech"           de lá para o português
  python3 ferramentas/traduz.py "José Jatobá" --para polonês --busca    as buscas prontas, com o sobrenome como está

Quem chegava dizia o nome, e o escrivão escrevia o parecido em português. No livro da aldeia está o nome de lá, ou o nome em
latim, que não era usado em casa: Joannes no batismo, Giovanni na família e João no Brasil são o mesmo homem.

Línguas: italiano, alemão, polonês, ucraniano, espanhol, francês e latim. O latim vem na forma do dicionário e na do "filho de"
(Joannes, Joannis), que é como aparece o nome do pai.

O sobrenome não se traduz sozinho: para as grafias dele, use grafias.py. Alguns nomes trocaram por som, e não por tradução
(Wojciech virou Adalberto ou Alberto): a lista marca esses casos. Foi montada à mão e não cobre apelido nem dialeto. Nome igual
não prova que é a mesma pessoa. Não acessa a internet.
"""
import argparse
import sys
import unicodedata

LINGUAS = ["italiano", "alemão", "polonês", "ucraniano", "espanhol", "francês", "latim"]
# português | italiano | alemão | polonês | ucraniano | espanhol | francês | latim (e o "de": filho de). * troca pelo costume, não é tradução
TABELA = [[campo.strip().split("/") if campo.strip() else [] for campo in linha.split("|")] for linha in """
Adalberto/Alberto | Adalberto/Alberto | Adalbert/Albert | Wojciech*/Albert |  | Adalberto/Alberto | Adalbert/Albert | Adalbertus, Adalberti
Adão | Adamo | Adam | Adam | Adam | Adán | Adam | Adamus, Adami
Afonso | Alfonso | Alfons | Alfons | Alfons | Alfonso | Alphonse | Alphonsus, Alphonsi
Agostinho | Agostino | August/Augustin | Augustyn | Avhustyn | Agustín | Augustin | Augustinus, Augustini
Alexandre | Alessandro/Sandro | Alexander | Aleksander | Oleksandr | Alejandro | Alexandre | Alexander, Alexandri
Ana | Anna | Anna/Anne | Anna | Hanna/Anna | Ana | Anne | Anna, Annae
André | Andrea | Andreas | Andrzej/Jędrzej | Andriy | Andrés | André | Andreas, Andreae
Ângela | Angela | Angela | Aniela | Anhelina | Ángela | Angèle | Angela, Angelae
Ângelo | Angelo | Angelus | Anioł | Anhel | Ángel | Ange | Angelus, Angeli
Antônia | Antonia/Antonietta | Antonie | Antonina | Antonina | Antonia | Antoinette | Antonia, Antoniae
Antônio | Antonio/Toni | Anton | Antoni | Anton/Antin | Antonio | Antoine | Antonius, Antonii
Apolônia | Apollonia | Apollonia | Apolonia | Apolonia | Apolonia | Apolline | Apollonia, Apolloniae
Augusto | Augusto | August | August | Avhust | Augusto | Auguste | Augustus, Augusti
Bárbara | Barbara | Barbara | Barbara | Varvara | Bárbara | Barbe | Barbara, Barbarae
Bartolomeu | Bartolomeo | Bartholomäus | Bartłomiej | Varfolomiy | Bartolomé | Barthélemy | Bartholomaeus, Bartholomaei
Batista | Battista | Baptist | Chrzciciel | | Bautista | Baptiste | Baptista, Baptistae
Benedito/Bento | Benedetto | Benedikt | Benedykt | Venedykt | Benito | Benoît | Benedictus, Benedicti
Bernardo | Bernardo | Bernhard | Bernard | Bernard | Bernardo | Bernard | Bernardus, Bernardi
Brígida | Brigida | Brigitte/Brigitta | Brygida | Bryhida | Brígida | Brigitte | Brigitta, Brigittae
Carlos | Carlo | Karl/Carl | Karol | Karlo | Carlos | Charles | Carolus, Caroli
Carolina | Carolina | Karoline | Karolina | Karolina | Carolina | Caroline | Carolina, Carolinae
Casimiro | Casimiro | Kasimir | Kazimierz | Kazymyr | Casimiro | Casimir | Casimirus, Casimiri
Catarina | Caterina | Katharina | Katarzyna | Kateryna | Catalina | Catherine | Catharina, Catharinae
Cecília | Cecilia | Cäcilia | Cecylia | Tsetsyliya | Cecilia | Cécile | Caecilia, Caeciliae
Clara | Chiara | Klara | Klara | Klara | Clara | Claire | Clara, Clarae
Cristina | Cristina | Christina/Christine | Krystyna | Khrystyna | Cristina | Christine | Christina, Christinae
Cristóvão | Cristoforo | Christoph | Krzysztof | Khrystofor | Cristóbal | Christophe | Christophorus, Christophori
Demétrio | Demetrio | Demetrius | Dymitr | Dmytro | Demetrio | Démétrius | Demetrius, Demetrii
Domingas | Domenica | Dominika | Dominika | Dominika | Dominga | Dominique | Dominica, Dominicae
Domingos | Domenico | Dominikus | Dominik | Dominik | Domingo | Dominique | Dominicus, Dominici
Doroteia | Dorotea | Dorothea | Dorota | Doroteya | Dorotea | Dorothée | Dorothea, Dorotheae
Edviges | Edvige | Hedwig | Jadwiga | Yadviha | Eduvigis | Edwige | Hedvigis, Hedvigis
Estanislau | Stanislao | Stanislaus | Stanisław | Stanislav | Estanislao | Stanislas | Stanislaus, Stanislai
Estêvão | Stefano | Stefan/Stephan | Szczepan/Stefan | Stepan | Esteban | Étienne | Stephanus, Stephani
Eva | Eva | Eva | Ewa | Yeva | Eva | Ève | Eva, Evae
Felipe | Filippo | Philipp | Filip | Pylyp | Felipe | Philippe | Philippus, Philippi
Fernando | Ferdinando | Ferdinand | Ferdynand | Ferdynand | Fernando | Ferdinand | Ferdinandus, Ferdinandi
Francisca | Francesca | Franziska | Franciszka | Frantsyshka | Francisca | Françoise | Francisca, Franciscae
Francisco | Francesco | Franz | Franciszek | Frantsyshek | Francisco | François | Franciscus, Francisci
Frederico | Federico | Friedrich/Fritz | Fryderyk | Frydrykh | Federico | Frédéric | Fridericus, Friderici
Gaspar | Gaspare | Kaspar | Kacper | Kaspar | Gaspar | Gaspard | Casparus, Caspari
Gertrudes | Geltrude | Gertrud | Gertruda | Hertruda | Gertrudis | Gertrude | Gertrudis, Gertrudis
Gregório | Gregorio | Gregor | Grzegorz | Hryhoriy | Gregorio | Grégoire | Gregorius, Gregorii
Guilherme | Guglielmo | Wilhelm | Wilhelm | Vilhelm | Guillermo | Guillaume | Guilielmus, Guilielmi
Helena | Elena | Helena/Helene | Helena | Olena | Elena | Hélène | Helena, Helenae
Henrique | Enrico | Heinrich | Henryk | Henrikh | Enrique | Henri | Henricus, Henrici
Inácio | Ignazio | Ignaz | Ignacy | Ihnat/Hnat | Ignacio | Ignace | Ignatius, Ignatii
Inês | Agnese | Agnes | Agnieszka | Ahnesa | Inés | Agnès | Agnes, Agnetis
Isabel | Elisabetta/Isabella | Elisabeth | Elżbieta | Yelyzaveta | Isabel | Élisabeth | Elisabetha, Elisabethae
Jacinto | Giacinto | Hyazinth | Jacek | Yakynf | Jacinto | Hyacinthe | Hyacinthus, Hyacinthi
Jacó/Tiago | Giacomo/Jacopo | Jakob | Jakub | Yakiv | Jacobo/Santiago/Diego | Jacques | Jacobus, Jacobi
Jerônimo | Girolamo/Geronimo | Hieronymus | Hieronim | Yeronim | Jerónimo | Jérôme | Hieronymus, Hieronymi
Joana | Giovanna | Johanna | Joanna | Ivanna | Juana | Jeanne | Joanna, Joannae
João | Giovanni/Gianni | Johann/Johannes/Hans | Jan | Ivan | Juan | Jean | Joannes, Joannis
Joaquim | Gioacchino | Joachim | Joachim | Yakym | Joaquín | Joachim | Joachimus, Joachimi
Jorge | Giorgio | Georg | Jerzy | Yuriy/Heorhiy | Jorge | Georges | Georgius, Georgii
José | Giuseppe/Beppe | Josef/Joseph | Józef | Yosyp/Osyp | José | Joseph | Josephus, Josephi
Josefa | Giuseppa/Giuseppina | Josepha/Josefine | Józefa | Yosypa | Josefa | Josèphe/Joséphine | Josepha, Josephae
Júlia | Giulia | Julia | Julia | Yuliya | Julia | Julie | Julia, Juliae
Juliana | Giuliana | Juliana | Julianna | Uliana | Juliana | Julienne | Juliana, Julianae
Ladislau | Ladislao | Ladislaus | Władysław | Volodyslav | Ladislao | Ladislas | Ladislaus, Ladislai
Lourenço | Lorenzo | Lorenz/Laurenz | Wawrzyniec | Lavrentiy | Lorenzo | Laurent | Laurentius, Laurentii
Lúcia/Luzia | Lucia | Lucia/Luzia | Łucja | Lutsiya | Lucía | Lucie | Lucia, Luciae
Luís | Luigi | Ludwig | Ludwik | Lyudvik | Luis | Louis | Aloysius/Ludovicus, Aloysii/Ludovici
Luísa | Luigia/Luisa | Luise | Ludwika | Lyudvika | Luisa | Louise | Aloysia/Ludovica, Aloysiae/Ludovicae
Madalena | Maddalena | Magdalena | Magdalena | Mahdalyna | Magdalena | Madeleine | Magdalena, Magdalenae
Manuel | Emanuele/Manuele | Emanuel/Immanuel | Emanuel/Manuel | Manuyil | Manuel | Emmanuel | Emmanuel, Emmanuelis
Margarida | Margherita | Margarete/Margaretha | Małgorzata | Marharyta | Margarita | Marguerite | Margarita, Margaritae
Maria | Maria | Maria/Marie | Maria/Marianna | Mariya | María | Marie | Maria, Mariae
Mariana | Marianna | Marianne | Marianna | Marianna | Mariana | Marianne | Marianna, Mariannae
Marta | Marta | Martha | Marta | Marta | Marta | Marthe | Martha, Marthae
Martinho | Martino | Martin | Marcin | Martyn | Martín | Martin | Martinus, Martini
Mateus | Matteo | Matthäus | Mateusz | Matviy | Mateo | Matthieu | Matthaeus, Matthaei
Matias | Mattia | Matthias | Maciej | Matiy | Matías | Mathias | Matthias, Matthiae
Miguel | Michele | Michael | Michał | Mykhailo | Miguel | Michel | Michael, Michaelis
Nicolau | Nicola/Nicolò | Nikolaus/Klaus | Mikołaj | Mykola | Nicolás | Nicolas | Nicolaus, Nicolai
Paulina | Paolina | Pauline | Paulina | Paulina | Paulina | Pauline | Paulina, Paulinae
Paulo | Paolo | Paul | Paweł | Pavlo | Pablo | Paul | Paulus, Pauli
Pedro | Pietro/Piero | Peter | Piotr | Petro | Pedro | Pierre | Petrus, Petri
Rafael | Raffaele | Raphael | Rafał | Rafayil | Rafael | Raphaël | Raphael, Raphaelis
Rosa | Rosa/Rosina | Rosa/Rosina | Róża/Rozalia* | Rozaliya* | Rosa | Rose | Rosa, Rosae
Sebastião | Sebastiano/Bastiano | Sebastian | Sebastian | Sevastian | Sebastián | Sébastien | Sebastianus, Sebastiani
Simão | Simone | Simon | Szymon | Semen | Simón | Simon | Simon, Simonis
Sofia | Sofia | Sophie/Sophia | Zofia | Sofiya | Sofía | Sophie | Sophia, Sophiae
Susana | Susanna | Susanna | Zuzanna | Suzanna | Susana | Suzanne | Susanna, Susannae
Teodoro | Teodoro | Theodor | Teodor | Fedir | Teodoro | Théodore | Theodorus, Theodori
Teresa | Teresa | Theresia/Therese | Teresa | Tereza | Teresa | Thérèse | Theresia, Theresiae
Tomás | Tommaso | Thomas | Tomasz | Khoma | Tomás | Thomas | Thomas, Thomae
Úrsula | Orsola | Ursula | Urszula | Ursula | Úrsula | Ursule | Ursula, Ursulae
Valentim | Valentino | Valentin | Walenty | Valentyn | Valentín | Valentin | Valentinus, Valentini
Venceslau | Venceslao | Wenzel | Wacław | Vatslav | Wenceslao | Venceslas | Wenceslaus, Wenceslai
Verônica | Veronica | Veronika | Weronika | Veronika | Verónica | Véronique | Veronica, Veronicae
Vicente | Vincenzo | Vinzenz | Wincenty | Vikentiy | Vicente | Vincent | Vincentius, Vincentii
Vitória | Vittoria | Viktoria | Wiktoria | Viktoriya | Victoria | Victoire | Victoria, Victoriae
""".strip().splitlines()]
PARTICULAS = {"de", "da", "do", "das", "dos", "e", "di", "della", "von", "van"}


def liso(texto):
    texto = texto.lower().replace("ł", "l").replace("*", "").replace("ä", "a").replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def som_do_brasil(texto):
    """Grafia antiga do português: Joam, Jozé, Luiz, Thereza, Izabel, Antonio, Manoel, Affonso, Felippe, Ignez, Christovão."""
    t = liso(texto)
    for a, b in (("ph", "f"), ("th", "t"), ("z", "s"), ("manoel", "manuel"), ("y", "i"), ("nn", "n"), ("mm", "m"), ("ll", "l"), ("ff", "f"), ("pp", "p"), ("gn", "n"), ("chr", "cr")):
        t = t.replace(a, b)
    return t[:-2] + "ao" if t.endswith("am") and len(t) > 3 and t not in ("adam",) else t


INDICE = {}
for i, linha in enumerate(TABELA):
    for coluna, formas in enumerate(linha):
        lingua = "português" if not coluna else LINGUAS[coluna - 1]
        if lingua == "latim":
            nominativo, _, genitivo = "/".join(formas).partition(", ")
            linha[coluna] = [f"{a} ({b})" for a, b in zip(nominativo.split("/"), genitivo.split("/"))]
            formas = [*nominativo.split("/"), *genitivo.split("/")]
        for f in formas:
            for k in {liso(f)} | ({som_do_brasil(f)} if not coluna else set()):
                INDICE.setdefault(k, {}).setdefault(i, []).append(lingua)


def acha(palavra):
    """{linha da tabela: [línguas em que é assim]}"""
    r = dict(INDICE.get(liso(palavra)) or {})
    for i, x in INDICE.get(som_do_brasil(palavra), {}).items():  # "Joanna" e "Anna" eram a escrita comum do Brasil no século 19
        if "português" in x and "português" not in r.get(i, []):
            r[i] = ["português", *r[i]] if i in r else x
    return r


def separa(nome):
    """([(palavra, linhas)] dos nomes de batismo do começo, sobrenome como veio)"""
    p, batismo = nome.split(), []
    while p and (acha(p[0]) or batismo and p[0].lower() in PARTICULAS and len(p) > 1 and acha(p[1])):
        # "Rosa", "Batista" e "Paulo" também são sobrenome: a última palavra de um nome comprido fica como está
        if batismo and len(p) == 1 and len(batismo) > 1:
            break
        batismo.append((p[0], acha(p[0])))
        p = p[1:]
    return batismo, " ".join(p)


def na_lingua(batismo, coluna):
    """As formas do nome composto naquela língua: a primeira de cada parte, e as outras da primeira parte."""
    partes = []
    for palavra, linhas in batismo:
        formas = [f.replace("*", " (pelo costume)") for i in linhas for f in TABELA[i][coluna]]
        if linhas and not formas:
            return []  # a lista não tem esse nome naquela língua: melhor não dizer nada
        partes.append(list(dict.fromkeys(formas)) or [palavra])
    if len(partes) == 1:
        return partes[0]
    if coluna == len(LINGUAS):
        limpo = [[x.split(" (")[0] for x in p] for p in partes]
        de = [[x.split("(")[1].rstrip(")") if "(" in x else x for x in p] for p in partes]
        return [" ".join(p[0] for p in limpo) + f" ({' '.join(p[0] for p in de)})"]
    return [" ".join([x, *(p[0] for p in partes[1:])]) for x in partes[0]]


def lingua_de(pedido):
    k = liso(pedido)
    r = [x for x in LINGUAS + ["português"] if liso(x).startswith(k[:4])]
    if not r:
        sys.exit(f'Não tenho "{pedido}". Tenho: {", ".join(LINGUAS)} e português.')
    return r[0]


def conta(nome, para=None, busca=False):
    batismo, sobrenome = separa(nome)
    if not batismo:
        return [f"{nome}: não está na lista. Se for apelido, tente o nome inteiro; se for sobrenome, use grafias.py"]
    linguas = {x for _, linhas in batismo for q in linhas.values() for x in q}
    veio = [] if "português" in linguas else [x for x in LINGUAS if x in linguas]
    r = [f"{nome}" + (f": {' ou '.join(veio)}" if veio else "")]
    colunas = [("português", 0)] + [(x, i) for i, x in enumerate(LINGUAS, 1)]
    if para:
        colunas = [c for c in colunas if c[0] == para]
    for lingua, i in colunas:
        formas = na_lingua(batismo, i)
        if not formas:
            if para:
                r.append(f"  {lingua}: ainda não está na lista")
            continue
        if busca:
            simples = [f.split(" (")[0] for f in formas]
            r.append(f"  {lingua}: " + "   ".join(f'"{f}{" " + sobrenome if sobrenome else ""}"' for f in simples))
        else:
            r.append(f"  {lingua:<10} {', '.join(formas)}")
    if any("costume" in x for x in r):
        r.append('  "pelo costume": não é tradução. Era a troca que se fazia no lugar do nome')
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nome", nargs="+", help="um ou mais nomes")
    ap.add_argument("--para", help="só uma língua: " + ", ".join(LINGUAS) + " ou português")
    ap.add_argument("--busca", action="store_true", help="entre aspas e com o sobrenome, pronto para colar na busca")
    o = ap.parse_args(argv)
    para = lingua_de(o.para) if o.para else None
    print("\n\n".join("\n".join(conta(n, para, o.busca)) for n in o.nome))


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
