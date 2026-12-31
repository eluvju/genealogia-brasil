#!/usr/bin/env python3
"""Leva os lugares da família para o Google Earth ou o My Maps, em um arquivo .kml.

  python3 ferramentas/mapa_kml.py                    grava minha-familia/lugares.kml
  python3 ferramentas/mapa_kml.py --sem-nomes        cada ponto diz só quantas pessoas, sem o nome de ninguém
  python3 ferramentas/mapa_kml.py --dados exemplo/arvore/dados --saida teste.kml

Cada lugar vira um ponto, com quem nasceu e quem morreu ali. Serve para ver o caminho da família no mapa, medir a
distância entre duas vilas e planejar a viagem. No My Maps (https://www.google.com/mymaps): Criar um novo mapa, Importar.
Ele aceita KML de até 5 MB (https://support.google.com/mymaps/answer/3024836, visto em 30/12/2026).

O ponto só existe se o lugar tem lat e lon em lugares.json. Gente viva fica de fora. O script não acessa a internet, mas o
My Maps guarda o arquivo no Google: use --sem-nomes se não quiser o nome dos antepassados lá.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import faltam  # noqa: E402

CASA = AQUI.parent / "minha-familia"


def ponto(x):
    """(lat, lon) da ficha do lugar, ou None quando falta ou não faz sentido."""
    try:
        lat, lon = (float(str(x.get(c)).replace(",", ".")) for c in ("lat", "lon"))
    except ValueError:
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon) else None


def por_lugar(a):
    """{slug: [(ano ou 9999, frase)]} com o nascimento e a morte de quem já morreu."""
    r = {}
    for pos in a.mortos():
        for campo, verbo in (("nasc", "nasceu"), ("morte", "morreu")):
            bloco = a.p[pos].get(campo)
            slug = bloco.get("lugar") if isinstance(bloco, dict) else None
            if isinstance(slug, str) and slug:
                ano, aprox = faltam.ano(bloco, "", campo == "morte")
                r.setdefault(slug, []).append((ano or 9999, a.nome(pos), verbo + (f" {'por volta de' if aprox else 'em'} {ano}" if ano else "")))
    return {slug: sorted(l) for slug, l in r.items()}


def texto(x):
    """O XML não aceita os caracteres de controle que às vezes vêm de texto copiado."""
    return escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(x)))


def kml(a, sem_nomes=False):
    """(texto do arquivo, [lugares com ponto], [lugares sem lat e lon])."""
    marcas, com, sem = [], [], []
    for slug, gente in sorted(por_lugar(a).items(), key=lambda x: (x[1][0][0], x[0])):
        lugar, onde = a.lugar(slug), ponto(a.lugares.get(slug) or {})
        if not onde:
            sem.append(str(lugar["nome"]))
            continue
        com.append(str(lugar["nome"]))
        nasceram = sum(verbo.startswith("nasceu") for _, _, verbo in gente)
        linhas = [f"Nascimentos: {nasceram}. Mortes: {len(gente) - nasceram}."] if sem_nomes else [f"{nome}, {verbo}" for _, nome, verbo in gente]
        titulo = ", ".join(str(x) for x in (lugar["nome"], lugar["regiao"]) if x)
        # no KML a longitude vem antes: https://developers.google.com/kml/documentation/kml_tut
        marcas.append(f"<Placemark><name>{texto(titulo)}</name><description>{texto(chr(10).join(linhas))}</description><Point><coordinates>{onde[1]},{onde[0]}</coordinates></Point></Placemark>")
    nome = "Lugares da família" if sem_nomes else a.titulo
    return "\n".join(['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>', f"<name>{texto(nome)}</name>", *marcas, "</Document></kml>", ""]), com, sem


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json e lugares.json")
    ap.add_argument("--saida", type=Path, help="onde gravar (minha-familia/lugares.kml)")
    ap.add_argument("--sem-nomes", action="store_true", help="só a conta de cada lugar, sem o nome de ninguém")
    o = ap.parse_args(argv)
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    if not o.saida and o.dados.resolve() != (CASA / "arvore" / "dados").resolve():
        ap.error("com --dados, diga onde gravar: --saida ARQUIVO.kml")
    saida = o.saida or CASA / "lugares.kml"
    if saida.suffix.lower() != ".kml":
        ap.error("o nome do arquivo precisa terminar em .kml")
    conteudo, com, sem = kml(faltam.Arvore(o.dados, hoje or datetime.date.today().year), o.sem_nomes)
    if com:
        if saida.exists() and saida.read_text("utf-8", "replace") != conteudo:  # a pessoa pode ter posto pontos nele
            n = next(n for n in range(1, 10000) if not saida.with_name(f"{saida.stem}-antes-{n}.kml").exists())
            print(f"Já havia um {saida.name}. Ficou guardado em {saida.rename(saida.with_name(f'{saida.stem}-antes-{n}.kml')).name}.")
        saida.write_text(conteudo, "utf-8")
        print(f"Gravei {len(com)} {'lugar' if len(com) == 1 else 'lugares'} em {saida}. Abra no Google Earth, ou importe no My Maps.")
        if not o.sem_nomes:
            print("O arquivo tem o nome dos antepassados. Para um mapa que outros vão ver, use --sem-nomes.")
    else:
        print("Nenhum lugar com lat e lon, então não gravei nada.")
    if sem:
        print(f"Sem lat e lon em lugares.json, ficaram fora do mapa: {', '.join(sem)}.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
