#!/usr/bin/env python3
"""Junta a pesquisa do primo com a sua: os nomes, as buscas já feitas e os papéis que ele tem e você não.

  python3 ferramentas/juntar.py "C:/Downloads/pasta-do-primo"          mostra o que entraria, sem mexer em nada
  python3 ferramentas/juntar.py pasta-do-primo.zip                     o mesmo, com a pasta compactada
  python3 ferramentas/juntar.py pasta-do-primo --de "Davi" --fazer     junta, e anota que veio do Davi

Duas pessoas pesquisando a mesma família leem o mesmo livro duas vezes. Com o diário dele junto do seu, o buscas.py avisa que
a folha já foi lida. O papel que ele achou entra no seu índice, e o seu nomes.csv ganha as grafias que ele conhece.

O que pedir a ele: nomes.csv, buscas.csv, arquivos.csv e as pastas evidencias, fotos, livros e audios, sem papel de gente viva.
O .zip do copia.py não serve para isso: leva também o dossiê, com dado de quem está vivo, e as fotos podem ter ficado em outra cópia.

O que entra: linhas novas das três tabelas e os arquivos das pastas de papéis. O seu nunca é trocado: onde os dois discordam fica o
seu, com o aviso. Nome igual não basta para ser a mesma pessoa: um campo vazio seu só é preenchido se o nascimento, os pais ou o
cônjuge também são iguais. Se só o nome combina, ele mostra as duas e não mexe. Papel igual não entra duas vezes, mesmo com outro
nome. Dossiê, propostas e árvore ficam de fora: para comparar as árvores, use comparar.py. Quem nasceu há menos de 110 anos e não
tem óbito não entra na lista, e quem não tem data nenhuma sai marcado, para você confirmar que já morreu.

Sem --fazer, nada muda. Com ele, as três tabelas de antes ficam guardadas em minha-familia/antes-de-juntar-DIA/. Não acessa a internet.
"""
import argparse
import datetime
import hashlib
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import arquivos  # noqa: E402
import buscas  # noqa: E402
import nomes  # noqa: E402
import tabela_csv  # noqa: E402

CASA = AQUI.parent / "minha-familia"
TABELAS = ("nomes.csv", "buscas.csv", "arquivos.csv")
ROTULOS = {"nasceu": "nascimento", "morreu": "morte", "pais": "pais", "conjuge": "cônjuge", "sexo": "sexo", "outras_formas": "outra grafia", "lugares": "lugar", "ramo": "ramo", "quem_e": "quem é", "tipo": "tipo"}
PAPEIS = arquivos.IMAGEM | arquivos.AUDIO | {".pdf", ".txt", ".md", ".mp4", ".mov"}


class Fonte:
    """A pasta do primo, solta ou dentro de um .zip. Só entram caminhos simples: nada de "..", nem de arquivo de fora dela."""

    def __init__(self, caminho):
        self.zip = None
        if caminho.is_dir():
            todos = {p.relative_to(caminho).as_posix(): p for p in caminho.rglob("*") if p.is_file() and not p.is_symlink()}
        else:
            try:
                self.zip = zipfile.ZipFile(caminho)
            except (zipfile.BadZipFile, OSError):
                sys.exit(f"Não consegui abrir {caminho}. Precisa ser a pasta minha-familia do primo, ou um .zip dela.")
            todos = {i.filename.replace("\\", "/"): i for i in self.zip.infolist() if not i.is_dir()}
        todos = {k: v for k, v in todos.items() if not k.startswith("/") and ":" not in k and ".." not in PurePosixPath(k).parts}
        raizes = [str(PurePosixPath(k).parent) for k in todos if PurePosixPath(k).name in TABELAS]
        if not raizes:
            sys.exit(f"Não achei nomes.csv, buscas.csv nem arquivos.csv em {caminho}. É a pasta minha-familia do primo?")
        raiz = min(raizes, key=len)
        antes = "" if raiz == "." else raiz + "/"
        self.tem = {k[len(antes):]: v for k, v in todos.items() if k.startswith(antes)}
        self.copia = any(PurePosixPath(k).name == "copia.json" for k in todos)  # o copia.py põe este arquivo em cada cópia de segurança

    def bytes(self, nome):
        v = self.tem[nome]
        return self.zip.read(v) if self.zip else v.read_bytes()

    def tamanho(self, nome):
        v = self.tem[nome]
        return v.file_size if self.zip else v.stat().st_size

    def tabela(self, nome, colunas, obrigatorias, chave):
        if nome not in self.tem:
            return []
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / nome
            p.write_bytes(self.bytes(nome))
            return tabela_csv.ler(p, colunas, obrigatorias, chave)


def ano(valor):
    m = re.search(r"\d{4}", valor)
    return m and m[0]


