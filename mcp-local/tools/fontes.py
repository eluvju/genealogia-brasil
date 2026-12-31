import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / "fontes"
GUIAS = dict(zip("AC AL AP BA CE DF ES GO MA MS MT MG PA PB PR PE PI RJ RN RS RO SC SP SE TO".split(),
                 "acre alagoas amapa bahia ceara distrito-federal espirito-santo goias maranhao mato-grosso-do-sul mato-grosso minas-gerais para paraiba parana pernambuco piaui rio-de-janeiro rio-grande-do-norte rio-grande-do-sul rondonia santa-catarina sao-paulo sergipe tocantins".split(), strict=True))


def normalizar(s):
    return unicodedata.normalize("NFKD", s.casefold()).encode("ascii", "ignore").decode()


def buscar_fontes(uf: str, tema: str = "") -> dict:
    """Indica acervos do catálogo por sigla e tema, sem pesquisar pessoas. Nunca envie nomes."""
    uf = uf.strip().upper()
    if uf not in GUIAS and uf not in ("AM", "RR", "BR"):
        raise ValueError("Informe uma sigla de UF ou BR.")
    guia = GUIAS.get(uf, "nacional")
    termos = normalizar(tema).split()
    itens = []
    vistos = set()
    for linha in (BASE / f"{guia}.md").read_text().splitlines():
        if not linha.startswith("|") or not all(t in normalizar(linha) for t in termos):
            continue
        link = re.search(r"\[([^]]+)\]\((https?://[^\s)]+)\)", linha)
        if link and link[2] not in vistos:
            vistos.add(link[2])
            itens.append(dict(nome=link[1], url=link[2], contexto=linha.strip("| ")[:480]))
        if len(itens) == 5:
            break
    return dict(guia=guia, sem_guia_estadual=uf in ("AM", "RR"), fontes=itens,
                aviso="Indicações do catálogo, sem consulta ao acervo. Ausência de resultado não exclui registros.")
