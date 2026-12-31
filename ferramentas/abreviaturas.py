#!/usr/bin/env python3
"""Escreve por extenso as abreviaturas do escrivão: "bap.ei a M.el, f.o leg.mo de Fran.co Per.a" vira texto que se lê e se busca.

  python3 ferramentas/abreviaturas.py texto "Aos 3 de 7bro bap.ei a M.el f.o leg.mo de Fran.co Per.a e de An.a M.a"
  python3 ferramentas/abreviaturas.py texto minha-familia/transcricoes/batismo.txt
  python3 ferramentas/abreviaturas.py texto batismo.txt --saida batismo-por-extenso.txt
  python3 ferramentas/abreviaturas.py uma "Roiz" "Glz" "test.as"        o que pode ser

Escreva a abreviatura como ela aparece, com ponto antes das letrinhas do alto: M.el, Fran.co, leg.mo. O sinal º ou ª também
serve (f.º, M.ª), e as letrinhas pequenas do computador (Mᵉˡ).

O que ele completa sai entre colchetes, M[anu]el, para ficar claro o que está no papel e o que foi completado. --limpo tira os
colchetes. Onde cabe mais de uma palavra, fica a mais comum e a dúvida vai para o fim: decida pela foto. O que ele não conhece
fica como está.

Guarde sempre a transcrição como no papel, e use a versão por extenso para ler e procurar. A lista foi montada à mão, com o que
aparece em assento de batismo, casamento e óbito do Brasil. Faltou alguma? Mande para o repositório. Não acessa a internet.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nomes  # noqa: E402

# abreviatura sem ponto nem acento: o que pode ser, da mais comum para a menos
PALAVRAS = {}
for linha in """
aa: anos|almas
ago: agosto
alf alfs alfes: alferes
almes alma: almas
ann annos: anos
ants: antes
appel apel: apelido
asso assto assento: assento
bap bapt bapti: batizado
bapdo baptdo batdo baptizdo: batizado
bapda baptda batda baptizda: batizada
bapei baptei baptizei: batizei
bapmo baptmo: batismo
bpo bispo: bispo
cap capm capam captam cappm: capitão
cas casdo cazdo: casado
casda cazda: casada
casto casamto cazto cazamto: casamento
cid cide cidde: cidade
comdor comdr: comendador
comca: comarca
comp compe compes: compadre
cong conego congo: cônego
conv: convento
cor corel corl cel: coronel
corre correntes corrte corrtes: corrente
dto dtos: dito
dta dtas: dita
dos domos: domingos
ds: deus|dias
do: dito
escr escram escrm: escrivão
esca escva: escrava
esco escvo: escravo
exmo: excelentíssimo
fal falo falec: faleceu
fallo falleo: faleceu
fo fos: filho
fa fas: filha
faza fazda: fazenda
fr: frei
frega frega fregza: freguesia
gde: grande
gdes: grandes
gue gde: guarde
ha: há
ilmo illmo: ilustríssimo
igra egra: igreja
inn inno innocte: inocente
irmde: irmandade
jes jus: jesus
juro juramto: juramento
leg legmo legmos legito legitmo lego: legítimo
legma legmas legita legitma lega: legítima
liva livro: livro
lug lugr: lugar
mce: mercê
mer mr mulr: mulher
mmo: mesmo
mma: mesma
mor moror morad: morador
mora morora morada: moradora
mta: muita
mto: muito
nal: natural
nat natal natl natural natls: natural
nasc nasco nascdo: nascido
nascda: nascida
nascimto nascto: nascimento
nra: nossa
nro: nosso
nto: neto
nta: neta
ob obto: óbito
offal ofal offl: oficial
pa: para
pam: paróquia
padres padros padrinos padr: padrinhos
padro: padrinho
pes: padres|pessoas
pe: padre
pr: por
prs: por
pora: procuradora
proc procor: procurador
paroc parocho: pároco
paroca parocha: paróquia
prezte prezes prte: presente
prezes ptes: presentes
q: que
qdo: quando
qm: quem
qto: quanto
rdo revdo: reverendo
revmo rvmo rmo: reverendíssimo
recebes recebram: receberam
resid rezte residte: residente
s: são|senhor|senhora
sa: sua
sto: santo
sta: santa
stos: santos
sac sacmo sacramto sacrto: sacramento
sarg sargto sargo: sargento
sep sepdo sepultdo: sepultado
sepda sepultda: sepultada
septa sepulta: sepultura
sn snr sr sor: senhor
snra sra sora: senhora
solto solro solteo: solteiro
solta solra soltea: solteira
solemnemte solnte solemte: solenemente
sobredo sobdo: sobredito
sobreda sobda: sobredita
sup supa suppa: supra
tam tambem tbem: também
tene tente tte: tenente
term tero termo: termo
test testas testos testems: testemunhas
testa: testemunha
va: vila|viúva
vo: viúvo
viua viuva: viúva
viuo: viúvo
vig vigo vigro: vigário
vte: vinte
vz vzo vizo: vizinho
xer: xavier
xo xpo xto: cristo
xpam xpao: cristão
""".strip().splitlines():
    formas, sentidos = linha.split(": ")
    for f in formas.split():
        PALAVRAS.setdefault(f, sentidos.split("|"))

# Com o ponto no fim são também palavras inteiras: só contam com o ponto no meio, como em d.o e mor.a
INTEIRAS = set("do mora sa va pa alma ha solta solto sepulta juro livro bispo convento padro".split())

# Sobrenome que o escrivão encurtava sem ponto, com um z no fim
SOBRENOMES = {"roiz": ["Rodrigues"], "roz": ["Rodrigues"], "rois": ["Rodrigues"], "frz": ["Fernandes"], "fz": ["Fernandes"], "glz": ["Gonçalves"], "gls": ["Gonçalves"], "gez": ["Gonçalves"], "gzl": ["Gonçalves"], "miz": ["Martins"], "mrz": ["Martins"],
              "alz": ["Álvares", "Alves"], "alvz": ["Alves", "Álvares"], "lpz": ["Lopes"], "lz": ["Lopes"], "piz": ["Pires"], "pz": ["Peres", "Pires"], "nz": ["Nunes"], "nuz": ["Nunes"], "mez": ["Mendes"], "mdz": ["Mendes"], "gmz": ["Gomes"], "gz": ["Gomes", "Gonçalves"],
              "anto": ["Antônio"], "olivra": ["Oliveira"], "olra": ["Oliveira"], "ferra": ["Ferreira", "Ferraz"], "fra": ["Ferreira"], "pera": ["Pereira"], "pra": ["Pereira"], "teixra": ["Teixeira"], "texra": ["Teixeira"], "vra": ["Vieira"], "viera": ["Vieira"],
              "silvra": ["Silveira"], "siqra": ["Siqueira"], "sequra": ["Sequeira"], "nogra": ["Nogueira"], "mora": ["Moreira"], "carvo": ["Carvalho"], "carvlo": ["Carvalho"], "azdo": ["Azevedo"], "azevdo": ["Azevedo"], "almda": ["Almeida"],
              "alma": ["Almeida"], "magaes": ["Magalhães"], "guimes": ["Guimarães"], "guims": ["Guimarães"], "ribro": ["Ribeiro"], "ribo": ["Ribeiro"], "pinhro": ["Pinheiro"], "monto": ["Monteiro"], "montro": ["Monteiro"], "sza": ["Souza"], "sa": ["Silva", "Sá", "Senhora"],
              "sva": ["Silva"], "slva": ["Silva"], "stos": ["Santos"], "stas": ["Santos"], "camo": ["Camargo"], "cardo": ["Cardoso"], "cardzo": ["Cardoso"], "machdo": ["Machado"], "macho": ["Machado"], "medos": ["Medeiros"], "medros": ["Medeiros"], "barbza": ["Barbosa"],
              "barba": ["Barbosa"], "corra": ["Correia"], "ferndes": ["Fernandes"], "fernz": ["Fernandes"], "gonsz": ["Gonçalves"], "goncz": ["Gonçalves"], "gonz": ["Gonçalves"], "nascto": ["Nascimento"], "nascimto": ["Nascimento"],
              "concam": ["Conceição"], "conceipcam": ["Conceição"], "sacramto": ["Sacramento"], "vasclos": ["Vasconcelos"], "vascos": ["Vasconcelos"], "cavte": ["Cavalcante"], "cavalcte": ["Cavalcante"], "albuqe": ["Albuquerque"], "albuquerqe": ["Albuquerque"]}
MESES = {"7bro": "setembro", "7bre": "setembro", "8bro": "outubro", "8bre": "outubro", "9bro": "novembro", "9bre": "novembro", "10bro": "dezembro", "xbro": "dezembro", "xbre": "dezembro", "10bre": "dezembro", "janro": "janeiro", "jano": "janeiro", "fevro": "fevereiro", "fevo": "fevereiro",
         "marco": "março", "abrl": "abril", "junho": "junho", "julho": "julho", "agto": "agosto", "agosto": "agosto", "setro": "setembro", "outbro": "outubro", "novbro": "novembro", "dezbro": "dezembro"}
# O nome de batismo como se escreve hoje: a lista de nomes.py não tem acento
ACENTOS = dict(zip("agostinho antonia antonio andre barbara bartolomeu brigida candida candido claudia claudio cristovao damiao emilia escolastica estacio estevao eugenia eugenio eulalia felicia florencia florencio goncalo gregorio ines inacia inacio jeronima jeronimo joao "
                   "jose juliao lucia luis libania manoel manoela narcisa nicolau quiteria sebastiao silveria silverio simao teotonio tome tomas ursula vitoria vitorino leocadia lourenco cesar".split(),
                   "Agostinho Antônia Antônio André Bárbara Bartolomeu Brígida Cândida Cândido Cláudia Cláudio Cristóvão Damião Emília Escolástica Estácio Estêvão Eugênia Eugênio Eulália Felícia Florência Florêncio Gonçalo Gregório Inês Inácia Inácio Jerônima Jerônimo João "
                   "José Julião Lúcia Luís Libânia Manuel Manuela Narcisa Nicolau Quitéria Sebastião Silvéria Silvério Simão Teotônio Tomé Tomás Úrsula Vitória Vitorino Leocádia Lourenço César".split()))
FINAIS = [("mto", "mento"), ("mte", "mente"), ("dade", "dade"), ("cam", "ção"), ("cao", "ção"), ("ssam", "ssão")]
ALTO = str.maketrans("ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻºª°", "abcdefghijklmnoprstuvwxyzoao")
PEDACO = re.compile(r"[^\W\d_]{1,10}[.:][^\W\d_]{1,4}(?![^\W\d_])|\d{0,2}[^\W\d_]+(?:\.(?=\s+[a-zà-ú(]|\s*$|,))?|\S", re.U)

# "N. S. da Conceição", "N. S.ª", "N. Sr.ª" e "Nossa S.ª": vem antes das outras, porque sozinho o S. é outra coisa
NOSSA = re.compile(r"(?<![^\W\d_])(?P<n>[Nn]\.|[Nn]ossa(?=\s))(?P<meio>\s*)(?P<s>[Ss](?:n?r)?\.?a?\.?)(?![^\W\d_])(?=\s+(?:d[aeo]s?\b|[A-ZÀ-Ý]))")
DO_SENHOR = re.compile(r"\s+(?:Jes[uú]s|J\.|(?:do\s+B[oô][mn]\s?[Ff]im|dos\s+Passos)\b)")
TUDO = re.compile(NOSSA.pattern + "|" + PEDACO.pattern, re.U)


def liso(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


def do_alto(texto):
    """As letrinhas do alto viram ".letras": Mᵉˡ é M.el, e f.º é f.o."""
    return re.sub(rf"(?<=[^\W\d_])\.?([{''.join(map(chr, ALTO))}]+)", lambda m: "." + m[1].translate(ALTO), texto)


def prenome(escrito):
    """O nome de batismo de "fran.co", "m.a" e "joaq.m", se nomes.py conhece a forma."""
    g = nomes.GRUPO.get(escrito)
    if g is None:
        junto = escrito.replace(".", "")
        g = next((i for i, grupo in enumerate(nomes.PRENOMES) if any("." in f and f.replace(".", "") == junto for f in grupo)), None)
    if g is None:
        return None
    nome = nomes.PRENOMES[g][0]
    return ACENTOS.get(nome, nome.capitalize())


def o_que_e(pedaco):
    """[palavras que pode ser], da mais provável para a menos. Vazio quando não é abreviatura, ou não se conhece."""
    p = liso(pedaco)
    com_ponto, junto = "." in p or ":" in p, re.sub(r"[.:]", "", p)
    maiuscula = pedaco[:1].isupper()
    if p.endswith(".") and junto in INTEIRAS:
        return []
    if junto in MESES and (com_ponto or junto[0].isdigit() or junto in ("xbro", "xbre")):
        return [MESES[junto]]
    r = []
    nome = prenome(p.rstrip(".").replace(":", ".")) if com_ponto and maiuscula else None
    if nome:
        r.append(nome)
    if maiuscula and junto in SOBRENOMES and (com_ponto or junto[-1] == "z" or junto == "rois"):
        r += SOBRENOMES[junto]
    if com_ponto and junto in PALAVRAS and not nome:
        r += [x.capitalize() if maiuscula else x for x in PALAVRAS[junto]]
    if junto == "q" and pedaco in ("q", "q.", "q'"):
        r = ["que"]
    if not r and com_ponto and len(p.split(".")[0]) >= 3 and "." in p[:-1]:
        # "Guim.es" e "Nogr.a": as letras vêm na mesma ordem e o final é igual
        r = [ACENTOS.get(c, c.capitalize()) for c in sorted(nomes.COMUNS) if maiuscula and len(c) > 4 and nomes.abrevia(p, c)][:3]
        if not r:
            r = [p.replace(".", "")[:-len(a)] + b for a, b in FINAIS if junto.endswith(a) and len(junto) > len(a) + 2][:1]
            r = [x.capitalize() if maiuscula else x for x in r]
    return list(dict.fromkeys(r))


def com_colchetes(escrito, inteira):
    """M.el e Manuel viram M[anu]el. Quando as letras não encaixam (Roiz, Rodrigues), a palavra vai inteira entre colchetes."""
    a, b = re.sub(r"[.:]", "", escrito), inteira
    ponto = next((i for i, c in enumerate(escrito) if c in ".:"), len(a))
    for teto in (ponto, len(a)):  # o corte fica onde o escrivão pôs o ponto, se der
        antes = 0
        while antes < min(teto, len(a), len(b)) and liso(a[antes]) == liso(b[antes]):
            antes += 1
        depois = 0
        while depois < min(len(a), len(b)) - antes and liso(a[-1 - depois]) == liso(b[-1 - depois]):
            depois += 1
        if antes and antes + depois == len(a):
            return b if antes + depois == len(b) else f"{b[:antes]}[{b[antes:len(b) - depois]}]{b[len(b) - depois:]}"
    return f"[{inteira}]"


def nossa_senhora(m, limpo):
    """(por extenso, [leituras]) de "N. S.": Nossa Senhora. Antes de Jesus é Nosso Senhor, e antes do Bonfim e dos Passos quase sempre é."""
    n, s, senhor = m["n"], m["s"], "a" not in m["s"] and "." in m["n"] and DO_SENHOR.match(m.string, m.end())
    leituras = ["Nosso Senhor", "Nossa Senhora"] if senhor else ["Nossa Senhora"]
    a, b = (x if y[0].isupper() else x.lower() for x, y in zip(leituras[0].split(), (n, s)))
    feito = (m["meio"] or " ").join((a, b) if limpo else (com_colchetes(n, a), com_colchetes(s, b)))
    return feito, leituras if senhor and "Jes" not in senhor[0] and "J." not in senhor[0] else leituras[:1]


def por_extenso(texto, limpo=False):
    """(texto por extenso, [(como está, outras leituras)])"""
    duvidas = []

    def troca(m):
        x = m.group()
        if m["n"]:
            feito, leituras = nossa_senhora(m, limpo)
            if len(leituras) > 1:
                duvidas.append((x, leituras))
            return feito
        r = o_que_e(x)
        if not r:
            return x
        if len(r) > 1:
            duvidas.append((x, r))
        ponto = "." if x.endswith(".") and re.match(r"\s*(?:$|\n)", m.string[m.end():]) else ""
        return (r[0] if limpo else com_colchetes(x, r[0])) + ponto

    return TUDO.sub(troca, do_alto(texto)), list({x: (x, r) for x, r in duvidas}.values())


def cmd_texto(o):
    arquivo = Path(o.texto) if len(o.texto) < 260 and "\n" not in o.texto else None
    if arquivo and arquivo.is_file():
        from buscar_texto import ler_texto
        texto = ler_texto(arquivo)
    elif arquivo and arquivo.suffix.lower() == ".txt":
        sys.exit(f"Não achei {arquivo}")
    else:
        texto = o.texto
    feito, duvidas = por_extenso(texto, o.limpo)
    if o.saida:
        if o.saida.exists():
            sys.exit(f"Já existe {o.saida}. Escolha outro nome: a transcrição como no papel não pode se perder.")
        o.saida.write_text(feito, "utf-8")
        print(f"Gravei {o.saida}")
    else:
        print(feito.rstrip())
    if duvidas:
        print("\nPode ser outra coisa. Confira na foto:")
        for x, r in duvidas:
            print(f"  {x}: {' ou '.join(r)}")


def cmd_uma(o):
    for x in o.abreviatura:
        x = do_alto(x)
        r = o_que_e(x) or o_que_e(x + ".") or o_que_e(x[:1].upper() + x[1:]) or o_que_e(x[:1].upper() + x[1:] + ".")
        print(f"{x}: {' ou '.join(r) if r else 'não conheço. Compare com a mesma mão, em outra linha da página'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("texto", help="um texto ou um arquivo .txt")
    p.add_argument("texto")
    p.add_argument("--limpo", action="store_true", help="sem os colchetes")
    p.add_argument("--saida", type=Path, help="grava em um arquivo novo")
    p.set_defaults(faz=cmd_texto)
    p = sub.add_parser("uma", help="o que pode ser uma abreviatura")
    p.add_argument("abreviatura", nargs="+")
    p.set_defaults(faz=cmd_uma)
    o = ap.parse_args(argv)
    o.faz(o)


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