def combina(a, b):
    """O que diz que as duas linhas são da mesma pessoa, além do nome."""
    r = ["nascimento"] if ano(a["nasceu"]) and ano(a["nasceu"]) == ano(b["nasceu"]) else []
    for c, rotulo in (("pais", "pais"), ("conjuge", "cônjuge")):
        if {nomes.limpo(x) for x in nomes.partes(a[c])} & {nomes.limpo(x) for x in nomes.partes(b[c])}:
            r.append(rotulo)
    # dois homônimos do mesmo ano existem: com outro cônjuge ou outra morte, o ano sozinho não segura
    outra = any(a[c] and b[c] and nomes.limpo(a[c]) != nomes.limpo(b[c]) for c in ("conjuge", "morreu"))
    return [] if r == ["nascimento"] and outra else r


def ganha(a, b):
    """Cada campo que a linha a ganharia da linha b, por escrito. Não muda nenhuma das duas."""
    depois, r = dict(a), []
    nomes.completar(depois, {**b, "onde": ""})
    for c, rotulo in ROTULOS.items():
        novo = [x for x in nomes.partes(depois[c]) if x not in nomes.partes(a[c])]
        if novo:
            r.append(f"{rotulo} {', '.join(novo)}")
    return r


def discorda(a, b):
    return [f"{a['nome']}, {ROTULOS[c]}: o seu diz {a[c].replace('|', ', ')}, o dele diz {b[c].replace('|', ', ')}" for c in ("morreu", "conjuge", "sexo") if a[c] and b[c] and nomes.limpo(a[c]) != nomes.limpo(b[c])]


def junta_nomes(meus, dele, de):
    """(lista nova, entraram, completados, talvez, discordam, vivos)"""
    entraram, completados, talvez, discordam, vivos = [], [], [], [], 0
    antes = list(meus)  # as linhas dele não se misturam entre si: lá, quem separou foi ele
    for x in dele:
        x = {**dict.fromkeys(nomes.COLUNAS, ""), **{k: v for k, v in x.items() if k in nomes.COLUNAS}}
        if nomes.pode_estar_viva(x["nasceu"], x["morreu"]):
            vivos += 1
            continue
        xaras = [m for m in antes if nomes.limpo(m["nome"]) == nomes.limpo(x["nome"])]
        podem = [m for m in xaras if nomes.mesma({**m, "onde": ""}, {**x, "onde": ""})]
        if any(not ganha(m, x) and not discorda(m, x) for m in podem):
            continue  # você já tem tudo o que está nesta linha
        certos = sorted((m for m in podem if combina(m, x)), key=lambda m: -len(combina(m, x)))
        if certos and (len(certos) == 1 or len(combina(certos[0], x)) > len(combina(certos[1], x))):
            m = certos[0]
            discordam += discorda(m, x)
            novos = ganha(m, x)
            if novos:
                completados.append(f"{m['nome']}: {'; '.join(novos)} (combina: {', '.join(combina(m, x))})")
                nomes.completar(m, {**x, "onde": ""})
            continue
        if podem:
            talvez.append(f"{x['nome']}: o seu tem {' ou '.join(map(resumo, podem))}; o dele tem {resumo(x)}")
            continue
        if xaras:
            discordam.append(f"{x['nome']}: o seu tem {resumo(xaras[0])}, o dele tem {resumo(x)}. Entrou em outra linha: são duas pessoas, ou alguém errou")
        if de:
            x["onde"] = f"{x['onde']}, de {de}" if x["onde"] else f"de {de}"
        meus.append(x)
        entraram.append(f"{x['nome']}: {resumo(x)}" + ("" if x["nasceu"] or x["morreu"] else ". Sem data: confirme que já morreu"))
    return meus, entraram, completados, talvez, discordam, vivos


def resumo(x):
    return ", ".join(f"{ROTULOS[c]} {x[c].replace('|', ' e ')}" for c in ("nasceu", "morreu", "pais", "conjuge") if x[c]) or "só o nome"


def junta_buscas(minhas, dele, de):
    chave = lambda x: tuple(nomes.limpo(x.get(c, "")) for c in buscas.COLUNAS if c != "quem")
    tenho, novas = {chave(x) for x in minhas}, []
    for x in dele:
        if chave(x) not in tenho:
            tenho.add(chave(x))
            novas.append({**x, "quem": x.get("quem") or de or ""})
    return minhas + novas, novas


def papeis(casa, fonte):
    """(copiar: {nome dele: nome aqui}, iguais: {nome dele: nome aqui}). Foto e texto com o mesmo nome andam juntos."""
    por_tamanho = {}
    for p in arquivos.todos(casa, arquivos.GUARDADAS + ("entrada",)):
        por_tamanho.setdefault(p.stat().st_size, []).append(p)
    marcas, copiar, iguais = {}, {}, {}

    def meu_igual(nome):
        candidatos = por_tamanho.get(fonte.tamanho(nome), [])
        if not candidatos:
            return None
        marca = hashlib.sha256(fonte.bytes(nome)).hexdigest()
        for p in candidatos:
            if marcas.setdefault(p, None) is None:
                marcas[p] = arquivos.impressao(p)
            if marcas[p] == marca:
                return p.relative_to(casa).as_posix()
        return None

    grupos = {}
    for nome in sorted(fonte.tem):
        p = PurePosixPath(nome)
        if p.parts[0] in arquivos.GUARDADAS and len(p.parts) > 1 and p.suffix.lower() in PAPEIS and not p.name.startswith("."):
            grupos.setdefault(str(p.with_suffix("")), []).append(nome)
    ocupados = set()
    for base, irmaos in grupos.items():
        achados = {n: meu_igual(n) for n in irmaos}
        iguais.update({n: a for n, a in achados.items() if a})
        faltam = [n for n in irmaos if not achados[n]]
        if not faltam:
            continue
        # a foto já está aqui e só a transcrição é nova: ela vai para o lado da foto, se o lugar está vago
        par = next((a for a in achados.values() if a), None)
        alvo = str(PurePosixPath(par).with_suffix("")) if par else base
        vago = lambda a: not any((casa / f"{a}{PurePosixPath(n).suffix}").exists() for n in faltam) and a not in ocupados
        if not (vago(alvo) if par else vago(alvo) and not list((casa / alvo).parent.glob(f"{PurePosixPath(alvo).name}.*"))):
            n = 2
            while list((casa / base).parent.glob(f"{PurePosixPath(base).name}_{n}.*")) or f"{base}_{n}" in ocupados:
                n += 1
            alvo = f"{base}_{n}"
        ocupados.add(alvo)
        copiar.update({n: alvo + PurePosixPath(n).suffix for n in faltam})
    return copiar, iguais


def junta_indice(meu, dele, copiar, iguais, de):
    """(índice novo, [o que mudou nos papéis que você já tinha])"""
    tenho, novas, mudou = {x["arquivo"] for x in meu}, [], []
    for x in dele:
        aqui = copiar.get(x["arquivo"])
        if x["arquivo"] in iguais:
            aqui = iguais[x["arquivo"]]
            m = next((y for y in meu + novas if y["arquivo"] == aqui), None)
            if m:  # o mesmo papel: soma quem ele reconheceu ali, e completa o que está em branco
                tem = {nomes.limpo(q) for q in nomes.partes(m["pessoas"])}
                mais = [p for p in nomes.partes(x["pessoas"]) if nomes.limpo(p) not in tem]
                m["pessoas"] = "|".join(nomes.partes(m["pessoas"]) + mais)
                ganhou = [f"pessoas {', '.join(mais)}"] if mais else []
                for c in ("ano", "tipo", "lugar", "resumo", "link"):
                    if x[c] and not m[c]:
                        m[c] = x[c]
                        ganhou.append(f"{c} {x[c]}")
                if ganhou:
                    mudou.append(f"{aqui}: {'; '.join(ganhou)}")
                continue
            mudou.append(f"{aqui}: não estava no seu índice" + (f"; pessoas {', '.join(nomes.partes(x['pessoas']))}" if x["pessoas"] else ""))
        if aqui and aqui not in tenho:
            tenho.add(aqui)
            novas.append({**x, "arquivo": aqui, "nome_original": x["nome_original"] or x["arquivo"], "guardado_em": datetime.date.today().isoformat(), "resumo": (x["resumo"] + (f" (veio de {de})" if de else "")).strip()})
    return meu + novas, mudou


def mostra(titulo, l, maximo):
    if l:
        print(f"\n{titulo}: {len(l)}")
        for x in l[:maximo]:
            print(f"  {x}")
        if len(l) > maximo:
            print(f"  e mais {len(l) - maximo} (use --max)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fonte", type=Path, help="a pasta minha-familia da outra pessoa, ou um .zip dela")
    ap.add_argument("--de", help="de quem veio, para ficar anotado")
    ap.add_argument("--fazer", action="store_true", help="junta de verdade. Sem isto, só mostra")
    ap.add_argument("--max", type=int, default=15, help="quantas linhas de cada lista mostrar")
    ap.add_argument("--casa", type=Path, default=CASA, help="a sua pasta (padrão: minha-familia)")
    o = ap.parse_args(argv)
    casa = o.casa.resolve()
    if not o.fonte.exists():
        sys.exit(f"Não achei {o.fonte}")
    if not casa.is_dir():
        sys.exit(f"Não achei {casa}. Crie minha-familia/ primeiro (roteiro comecar).")
    if o.fonte.resolve() == casa:
        sys.exit("Esta já é a sua pasta. Diga a pasta da outra pessoa.")
    fonte = Fonte(o.fonte)
    regra = {"nomes.csv": (nomes.COLUNAS, ("nome",), "nome"), "buscas.csv": (buscas.COLUNAS, ("dia", "onde"), "onde"), "arquivos.csv": (arquivos.COLUNAS, ("arquivo",), "arquivo")}
    with tabela_csv.trava(casa / "nomes.csv"), tabela_csv.trava(casa / "buscas.csv"), tabela_csv.trava(casa / "arquivos.csv"):
        meu = {t: tabela_csv.ler(casa / t, *regra[t]) for t in TABELAS}
        dele = {t: fonte.tabela(t, *regra[t]) for t in TABELAS}
        lista, entraram, completados, talvez, discordam, vivos = junta_nomes(meu["nomes.csv"], dele["nomes.csv"], o.de)
        diario, novas = junta_buscas(meu["buscas.csv"], dele["buscas.csv"], o.de)
        copiar, iguais = papeis(casa, fonte)
        indice, no_indice = junta_indice(meu["arquivos.csv"], dele["arquivos.csv"], copiar, iguais, o.de)
        nao_vieram = [x["arquivo"] for x in dele["arquivos.csv"] if x["arquivo"] not in fonte.tem and not (casa / x["arquivo"]).is_file()]
        if fonte.copia:
            print("ATENÇÃO: este .zip é uma cópia de segurança, feita pelo copia.py. Ela leva também o dossiê, com dado de gente viva, e não é para mandar a ninguém.\n"
                  "Daqui só entram as tabelas e os papéis. Avise quem mandou, e não passe o .zip adiante.")
        verbo = "ENTRARAM" if o.fazer else "ENTRARIAM"
        mostra(f"NOMES QUE {verbo}", entraram, o.max)
        mostra(f"NOMES QUE VOCÊ JÁ TINHA. ESTES CAMPOS {verbo}", completados, o.max)
        mostra("TALVEZ SEJA A MESMA PESSOA: só o nome combina, e nada mudou. Veja no papel", talvez, o.max)
        mostra(f"BUSCAS QUE {verbo}", [", ".join(x for x in (b["dia"], b["onde"], b["procurei"], b["anos"], b["resultado"]) if x) for b in novas], o.max)
        mostra(f"PAPÉIS QUE {verbo}", [k if k == v else f"{v}  (lá era {k})" for k, v in copiar.items()], o.max)
        mostra(f"PAPÉIS QUE VOCÊ JÁ TINHA. NO ÍNDICE {verbo}", no_indice, o.max)
        mostra("PAPÉIS DO ÍNDICE DELE QUE NÃO VIERAM. Peça a ele", nao_vieram, o.max)
        mostra("OS DOIS DISCORDAM. Ficou o seu, confira no papel", discordam, o.max)
        if iguais:
            print(f"\n{len(iguais)} {'papel já estava' if len(iguais) == 1 else 'papéis já estavam'} aqui.")
        if vivos:
            print(f"{vivos} {'nome ficou' if vivos == 1 else 'nomes ficaram'} de fora: sem óbito e com menos de 110 anos.")
        if not (entraram or completados or novas or copiar or no_indice):
            print("\nNada para juntar: só há o que está escrito acima, para você ver." if talvez or discordam or nao_vieram else "Nada novo: você já tem tudo o que ele tem.")
            return
        if not o.fazer:
            print("\nNada mudou. Para juntar de verdade, rode de novo com --fazer.")
            return
        volta, n = casa / f"antes-de-juntar-{datetime.date.today().isoformat()}", 2
        while volta.exists():
            volta, n = casa / f"antes-de-juntar-{datetime.date.today().isoformat()}-{n}", n + 1
        volta.mkdir()
        for t in TABELAS:
            if (casa / t).exists():
                shutil.copy2(casa / t, volta / t)
        for k, v in copiar.items():
            (casa / v).parent.mkdir(parents=True, exist_ok=True)
            with open(casa / v, "xb") as f:  # "x": se o arquivo existir, para em vez de escrever por cima
                f.write(fonte.bytes(k))
        for t, linhas in (("nomes.csv", lista), ("buscas.csv", diario), ("arquivos.csv", indice)):
            if linhas:
                tabela_csv.gravar(casa / t, linhas, regra[t][0])
    print(f"\nPronto. As tabelas de antes estão em {volta}.")
    if talvez:
        print('Os do TALVEZ ficaram como estavam. É a mesma pessoa? python3 ferramentas/nomes.py anotar "NOME", com o que o papel diz. É outra? O mesmo, com --novo.')
    print("Agora passe os nomes novos pelos seus papéis: python3 ferramentas/nomes.py texto minha-familia")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
